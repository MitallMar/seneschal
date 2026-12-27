"""Offline guard. This process may only communicate exclusions to training."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import Stage, arrayfile, digest, mv, norm, np, pair_map, read, rotation, write
from scipy.spatial.distance import cdist


def signature(p):
    # Centre at pelvis, align transverse frame by the chest, normalize to RMS metres.
    x = p[:, 1:] - p[:, 1, None]
    d = x[:, 3]
    R = rotation("z", np.rad2deg(np.arctan2(d[:, 0], d[:, 1])))
    return mv(R[:, None], x).reshape(len(x), -1) / np.sqrt(31)


def nearest(a, b):
    return np.concatenate([cdist(row, b).min(1) for row in np.array_split(a, max(1, len(a) // 128))])


def guard(root, parts):
    stage = Stage(root)
    mirror = pair_map(stage.rig)
    orig = []
    vd = []
    for version in ("v10", "v11"):
        folder = root / "vault" / version
        files = list(folder.glob("*.npz"))
        assert len(files) == 33
        for f in files:
            pose = arrayfile(f)
            assert pose["names"].tolist() == stage.rig.names
            P = pose["P"]
            orig.append(P)
            v = f.with_suffix(".npy")
            if v.is_file():
                i = len(P) // 2
                d = norm(np.load(v) - stage.deform(pose["G"][i], P[i])).max() * 1000
                vd.append(float(d))
    assert len(vd) == 6 and max(vd) < 0.05, vd
    orig = np.concatenate(orig)
    assert len(orig) == 3412

    def both(x):
        return np.concatenate([signature(x), signature(x[:, mirror] * [-1, 1, 1])])

    ref = both(orig)
    splits = {}
    prior = []
    for part in parts:
        d = root / "corpus" / part
        info = read(d / "info.json")
        for f, h in info["sha"].items():
            assert digest(d / f) == h
        poses = arrayfile(d / "poses.npz")["P"]
        x = signature(poses)
        dist = nearest(x, ref)
        keep = dist > 0.045
        sep = None
        if prior:
            cross = nearest(x, np.concatenate(prior))
            keep &= cross > 0.025
            sep = float(cross[keep].min())
        assert keep.mean() > 0.70
        prior.append(both(poses[keep]))
        selected = np.flatnonzero(keep)
        write(d / "selected.json", selected.tolist())
        splits[part] = dict(
            total=len(x),
            selected=len(selected),
            nearest_source_m=float(dist[keep].min()),
            nearest_other_set_m=sep,
            seed=info["seed"],
            hash=digest(d / "selected.json"),
            hash_info=digest(d / "info.json"),
        )
        print(part, splits[part], flush=True)
    name = "guard-smoke" if parts == ["smoke"] else "guard"
    write(root / "logs" / (name + ".json"), dict(splits=splits, all_frames=len(orig), vertex_max_mm=vd))
    print("SPLIT_OK", len(orig), max(vd))


if __name__ == "__main__":
    guard(Path(sys.argv[1]), sys.argv[2:])
