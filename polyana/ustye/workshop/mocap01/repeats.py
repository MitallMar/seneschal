"""Paired independent perturbations of the same cues. No tuning on these repetitions.
These are key-frame sensitivity checks, separate from the 240 Hz Godot measurements.
"""

from pathlib import Path
import os

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"
import sys
import json
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from studio import read, write, load_obs, Rig, CORE, norm, mv, pose_path
from reconstruct import estimate, footplate


def worst_slide(rig, c, G, P):
    R, t = pose_path(c, len(P))
    peak = 0.0
    for leg in ["FL", "FR", "HL", "HR"]:
        j = rig.index("Paw" + leg)
        anchor = np.array([0.0, 0.0, -rig.P[j, 2]])
        pts = mv(R, P[:, j] + (G[:, j] @ rig.G[j].T) @ anchor) + t
        for a, b in c["contacts"][leg]:
            sample = pts[round(a * 60) : round(b * 60) + 1]
            peak = max(peak, float(norm(sample - sample[0]).max()))
    return 1000 * peak


def trial(root, clip, rep=12):
    doc = read(root / "original/motion.json")["clips"][clip]
    ordered = ["clean", "three", "tagged"]
    clean = {k: load_obs(root / "obs" / k / f"{clip}.npz") for k in ordered}
    rig = Rig(root)
    G0, P0 = rig.truth(root, clip)
    x0 = rig.markers(clean["clean"]["kps"]).points(G0, P0)
    rows = []
    for i in range(rep):
        seed = 20000000 + 1000 * CORE.index(clip) + i
        rng = np.random.default_rng(seed)
        noise = rng.normal(0, 3, size=(len(P0), 3, 87, 2))
        for mode in ordered:
            data = clean[mode].copy()
            _, v, k, _ = data["uv"].shape
            data["uv"] = data["uv"] + noise[:, :v, :k]
            rig.markers(data["kps"])
            G, P, _ = estimate(rig, data)
            A, B, plants = footplate(rig, data, G, P, doc["root"])
            # No contact label is available to either function above.
            delta = norm(rig.points(G, P)[:, :56] - x0) * 1000
            rad = (Rotation.from_matrix(G[:, 1:]).inv() * Rotation.from_matrix(G0[:, 1:])).magnitude()
            contact = {
                (leg, t)
                for leg, spans in doc["contacts"].items()
                for start, end in spans
                for t in range(round(60 * start), round(60 * end) + 1)
            }
            actual = {
                (leg, t)
                for leg, spans in plants.items()
                for start, end in spans
                for t in range(start, end + 1)
            }
            rows.append(
                dict(
                    clip=clip,
                    seed=seed,
                    views=v,
                    markers=k,
                    mm=float(np.percentile(delta, 95)),
                    deg=float(np.degrees(np.percentile(rad, 95))),
                    before=worst_slide(rig, doc, G, P),
                    after=worst_slide(rig, doc, A, B),
                    match=len(actual & contact),
                    extra=len(actual - contact),
                    missed=len(contact - actual),
                )
            )
    return rows


if __name__ == "__main__":
    root = Path(sys.argv[1])
    rows = [row for clip in CORE for row in trial(root, clip)]
    assert len(rows) == 8 * 12 * 3
    write(root / "trials/repeat.json", rows)
    info = {}
    for v, k in [(2, 56), (3, 56), (2, 87)]:
        group = [x for x in rows if x["views"] == v and x["markers"] == k]
        info[f"{v}x{k}"] = {
            key: np.percentile([x[key] for x in group], [50, 95, 100]).tolist()
            for key in ["mm", "deg", "before", "after"]
        }
        info[f"{v}x{k}"].update({key: sum(x[key] for x in group) for key in ["match", "extra", "missed"]})
        info[f"{v}x{k}"]["improved"] = sum(x["after"] < x["before"] - 1e-5 for x in group)
    info["third_view_better"] = sum(a["mm"] > b["mm"] for a, b in zip(rows[::3], rows[1::3]))
    info["extra_markers_better"] = sum(a["deg"] > b["deg"] for a, b in zip(rows[::3], rows[2::3]))
    write(root / "trials/repeat-summary.json", info)
    print(json.dumps(info))
