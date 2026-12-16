from pathlib import Path
import numpy as np


def mesh(name, part):
    f = Path("Copy/Saved/ChinQA") / (name + part + ".bin")
    x = f.read_bytes()
    n = int.from_bytes(x[:4], "little")
    p = np.frombuffer(x, "<f4", 12 * n, 4).reshape(4, n, 3)
    return p[0], p[3], np.frombuffer(x, "<u4", offset=4 + 48 * n).reshape(-1, 3)


if __name__ == "__main__":
    from scipy.spatial import cKDTree

    a = np.load("neutral.npz")
    keys = [k for k in a.files if not k.endswith("_t") and k not in ("Face", "Body")]
    source = np.vstack([a[k] for k in keys]) * [1, -1, 1]
    ref, p, t = mesh("control_Tfront", "g")
    dist, ix = cKDTree(source).query(ref)
    print(
        "mapped",
        keys,
        len(ref),
        len(source),
        len(np.unique(ix)),
        dist.max(),
        p.min(0),
        p.max(0),
    )
    assert dist.max() < 0.001
    slices = np.cumsum([0] + [len(a[k]) for k in keys])
    group = np.searchsorted(slices, ix, side="right") - 1
    assert (np.ptp(group[t], axis=1) == 0).all()
    np.savez(
        "indices.npz", ix=ix, keys=keys, slices=slices, group=group, ref=ref, tri=t
    )
    for n in ["Tfront", "walk007", "run021"]:
        ref, g, tri = mesh("control_" + n, "g")
        b, p, _ = mesh("control_" + n, "b")
        print(n, g.min(0), g.max(0), p.min(0), p.max(0))
        for k in (0, 1, 2, 4, 5):
            q = g[group == k]
            print(keys[k], q.min(0).round(1), q.max(0).round(1))
