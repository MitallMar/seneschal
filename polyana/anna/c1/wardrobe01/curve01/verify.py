import sys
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


def areas(t, A, E):
    def normals(q):
        x, y, z = q[t].transpose(1, 0, 2)
        return np.cross(y - x, z - x)

    n, m = normals(A), normals(E)
    valid = norm(n) > 1e-5
    k = norm(m)[valid] / norm(n)[valid]
    return k.min(), k.max(), np.sum(((m * n).sum(1) <= 0) & valid)


w = Path.cwd()
v = sys.argv[1]


def pose(run, name):
    return [mesh(run + v + "_" + name + suffix) for suffix in "bf"]


def weights(row, key):
    assert row["bust"] == [1, 1]
    assert row["curves"] == [[1, int(key == "T"), int(key == "U")]] * 2


(b, B, T), (f, F, U) = pose("form", "Sfront")
dist, j = cKDTree(b).query(f)
ix = np.where(dist < 0.001)[0]
assert len(ix) == 93


def seam(p, q):
    return norm(q[ix] - p[j[ix]]).max() * 10


static = rows("form" + v)
assert len(static) == 44
for row in static:
    name = row["name"]
    weights(row, name[0])
    if not name.endswith("front"):
        continue
    (_, p, _), (_, q, _) = pose("form", name)
    print(
        name,
        "height",
        q[:, 2].max() - p[:, 2].min(),
        "seam mm",
        seam(p, q),
        "max delta cm",
        norm(p - B).max(),
        norm(q - F).max(),
    )
    assert norm(q - F).max() < 0.001
    if name == "Rfront":
        assert norm(p - B).max() < 0.001
for key in "STU":
    for n in ("body", "front"):
        frame = np.asarray(Image.open(w / ("form" + v) / (key + n + ".png")))[:, :, :3]
        mask = frame.max(2) > 20
        gap = (
            (~mask[455:496, 494:520]).sum(1)
            if n == "body"
            else (~mask[300:323, 497:517]).sum(1)
        )
        print(n, key, "gap px", np.median(gap))
if len(sys.argv) > 2:
    sys.exit()
a = rows("startS" + v)
for key, run in [("T", "midT"), ("U", "fullU")]:
    c = rows(run + v)
    assert len(a) == len(c) == 101
    for x, y in zip(a, c):
        weights(x, "S")
        weights(y, key)
        assert x["name"][1:] == y["name"][1:] and x["cam"] == y["cam"]
        assert np.allclose(x["eye"], y["eye"]) and abs(x["jaw"] - y["jaw"]) < 0.0001
    metrics = []
    for i in range(45):
        n = f"walk{i:03}"
        (_, p, _), (_, q, _) = pose("startS", n)
        (_, r, _), (_, s, _) = pose(run, n)
        metrics.append([seam(r, s), norm(q - s).max(), *areas(T, p, r)])
    print(
        run,
        "seam mm, face delta, area min/max/flips",
        np.min(metrics, 0),
        np.max(metrics, 0),
    )

    assert (
        np.max(metrics, 0)[0] < 0.001
        and np.max(metrics, 0)[1] < 0.001
        and np.max(metrics, 0)[4] == 0
    )
