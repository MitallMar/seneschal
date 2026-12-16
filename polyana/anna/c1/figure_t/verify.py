import json, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree


def mesh(name):
    raw = Path(name).read_bytes()
    n = int.from_bytes(raw[:4], "little")
    p = np.frombuffer(raw, "<f4", 12 * n, 4).reshape(4, n, 3)
    return p[0], p[3]


def pair(name):
    return [mesh(str(name) + part + ".bin") for part in "bf"]


root = Path("Copy/Saved/ChinQA")
src = pair("../Anna_Curve01/Copy/Saved/ChinQA/midTa4_Tfront")


def width(path, z):
    raw = Path(str(path) + "b.bin").read_bytes()
    n = int.from_bytes(raw[:4], "little")
    p = np.frombuffer(raw, "<f4", 12 * n, 4).reshape(4, n, 3)[3]
    t = np.frombuffer(raw, "<u4", offset=4 + 48 * n).reshape(-1, 3)
    edges = t[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    a, b = p[edges].transpose(1, 0, 2)
    m = (a[:, 2] < z) != (b[:, 2] < z)
    a, b = a[m], b[m]
    points = a + (b - a) * ((z - a[:, 2]) / (b[:, 2] - a[:, 2]))[:, None]
    return np.ptp(points[abs(points[:, 0]) < 22, 0])


def rows(name):
    return json.loads(Path(name, "data.json").read_text())


for name in ("rig", "saved"):
    state = pair(root / (name + "_Tfront"))
    for (r, new), (ref, old) in zip(state, src):
        assert np.allclose(r, ref)
        error = np.linalg.norm(new - old, axis=1).max()
        print(name, "max cm", error)
        assert error < 0.0001
    height = state[1][1][:, 2].max() - state[0][1][:, 2].min()
    print(name, "height", height)
    assert abs(height - 181.684) < 0.002
    for i in range(8):
        path = root / (name + "_lod" + str(i))
        (b, B), (f, F) = pair(path)
        dist, j = cKDTree(b).query(f)
        ix = np.where(dist < 0.001)[0]
        mm = np.linalg.norm(F[ix] - B[j[ix]], axis=1).max() * 10
        assert len(ix) >= 13 and mm < 0.01
        row = rows(name)[1 + i]
        assert row["render"] == [[i // 2, i // 2, -1, -1], [i, i, 10000, 10000]]
        print(i, len(ix), mm, width(path, 119), width(path, 90))
data = rows("saved")
assert data == rows("rig")
clean = rows("target/final")
assert len(clean) == len(data) == 416
for a, b in zip(data, clean):
    assert {k: v for k, v in a.items() if k not in ("render", "dump")} == b
    assert b["curves"] == [1, 1, 1] and b["traits"] == [1, 1] and b["hair"] == 5
    assert np.allclose(b["body"]["head"][3:], 0.91)
    assert np.allclose(b["body"]["head"], b["face"]["head"], atol=0.0001)
for k in ["eye", "right", "blink", "jaw"]:
    span = np.ptp([r[k] for r in clean[10:]], axis=0)
    print(k, span)
    assert np.max(span) > 0.25
assert len(list(Path("target/final").glob("gaze*.png"))) == 406
print("FIGURE VERIFIED")
