"""Independent local geometry labels for both front legs. Their absence is not whole-body clearance."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tracks import (
    GLB,
    HERE,
    LOCKS,
    OUT,
    act,
    apply,
    loaded,
    norm,
    np,
    read,
    require,
    rotate,
    write,
)

sys.path.insert(0, str(HERE.parent / "pilot"))
from forge.gltf import homogeneous, skin
from geometry import detect, groups


def patch(g, side):
    v, j, w, f = g.geometry()
    active = ((j == g.names.index("Carpus" + side)) & (w > 0.0001)).any(axis=1)
    faces = f[active[f].any(axis=1)]
    for _ in range(2):
        faces = f[np.isin(f, np.unique(faces)).any(axis=1)]
    ids, ix = np.unique(faces.ravel(), return_inverse=True)
    _, keep, remap = np.unique(v[ids].round(5), axis=0, return_index=True, return_inverse=True)
    ids = ids[keep]
    f = remap[ix].reshape(-1, 3)
    require(len(ids) == 312 and len(f) == 572, "patch topology")
    return v[ids], j[ids], w[ids], f


def flags(data, mat):
    v, j, w, f, block = data
    counts = np.zeros(len(mat), dtype=int)
    for k, i, jj in detect(skin(v, j, w, mat), f, block):
        counts[k] += 1
    return counts


def section(g, side):
    v, j, w, f = patch(g, side)
    block = groups(v, f)
    require(not list(detect(v[None], f, block)), "intersection in neutral")
    return v, j, w, f, block


def labels(pair, clips=None):
    g = GLB(pair[0])
    book = read(pair[1])
    parts = {s: section(g, s) for s in "LR"}
    out = {}
    for c, doc in book["clips"].items():
        if clips and c not in clips:
            continue
        t = np.arange(round(doc["duration"] * 240) + 1) / 240
        mat = g.forward(c, t) @ g.bind
        out[c] = {}
        for s in "LR":
            counts = flags(parts[s], mat)
            out[c][s] = [[int(i), int(v)] for i, v in enumerate(counts) if v]
    return out


def sweep(g, frame, angles, side="R"):
    """Rotate only the toe bone about carpus-local transverse axis. Wrist and toe pivot stay fixed."""
    data = section(g, side)
    sk = g.forward("run", [frame / 60])[0]
    m = sk @ g.bind
    i, j = g.names.index("PawF" + side), g.names.index("Carpus" + side)
    pin, ax = sk[i, :3, 3], m[j, :3, 0]
    r = rotate(ax / norm(ax), np.radians(angles))
    c = np.broadcast_to(m, (len(r), *m.shape)).copy()
    c[:, i] = homogeneous(r, pin - act(r, pin)) @ m[i]
    offset = apply(c[:, i], g.forward()[0, i, :3, 3]) - pin
    require(
        norm(offset).max() < 2e-6 and np.array_equal(c[:, j], np.broadcast_to(m[j], c[:, j].shape)),
        "unexpected proximal change",
    )
    return flags(data, c)


def blank_control():
    pairs = loaded()
    data = {}
    for k, pair in pairs.items():
        subset = ["run", "start", "stop", "trotRun", "runTrot"] if k == "DI-0001@v10" else None
        data[k] = {"inputs": LOCKS["catalog"][k], "hits": labels(pair, subset)}
        print(k, {s: sum(len(d[s]) for d in data[k]["hits"].values()) for s in "LR"}, flush=True)
    return data


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    write(OUT / "intersections.json", blank_control())
