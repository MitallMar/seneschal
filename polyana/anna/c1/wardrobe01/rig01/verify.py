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


b, B, T = mesh("set4_Afrontb")
f, F, U = mesh("set4_Afrontf")
dist, j = cKDTree(b).query(f)
ix = np.where(dist < 0.001)[0]
assert len(ix) == 93


def seam(body, face):
    return norm(face[ix] - body[j[ix]]).max() * 10


for run in ("set4",):
    for row in rows(run):
        n = row["name"]
        if not n.endswith("front"):
            continue
        _, p, _ = mesh(run + "_" + n + "b")
        _, q, _ = mesh(run + "_" + n + "f")
        chin = q[(abs(f[:, 0]) < 2.8) & (f[:, 1] > 10) & (f[:, 2] > 146), 2].min()
        top = q[:, 2].max()
        h = top - p[:, 2].min()
        print(
            run,
            n,
            "cm,units,mm seam,cm bust",
            h,
            h / (top - chin),
            seam(p, q),
            (p - B)[(b[:, 2] > 105) & (b[:, 2] < 134), 1].max(),
        )
        if n.startswith("R"):
            print("rollback", norm(p - B).max(), norm(q - F).max())
        if n.startswith("E"):
            roi = (f[:, 2] > 149) & (abs(f[:, 0]) > 9)
            target = F * 0.91 + [0, 0, 8 + 0.09 * 147.83377]
            print(
                "upper sides scale residual mm",
                roi.sum(),
                norm(q[roi] - target[roi]).max() * 10,
            )

a, e = rows("A04"), rows("E04")
assert len(a) == len(e) == 96
for x, y in zip(a, e):
    assert x["cam"] == y["cam"] and x["name"][1:] == y["name"][1:]
    assert x["bust"] == [0, 0] and y["bust"] == [1, 1]
    assert np.allclose(y["rig"]["Face"]["head"][3:], 0.91)
for key in ("jaw", "eye"):
    a0, e0 = [np.array([r[key] for r in d]) for d in [a, e]]
    print(key, np.ptp(a0, axis=0), abs(a0 - e0).max())
for d in (a, e):
    print("ankle Y range", np.ptp([r["rig"]["Body"]["foot_l"][1] for r in d[6:51]]))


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
    pb, pf, qb, qf = [mesh(run + name + k)[1] for run in ["A04", "E04"] for k in "bf"]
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


sw = rows("switch")
assert sw[-1]["eye"] == sw[-3]["eye"] and sw[-1]["jaw"] == sw[-3]["jaw"]
print("switch", [(r["name"], r["eye"], r["jaw"]) for r in sw[-3:]])
print("neck triangles", len(neck))
print(
    "body and neck static",
    areas(T, B, mesh("set4_Efrontb")[1]),
    areas(neck, F, mesh("set4_Efrontf")[1]),
)
for col in "AEFG":
    _, p, _ = mesh("set4_" + col + "frontb")
    waist = p[(abs(b[:, 2] - 105) < 1) & (abs(b[:, 0]) < 20), 0]
    print(col, "waist sample cm", np.ptp(waist))
for label in "AE":
    row = next(x for x in rows("set4") if x["name"] == label + "front")
    rig = row["rig"]["Body"]
    print(
        label,
        "heights",
        [(k, round(rig[k][2], 4)) for k in ("pelvis", "thigh_l", "calf_l", "foot_l")],
    )

# Localise the largest ratio in the walk, including both absolute areas.
frame = int(m[:, 9].argmax())


def mm2(p):
    x, y, z = p[T].transpose(1, 0, 2)
    return 50 * norm(np.cross(y - x, z - x))


s0, s1 = [mm2(mesh(f"{run}_walk{frame:03}b")[1]) for run in ("A04", "E04")]
ratio = np.divide(s1, s0, where=s0 > 0.0005, out=np.zeros_like(s0))
k = int(ratio.argmax())
print("peak", frame, k, b[T[k]].mean(0), s0[k], s1[k], np.percentile(ratio, 99))
assert m[:, :2].max() < 0.001 and not m[:, [7, 10]].any()
assert len(sw) == 9 and len(rows("set4")) == 42
assert np.array_equal(B, mesh("set4_Rfrontb")[1]) and np.array_equal(
    F, mesh("set4_Rfrontf")[1]
)
