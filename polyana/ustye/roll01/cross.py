"""Triangle crossings. Preserve existing seams and split rigid overlaps from motion defects."""

import ctypes as ct

from morph import WORK, np, require
from scipy import sparse
from scipy.sparse.csgraph import connected_components


def hits(vertices, faces, weld, motion, dll=WORK / "tools/overlap.dll"):
    fn = ct.CDLL(str(dll.resolve())).intersections
    I, V = ct.c_int, ct.c_void_p
    fn.argtypes = [V, V, V, I, I, V, I, V, I]
    fn.restype = I
    rest = np.require(vertices, np.float64, "C")
    tri = np.require(faces, np.int32, "C")
    index = np.require(weld, np.int32, "C")
    motion = np.require(motion, np.float64, "C")
    require(
        rest.ndim == 2
        and rest.shape[1] == 3
        and index.shape == (len(rest),)
        and tri.ndim == 2
        and tri.shape[1] == 3
        and tri.min() >= 0
        and tri.max() < len(rest)
        and motion.shape[1:] == rest.shape
        and np.isfinite(motion).all(),
        "BVH inputs",
    )
    out = np.empty((max(256, 12288 * len(motion)), 3), dtype=np.int32)
    n = fn(
        rest.ctypes.data,
        tri.ctypes.data,
        index.ctypes.data,
        len(tri),
        len(rest),
        motion.ctypes.data,
        len(motion),
        out.ctypes.data,
        len(out),
    )
    require(0 <= n <= len(out), f"crossing buffer {n}/{len(out)}")
    return out[:n].copy()


def probe(b, v):
    weld = np.unique(b.v.round(5), axis=0, return_inverse=True)[1].ravel()
    return hits(b.v, b.f, weld, v)


def regions(b):
    weld = np.unique(b.v.round(5), axis=0, return_inverse=True)[1].ravel()
    tri = weld[b.f]
    adjacency = sparse.coo_matrix((np.ones(tri.size), (tri.ravel(), np.roll(tri, 1, 1).ravel())))
    n, labels = connected_components(adjacency, directed=False)
    component = labels[tri[:, 0]]
    tags = []
    for i in range(n):
        mask = labels[weld] == i
        name = b.names[np.argmax(np.bincount(b.dominant[mask]))]
        if mask.sum() > 1800:
            name = "core"
        elif mask.sum() > 600:
            name = "leg"
        elif name == "Chest":
            name = "plate"
        elif name.startswith("Paw"):
            name = "toe"
        tags.append(name)
    group = np.array(tags)[component]
    dominant = b.dominant[b.f]
    bone = np.where(dominant[:, 1] == dominant[:, 2], dominant[:, 1], dominant[:, 0])
    return component, group, np.array(b.names)[bone]


def describe(b, h, limit=40):
    comp, grp, bone = regions(b)
    d = {}
    for i, a, c in h:
        x = sorted([(grp[z], bone[z]) for z in [a, c]])
        label = ("self " if comp[a] == comp[c] else "") + " ".join(f"{g}/{n}" for g, n in x)
        d.setdefault(label, []).append(int(i))
    for k, w in sorted(d.items(), key=lambda x: -len(x[1]))[:limit]:
        print(k, len(w), len(set(w)), min(w), max(w))
    return d
