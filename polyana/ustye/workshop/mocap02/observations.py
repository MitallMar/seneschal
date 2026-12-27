"""Form comparable observations. Oracle cases are explicit, separate controls."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import VIEWS, arrayfile, cameras, digest, json, norm, np, read, rig_at, save, write

MODES = ("pair", "seen", "anchors", "trio", "budget", "small", "perfect", "occ")
ANCHORS = (
    "Pelvis",
    "Chest",
    "Head",
    "Head.tip",
    "Tail0",
    "Tail3.tip",
    "Arm.L",
    "Carpus.L",
    "PawF.L",
    "PawF.L.tip",
    "Arm.R",
    "Carpus.R",
    "PawF.R",
    "PawF.R.tip",
    "Thigh.L",
    "Tarsus.L",
    "PawH.L",
    "PawH.L.tip",
    "Thigh.R",
    "Tarsus.R",
    "PawH.R",
    "PawH.R.tip",
)


def calibration(base):
    d = arrayfile(base / "network/valid_1.npz")
    h = read(base / "network/history.json")
    assert read(base / "network/valid.json")["sha"] == h["sha"]
    valid = d["visible"]
    quality = []
    for cut in np.arange(45, 86, 1) / 100:
        hit = d["conf"][:, :56] >= cut
        good = norm(d["uv"][:, :56] - d["target"]) <= 8
        recall = (hit & good)[valid].mean()
        false = hit[~valid].mean()
        quality.append(
            dict(
                cut=float(cut),
                hit8=float(recall),
                false=float(false),
                merit=float(recall - 0.8 * false - max(0, 0.88 - recall)),
            )
        )
    selected = max(quality, key=lambda r: r["merit"])
    write(base / "network/cut.json", dict(sha=h["sha"], choice=selected, curve=quality))
    print("CALIBRATED", selected)


def choose(rig, d, mode, cut):
    if mode not in MODES:
        raise ValueError(mode)
    v = 3 if mode in ("trio", "budget") else 2
    measured = d["conf"][:, :v, :56]
    inferred = d["conf"][:, :v, 56:]
    seen = (measured >= cut) & d["valid"][:, :v, None]
    ok = np.ones(56, bool)
    if mode == "anchors":
        ok = np.isin(rig.labels, ANCHORS)
        assert ok.sum() == len(ANCHORS)
    seen &= ok
    guess = (~seen) & ok & d["valid"][:, :v, None] & (mode != "seen")
    uv = np.where(seen[..., None], d["uv"][:, :v, :56], d["uv"][:, :v, 56:])
    conf = np.where(seen, np.clip(measured, 0, 1), np.where(guess, 0.03 + 0.20 * inferred.clip(0, 1), 0))
    return dict(
        uv=np.where((seen | guess)[..., None], uv, 0),
        conf=conf,
        seen=seen,
        guess=guess,
        admitted=ok,
        A=d["A"][:v],
        b=d["b"][:v],
        views=d["views"][:v],
        size=d["size"],
        seconds=d["seconds"],
        reader=d["reader"],
        kps=json.dumps(rig.kps),
        world=True,
    )


def write_obs(base, bank, modes):
    rig = rig_at(base)
    folder = base / bank
    if bank == "dev" and not (base / "network/cut.json").exists():
        cut = 0.70
    else:
        selected = read(base / "network/cut.json")
        assert selected["sha"] == read(folder / "reader.json")["sha"]
        cut = selected["choice"]["cut"]
    count = 0
    for tag in read(folder / "films.json"):
        for mode in modes:
            size = 365 if mode in ("small", "budget") else 448
            stem = f"{tag}_{size}.npz"
            src = folder / "sync" / stem
            d = choose(rig, arrayfile(src), mode, cut)
            if mode in ("perfect", "occ"):
                # Never used by a candidate method. Both controls get exact 2D coordinates.
                truth = arrayfile(base / "vault" / bank / stem)
                mask = truth["visible"][:, :2] if mode == "occ" else np.ones_like(d["seen"])
                d.update(
                    uv=truth["uv"][:, :2] * mask[..., None],
                    seen=mask,
                    guess=np.zeros_like(mask),
                    conf=mask.astype(float),
                    reader="ORACLE",
                )
            file = folder / "obs" / mode / (tag + ".npz")
            save(file, **d, source=digest(src), cut=cut)
            load(file, rig)
            count += 1
    print("OBS_OK", count, cut)


def load(path, rig):
    from studio import load_obs

    d = load_obs(path)
    if d["kps"] != rig.kps:
        raise ValueError("Wrong keypoint order")
    size = int(d["size"])
    if size not in (365, 448):
        raise ValueError("Invalid scale")
    A, b, _ = cameras(size)
    nv = len(d["views"])
    if d["views"] != VIEWS[:nv] or not np.allclose(d["A"], A[:nv]) or not np.allclose(d["b"], b[:nv]):
        raise ValueError("Wrong camera order or calibration")
    used = d["seen"] | d["guess"]
    if (
        (d["seen"] & d["guess"]).any()
        or np.any(used & ~d["admitted"])
        or not np.array_equal(used, d["conf"] > 0)
    ):
        raise ValueError("Mask mismatch")
    if np.any(d["uv"][~used] != 0):
        raise ValueError("Missing locations must be cleared")
    return d


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if sys.argv[2] == "calibrate":
        calibration(root)
    else:
        write_obs(root, sys.argv[2], sys.argv[3:] or MODES)
