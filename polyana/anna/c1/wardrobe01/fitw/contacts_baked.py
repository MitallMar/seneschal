"""Blender BVH tests on reconstructed UE render triangles. Run in the lab."""

from pathlib import Path
import numpy as np, sys, json
from mathutils.bvhtree import BVHTree
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from meshio import mesh

run = sys.argv[sys.argv.index("--") + 1]
mp = np.load("bakedmap.npz")
group = mp["group"]
idx = mp["ix"]
keys = ["coat", "pants", "left", "right", "book", "belt", "bags", "spec", "clasp"]
ref, g, t = mesh(run + "_Tfront", "g")
bref, b, bt = mesh(run + "_Tfront", "b")
assert np.array_equal(ref, mp["ref"]) and np.array_equal(t, mp["tri"])
ref=mp["original"]
vtag = group[t[:, 0]]
parts = {k: t[vtag == i] for i, k in enumerate(keys)}
visible = (abs(bref[:, 0]) > 40) | ((bref[:, 2] > 134) & (abs(bref[:, 0]) < 9))
parts["hand"] = bt[(abs(bref[bt, 0]) > 40).any(1)]
parts["neck"] = bt[((bref[bt, 2] > 134) & (abs(bref[bt, 0]) < 9)).any(1)]
parts["skin"] = bt[~visible[bt].any(1)]
parts["hem"] = parts["coat"][
    (g[parts["coat"], 2].min(1) < 112) & (np.abs(g[parts["coat"], 0]).max(1) < 30)
]
parts["arm"] = parts["coat"][np.abs(ref[parts["coat"], 0]).min(1) > 30]
parts["cuff"] = parts["coat"][np.abs(ref[parts["coat"], 0]).max(1) > 39]
pairs = [
    ("hem", "pants"),
    ("hem", "book"),
    ("hem", "bags"),
    ("pants", "book"),
    ("pants", "bags"),
    ("pants", "left"),
    ("pants", "right"),
    ("hand", "arm"),
    ("neck", "coat"),
    ("skin", "coat"),
    ("skin", "pants"),
    ("skin", "left"),
    ("skin", "right"),
    ("coat", "belt"),
    ("coat", "spec"),
]
for k in ["hand", "arm"]:
    pairs.extend((k, n) for n in ["belt", "bags", "book", "pants", "hem", "spec"])
# Count full contact and the outer panels separately. The source has hidden
# closing fans. Verify ids and incidence in the original LOD0 before excluding.
for k, hub, size in [("hem", 458, 43), ("left", 8323, 34), ("right", 11726, 34)]:
    fan = (idx[parts[k]] == hub).any(1)
    assert fan.sum() == size
    parts[k + "Outer"] = parts[k][~fan]
pairs.extend([("hemOuter", "pants"), ("pants", "leftOuter"), ("pants", "rightOuter")])
local = {k: np.unique(t, return_inverse=True) for k, t in parts.items()}


def tree(data, key):
    ids, inv = local[key]
    return BVHTree.FromPolygons(
        data[ids].tolist(), inv.reshape(-1, 3).tolist(), all_triangles=True
    )


def check(name):
    _, p, _ = mesh(run + "_" + name, "g")
    _, q, _ = mesh(run + "_" + name, "b")
    pv = p
    qv = q
    trees = {
        k: tree(qv if k in ("hand", "neck", "skin") else pv, k)
        for k, tri in parts.items()
        if k not in ("clasp", "cuff")
    }
    out = {}
    for l, r in pairs:
        res = trees[l].overlap(trees[r])
        if not res:
            continue
        i, j = np.array(res).T
        if l == "hand" and r == "arm":
            keep = abs(ref[parts[r][j], 0]).max(1) < 41
            i = i[keep]
            j = j[keep]
            if not len(i):
                continue
        out[l + "_" + r] = [len(i), np.unique(i).tolist(), np.unique(j).tolist()]
    return out


frames = ["Tfront"] + [
    f"{n}{i:03d}"
    for n, nn in [("walk", 45), ("run", 53)]
    for i in ([0, 7, 21] if run == "pilot" else range(nn))
]
data = {f: check(f) for f in frames}
Path(run, "contacts.json").write_text(json.dumps(data))
for k in sorted(set().union(*(row.keys() for row in data.values()))):
    vals = [r.get(k, [0])[0] for r in data.values()]
    print(
        k,
        vals[0],
        sum(bool(x) for x in vals),
        sum(vals),
        max(vals),
        frames[np.argmax(vals)],
    )
