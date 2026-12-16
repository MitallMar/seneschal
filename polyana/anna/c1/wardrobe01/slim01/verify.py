import numpy as np
from pathlib import Path
import json
from scipy.spatial import cKDTree
from PIL import Image


def mesh(name):
    x = Path("Copy/Saved/ChinQA/" + name + ".bin").read_bytes()
    n = int.from_bytes(x[:4], "little")
    v, _, _, p = np.frombuffer(x, "<f4", 12 * n, 4).reshape(4, n, 3).astype(float)
    return v, p, np.frombuffer(x, "<u4", offset=4 + 48 * n).reshape(-1, 3)


def norm(x):
    return np.linalg.norm(x, axis=-1)


def rows(run):
    result = json.loads(Path(run, "data.json").read_text())
    for r in result:
        with Image.open(Path(run, r["name"] + ".png")) as im:
            assert im.size == (1014, 550)
            im.load()
        assert r["active"] == [0, 0, 10000, 10000] and r["hair"] == 5
        assert r["actual"] == [[0, 0, -1, -1]] * 2 and r["fov"] == 47
        assert np.allclose(r["loc"], r["follow"], rtol=0, atol=0.0001)
        for k in ("head", "neck_01", "neck_02"):
            assert np.allclose(
                r["rig"]["Body"][k], r["rig"]["Face"][k], rtol=0, atol=0.0001
            )
    return result


b, B, T = mesh("silhouettet8_Efrontb")
f, F, U = mesh("silhouettet8_Efrontf")
dist, j = cKDTree(b).query(f)
ix = np.where(dist < 0.001)[0]
assert len(ix) == 93


def seam(body, face):
    return norm(face[ix] - body[j[ix]]).max() * 10


for row in rows("silhouettet8"):
    n = row["name"]
    assert row["bust"] == [1, 1] and row["slim"] == [float(n[0] == "S")] * 2
    if not n.endswith("front"):
        continue
    _, p, _ = mesh("silhouettet8_" + n + "b")
    _, q, _ = mesh("silhouettet8_" + n + "f")
    chin = q[(abs(f[:, 0]) < 2.8) & (f[:, 1] > 10) & (f[:, 2] > 146), 2].min()
    h = q[:, 2].max() - p[:, 2].min()
    print(
        n,
        "height,heads,seam mm,max difference cm",
        h,
        h / (q[:, 2].max() - chin),
        seam(p, q),
        norm(p - B).max(),
        norm(q - F).max(),
    )
    if n == "Rfront":
        assert norm(p - B).max() < 0.001 and norm(q - F).max() < 0.001
a, e = rows("old"), rows("thint8")
assert len(a) == len(e) == 98
for x, y in zip(a, e):
    assert x["cam"] == y["cam"] and x["name"][1:] == y["name"][1:]
    assert (
        x["bust"] == y["bust"] == [1, 1] and x["slim"] == [0, 0] and y["slim"] == [1, 1]
    )
    assert np.allclose(y["rig"]["Face"]["head"][3:], 0.91)

for key in ("jaw", "eye"):
    a0, e0 = [np.array([r[key] for r in d]) for d in [a, e]]
    print(key, np.ptp(a0, axis=0), abs(a0 - e0).max())
for d in (a, e):
    print("ankle Y range", np.ptp([r["rig"]["Body"]["foot_l"][1] for r in d[8:53]]))


def areas(t, A, E):
    def normals(q):
        x, y, z = q[t].transpose(1, 0, 2)
        return np.cross(y - x, z - x)

    n, m = normals(A), normals(E)
    valid = norm(n) > 1e-5
    k = norm(m)[valid] / norm(n)[valid]
    return k.min(), k.max(), np.sum(((m * n).sum(1) <= 0) & valid)


metrics = []
for i in range(45):
    name = f"_walk{i:03}"
    pb, pf, qb, qf = [
        mesh(run + name + k)[1] for run in ["old", "thint8"] for k in "bf"
    ]
    neck = U[(f[U, 2].min(1) < 150) & (f[U, 2].max(1) > 134)]
    metrics.append(
        [
            seam(pb, pf),
            seam(qb, qf),
            pb[:, 2].min(),
            qb[:, 2].min(),
            qb[:, 2].min() - pb[:, 2].min(),
            *areas(neck, pf, qf),
            *areas(T, pb, qb),
        ]
    )
m = np.array(metrics)
print("seams mm, soles and delta cm, neck and body area min/max/flips")
print("min", m.min(0), "max", m.max(0), "worst frame", m.argmax(0))
