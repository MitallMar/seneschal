import numpy as np, json, sys
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from meshio import mesh

mp = np.load("indices.npz")
k = mp["group"]
ix = mp["ix"]
r, g, t = mesh("control_Tfront", "g")
d = np.load("a4/T.npz")
for key, j, name in [("Book", 4, "pants_book"), ("Pouches", 6, "hem_bags")]:
    a = d[key]
    tri = d[key + "_t"]
    x = tri.flatten()
    y = np.roll(tri, 1, 1).flatten()
    n, gr = connected_components(
        coo_matrix((np.ones(len(x)), (x, y)), shape=(len(a), len(a))), directed=False
    )
    r = t[k[t[:, 0]] == j]
    ids = gr[ix[r[:, 0]] - mp["slices"][j]]
    for v in ["control", sys.argv[1]]:
        h = json.load(open(v + "/contacts.json"))
        print(
            v,
            key,
            np.bincount(
                [i for row in h.values() if name in row for i in ids[row[name][2]]]
            ),
        )
        if v != "control":
            for i in np.unique(
                [i for row in h.values() if name in row for i in ids[row[name][2]]]
            ):
                q = a[gr == i]
                print(i, len(q), q.min(0).round(1), q.max(0).round(1))
            if j == 6:
                for tag, row in h.items():
                    if name in row:
                        b = g[r[row[name][2]]].mean(1)
                        print(tag, row[name][0], b.mean(0).round(1))
