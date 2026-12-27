"""Audit the candidate using the sampled Godot skin and the fixed v10 reference."""

from pathlib import Path
import copy, sys, os, json

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from bend import Archive, CLIPS, BONES, measure, read, digest
from motion import read_skin, norm
from episodes import intervals
from geometry import detect, groups
from limits import reach
import ground


def test(root, archive, trial):
    base = Archive(archive)
    new = copy.copy(base)
    new.meta, new.mat, new.anchors, vertices, weights = read_skin(trial)
    new.book = read(root / "Stand/Hound/motion.json")
    assert np.array_equal(vertices, base.vertices) and np.array_equal(weights, base.weights)
    assert new.meta["clips"] == base.meta["clips"]
    assert len(new.meta["joins"]) == 457
    ground.analyze(trial, new.book)
    floor = read(trial / "ground.json")
    assert floor["passed"]
    protected = [j for j, n in enumerate(base.bones) if n not in BONES]
    diff = abs(base.mat - new.mat).reshape(-1, 32, 4, 3)
    assert diff[:, protected].max() < 1.0e-5
    results = {"bones": base.bones, "protected_max": float(diff[:, protected].max()), "checks": {}}
    angles = {"names": base.bones}
    ids, f, faces = base.patch("R")
    block = groups(vertices[ids], f)
    lengths = norm(np.diff([base.rest[k] for k in ("shoulder", "elbow", "wrist", "fball", "ftoe")], axis=0))
    for name, (offset, n) in base.clips.items():
        sl = slice(offset, offset + n)
        clip0 = base.book["clips"][name]
        clip1 = new.book["clips"][name]
        if name not in CLIPS:
            assert clip0 == clip1 and diff[sl].max() < 1e-5
            continue
        compare = copy.deepcopy(clip1)
        compare["paws"]["FR"] = clip0["paws"]["FR"]
        assert clip0 == compare
        angles[name] = []
        entry = results["checks"][name] = {}
        reference_zig = None
        original = None
        for tag, item in [("before", base), ("after", new)]:
            p, stance, drift = item.chain(name, "R")
            theta, _, score, eligible = measure(p, stance)
            reach_data = reach(p, lengths)
            angles[name].append(theta[:, 1].round(5).tolist())
            zig = eligible & (score >= 60)
            pos = weights[ids] @ item.mat[sl]
            count = np.zeros(n, int)
            for k, i, j in detect(pos, f, block):
                count[k] += 1
            r = dict(
                cross=int((count > 0).sum()),
                bends=int(zig.sum()),
                max_drift=float(drift.max()),
                elbow_step=float(reach_data["pole_step_deg"].max()),
                length_mm=float(reach_data["length_error_mm"].max()),
                theta_max=float(theta[:, 1].max()),
                max_extension_mm=float(norm(p[:, 3] - p[:, 0]).max() * 1000),
                max_reach_mm=float(p[:, 3, 1].max() * 1000),
                fold_ranges=[[a / 4, b / 4] for a, b, _ in intervals(zig)],
            )
            if name == "run":
                r["checkpoints"] = {
                    str(k): theta[round(k * 4)].tolist()
                    for k in (0, 3, 4, 9, 12, 15, 20.75, 22, 28, 32, 34)
                }
                if tag == "after":
                    for k in (3, 4, 9, 20.75):
                        assert abs(r["checkpoints"][str(k)][1] - 12) < 0.5
                    assert r["max_extension_mm"] > 750 and r["bends"] == 0
            if tag == "after":
                assert reference_zig is not None and original is not None
                assert not r["cross"] and r["length_mm"] < 0.01 and r["max_drift"] < 2
                assert not (zig & ~reference_zig).any()
                r["max_planted_tip_change_mm"] = float(norm(p[:, 4] - original[:, 4])[stance].max() * 1000)
                assert r["max_planted_tip_change_mm"] < 1.0
            else:
                reference_zig = zig
                original = p
            entry[tag] = r
        print(
            "CHECK",
            name,
            [(item["cross"], item["bends"], round(item["max_drift"], 3)) for item in entry.values()],
        )
    assert len(angles) == 6
    results["hashes"] = {
        n: digest(root / "Stand/Hound" / n) for n in ("Original.glb", "Hound.glb", "motion.json")
    }
    (trial / "angles.json").write_text(json.dumps(angles))
    (root / "Stand/Hound/angles.json").write_text(json.dumps(angles))
    (trial / "comparison.json").write_text(json.dumps(results, indent=2))
    print("PASS 33 actions, 457 joins, 6725 samples")


if __name__ == "__main__":
    test(*map(Path, sys.argv[1:4]))
