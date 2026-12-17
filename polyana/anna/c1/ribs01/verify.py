"""Read the independent pose dumps and matched candidate shots; dimensions in cm."""

from pathlib import Path
import numpy as np, json
from PIL import Image
from shape import mesh

lab = Path("C:/Polyana/_work/Anna_Ribs01")
qa = lab / "Copy/Saved/ChinQA"
src = lab.parent / "Anna_T01/Copy/Saved/ChinQA"


def load(name, part="b"):
    return mesh(qa / (name + part + ".bin"))[1]


def width(p, t, heights):
    tri = p[t]
    edges = tri[(np.abs(tri[:, :, 0]) < 18).all(axis=1)]
    a, b = edges[:, [0, 1, 2]].reshape(-1, 3), edges[:, [1, 2, 0]].reshape(-1, 3)
    result = []
    for z in heights:
        m = (a[:, 2] < z) != (b[:, 2] < z)
        x = a[m, 0] + (b[m, 0] - a[m, 0]) * (z - a[m, 2]) / (b[m, 2] - a[m, 2])
        result.append(np.ptp(x))
    return np.array(result)


def normals(p, t):
    a, b, c = p[t].transpose(1, 0, 2)
    return np.cross(b - a, c - a)


_, T, t = mesh(qa / "look2_Tfrontb.bin")
assert np.array_equal(T, load("look2_Rfront"))
assert np.array_equal(T, mesh(src / "saved_Tfrontb.bin")[1])
for letter in "TVW":
    p = load("look2_" + letter + "front")
    assert np.array_equal(
        load("look2_" + letter + "front", "f"), load("look2_Tfront", "f")
    )
    z = np.arange(109, 120.01, 0.05)
    widths = width(p, t, z)
    q = p[(p[:, 2] > 120) & (p[:, 2] < 141) & (abs(p[:, 0]) < 15)]
    peak = q[q[:, 1].argmax()]
    print(
        letter,
        "waist Z",
        round(z[widths.argmin()], 2),
        "width",
        widths.min(),
        "peak XYZ",
        peak,
    )
    print("widths from 125 to 130", width(p, t, range(125, 131)))
    assert (
        np.max(abs(width(p, t, range(126, 131)) - width(T, t, range(126, 131)))) < 0.002
    )
    for lod in (0, 2, 4, 6):
        if lod and letter == "T":
            continue
        _, old, tri = mesh(src / f"saved_lod{lod}b.bin")
        name = letter + ("front" if not lod else f"lod{lod}")
        new = load("look2_" + name)
        keep = (old[:, 2] < 95) | (old[:, 2] > 142)
        assert np.array_equal(old[keep], new[keep])
        assert (np.sum(normals(old, tri) * normals(new, tri), axis=1) > 0).all()
        if letter == "W":
            assert np.max(np.linalg.norm(new - load("active_" + name), axis=1)) < 0.0001


def read(run):
    return json.loads((lab / run / "data.json").read_text())


rows = read("target/final")
assert len(rows) == 8
for row, stage in zip(rows, read("active")):
    assert row["name"] == stage["name"] and row["curves"] == [1, 1, 1, 0, 1]
    for k in ("body", "face", "traits", "hair", "lod"):
        assert row[k] == stage[k]
    assert row["traits"] == [1, 1] and row["hair"] == 5

    def pixels(run):
        return np.asarray(
            Image.open(lab / run / (row["name"] + ".png")).convert("RGB"), float
        )

    before = pixels("look2")
    after = pixels("target/final")
    assert before.shape == after.shape == (550, 1014, 3)
    print(row["name"], "mean absolute pixel difference", np.mean(abs(before - after)))
print("RIBS PASS")
