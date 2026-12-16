from pathlib import Path
import numpy as np, json, sys
from scipy.spatial import cKDTree
from PIL import Image
from meshio import mesh

v = sys.argv[1]
a, c = [json.loads(Path(n, "data.json").read_text()) for n in ("control", v)]
assert len(a) == len(c) == 301


def norm(x):
    return np.linalg.norm(x, axis=-1)


for x, y in zip(a, c):
    assert x["name"] == y["name"] and x["cam"] == y["cam"]
    for row, run in [(x, "control"), (y, v)]:
        assert (
            row["bust"] == [1, 1] and row["curves"] == [[1, 1]] * 2 and row["fov"] == 47
        )
        assert row["active"] == [0, 0, 10000, 10000] and row["hair"] == 5
        assert row["actual"] == [[0, 0, -1, -1]] * 2
        assert np.allclose(row["loc"], row["follow"], rtol=0, atol=0.0001)
        assert row["tailor"] == ([] if run == "control" else [1])
        with Image.open(Path(run, row["name"] + ".png")) as im:
            assert im.size == (1014, 550)
            im.load()
    assert np.allclose(x["eye"], y["eye"]) and abs(x["jaw"] - y["jaw"]) < 0.0001
    # Lower ankle, on the planted side, must remain at its original transform.
    foot = min(("foot_l", "foot_r"), key=lambda k: x["rig"]["Body"][k][2])
    assert np.allclose(
        x["rig"]["Body"][foot], y["rig"]["Body"][foot], atol=0.0001, rtol=0
    )
b, B, t = mesh("control_Tfront", "b")
f, F, _ = mesh("control_Tfront", "f")
dist, j = cKDTree(b).query(f)
ix = np.where(dist < 0.001)[0]
assert len(ix) == 93


def normals(x, t):
    a, b, c = x[t].transpose(1, 0, 2)
    return np.cross(b - a, c - a)


def flips(x, y, t):
    u = normals(x, t)
    v = normals(y, t)
    return np.flatnonzero(((u * v).sum(1) <= 0) & (norm(u) > 1.0e-5))


group = np.load("indices.npz")["group"]
values = []
bad = set()
for x in a:
    n = x["name"]
    if n != "Tfront" and not n.startswith(("walk", "run")):
        continue
    ((_, p, t), (_, q, _), (_, g, u)), ((_, r, _), (_, s, _), (_, h, o)) = [
        [mesh(run + "_" + n, c) for c in "bfg"] for run in ("control", v)
    ]
    assert np.array_equal(u, o)
    if n == "Tfront":
        assert norm(p - r).max() < 0.001
    assert norm((q - s)[f[:, 2] > 148]).max() < 0.001
    vbad = flips(g, h, u)
    bad.update(vbad)
    values.append(
        [
            norm(r[j[ix]] - s[ix]).max() * 10,
            norm(q - s).max(),
            len(flips(p, r, t)),
            len(vbad),
            norm(p - r).max(),
            abs(g[:, 2].min() - h[:, 2].min()),
        ]
    )
values = np.array(values)
print(
    "seam mm, face cm, body and outfit reversed normals, max body cm, boot floor cm",
    len(values),
    values.max(0),
    "indices",
    values.argmax(0),
)
print("garment by group", np.bincount(group[u[list(bad), 0]], minlength=9))
print(
    "rig delta",
    np.max([norm(np.array(x["loc"]) - np.array(y["loc"])) for x, y in zip(a, c)], 0),
)
for run in ("control", v):
    contacts = json.load(open(run + "/contacts.json"))
    assert len(contacts) == 99
    print(
        run,
        {
            k: sum(k in row for row in contacts.values())
            for k in sorted(set().union(*(row.keys() for row in contacts.values())))
        },
    )


assert len(values) == 99 and values[:, 0].max() < 0.001
assert values[:, -1].max() < 0.001
for row in contacts.values():
    assert not (
        set(row)
        - {
            "hem_pants",
            "pants_book",
            "pants_left",
            "pants_right",
            "skin_coat",
            "skin_pants",
            "skin_left",
            "skin_right",
        }
    )
