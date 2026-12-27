"""Locate contacts in the untouched rig by bone, in the greave frame."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from collections import Counter

from base import *
from boot_test import Shoe, tree


def hit(b, l, pose, verts, faces):
    labels = np.array([node["name"] for node in b.g.nodes])[
        b.ids[np.arange(len(b.ids)), b.weights.argmax(1)]
    ]
    tag = l.tag
    own = np.isin(labels, ["Shin" + tag, "Foot" + tag, "Toe" + tag])
    tri = b.f[~own[b.f].any(1)]
    body = tree(b.skin(pose), tri)
    hits = tree(verts, faces).overlap(body)
    if not hits:
        return None
    ids, jj = np.array(hits).T
    v = points(np.linalg.inv(l.frame(pose)), verts[faces[ids].ravel()])
    return [
        len(hits),
        dict(Counter(labels[tri[jj, 0]]).most_common(3)),
        v.min(0).round().astype(int).tolist(),
        v.max(0).round().astype(int).tolist(),
    ]


def bare_probe(w, name):
    b = Body(w / "input" / name)
    boot = Shoe(w / "b01" / name / "boots.glb", b)
    for c, t in [("Climb", 6), ("Climb", 17), ("Climb", 21), ("Climb", 25), ("Block", 20)]:
        P = b.g.pose(c, [t / 60])[0] @ b.ibm
        for n, l in enumerate(legs(b)):
            fs = np.array_split(boot.f, 2)[n]
            s = hit(b, l, P, boot.skin(P), fs)
            if s:
                own = (b.ids == l.bone) & (b.weights > 0.88)
                mask = own.any(1) | (np.isin(b.ids, l.bones[2:]) * b.weights).sum(1).astype(bool)
                bare = hit(b, l, P, b.skin(P), b.f[mask[b.f].all(1)])
                print(name, c, t, l.tag, s, bare)


def identify(w, base, case, name):
    from equipment.rig import joined

    b = Body(w / base / name)
    v, f, tags = joined(w / case / name / "boot/raw.glb")
    labels = np.array([node["name"] for node in b.g.nodes])[
        b.ids[np.arange(len(b.ids)), b.weights.argmax(1)]
    ]
    for i in range(39):
        P = b.g.pose("Climb", [i / 60])[0] @ b.ibm
        skin = b.skin(P)
        for l in legs(b):
            mat = l.frame(P)
            obs = tree(points(mat, v), f)
            q = points(np.linalg.inv(mat), skin)
            faces = b.f[(q[b.f, 2].min(1) < l.L) & (q[b.f, 2].max(1) > 0)]
            mask = (q[faces].min(1) <= v.max(0)).all(1) & (q[faces].max(1) >= v.min(0)).all(1)
            faces = faces[mask]
            ix, fi = np.unique(faces.ravel(), return_inverse=True)
            hits = obs.overlap(tree(skin[ix], fi.reshape(-1, 3)))
            if hits:
                g, h = np.asarray(hits).T
                print(
                    name,
                    i,
                    l.tag,
                    len(g),
                    ",".join(sorted(set(labels[faces[h, 0]]))),
                    ",".join(sorted(set(tags[g]))[:4]),
                )


if __name__ == "__main__":
    w, base, case, *names = sys.argv[sys.argv.index("--") + 1 :]
    for name in names:
        if base == "input":
            bare_probe(Path(w), name)
        else:
            identify(Path(w), base, case, name)
