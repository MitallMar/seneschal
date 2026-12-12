"""Виды в DiffuseUV без прохода через атлас Tripo. Расстояния в мм."""

import json
import sys
import time
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

root = Path(sys.argv[-1])
cache = root / "cache"
out = root / "results"
bundle = root.parents[1] / "02_Наша_версия/05_MetaHuman/B1_bake"
layers = root.parents[2] / "Blender/_ref/anna/head_views/max"
assert json.loads((out / "fit.json").read_text())["median_mm"] < 2
data = np.load(cache / "uv.npz")
ix = data["idx"]
P = data["P"]
N = data["N"]
size = 4096
sat = lambda f: np.clip(f, 0, 1)


def smooth(f):
    v = sat(f)
    return v * v * (3 - 2 * v)


def read(path):
    return np.asarray(Image.open(path))


def gather(a, xy):
    # remap OpenCV допускает стороны до 32766
    n = len(xy)
    m = np.pad(xy, ((0, -n % 512), (0, 0)), mode="edge")
    b = cv.remap(
        a,
        (m * a.shape[0] - 0.5).reshape(-1, 512, 2),
        None,
        cv.INTER_LINEAR,
        borderMode=cv.BORDER_REPLICATE,
    )
    return b.reshape(len(m), -1)[:n].astype("f")


def batches(n):
    for i in range(0, n, 350000):
        yield slice(i, i + 350000)


def camera(cam):
    d = np.array(cam["dir"], "f")
    d /= np.linalg.norm(d)
    u = np.cross(np.array([0, 0, 1], "f"), d)
    u /= np.linalg.norm(u)
    return np.stack((u, np.cross(u, d), d), 1), np.array(cam["center"], "f") * 1000


for d, right in [([0, -1, 0], [1, 0, 0]), ([1, 0, 0], [0, 1, 0])]:
    basis, _ = camera({"dir": d, "center": [0] * 3})
    assert np.allclose(basis[:, 0], right) and np.allclose(basis[:, 1], [0, 0, -1])


def accumulate(folder, name, cam, detail):
    t = time.time()
    scale = cam["ortho"] * 1000
    res = cam["res"]
    R, c = camera(cam)
    k = min(res, round(scale / 0.17))
    depth = np.full((k * k,), -1e4, "f")

    def coords(s):
        pp = (P[s] - c) @ R
        xy = pp[:, :2] / scale + 0.5
        a = np.floor(xy * k).astype("i")
        good = (a.min(1) >= 0) & (a.max(1) < k)
        return xy, pp[:, 2], np.clip(a[:, 1] * k + a[:, 0], 0, k * k - 1), good

    for s in batches(len(P)):
        xy, z, j, ok = coords(s)
        np.maximum.at(depth, j[ok], z[ok])
    far = depth < -9000
    depth[far] = cv.dilate(depth.reshape(k, k), np.ones((3, 3), "B")).ravel()[far]
    lo, mid, full, mask = [
        read(folder / ("B_" + name + "_" + nm + ".png"))
        for nm in [f"lo{res // 2}", f"mid{res}", f"R{2 * res}", f"mask{res}"]
    ]
    used = 0
    for s in batches(len(P)):
        xy, z, j, ok = coords(s)
        cos = N[s] @ R[:, 2]
        ok &= (z >= depth[j] - 0.52) & (cos > 0.065)
        if not ok.any():
            continue
        a = xy[ok]
        m = gather(mask, a)[:, 0] / 255
        keep = m > 0.01
        if not keep.any():
            continue
        point = np.flatnonzero(ok)[keep] + s.start
        a = a[keep]
        m = m[keep]
        co = cos[ok][keep]
        m *= smooth(np.minimum(a, 1 - a).min(1) / 0.065)
        x, y, h = P[point].T
        if name.startswith("07"):
            m *= smooth((22 - abs(h - 255)) / 8) * smooth((-y - 65) / 20)
        if name.startswith("09"):
            m *= smooth((x - 20) / 18) * smooth((h - 181) / 18) * smooth((306 - h) / 17)
        if name.startswith("10"):
            m *= smooth(
                (61 - np.sqrt((x - 99) ** 2 + (y - 38) ** 2 + (h - 241) ** 2)) / 18
            )
        if name.startswith("11"):
            m *= (
                smooth((176 - h) / 22) * smooth((h - 110) / 20) * smooth((-y - 40) / 30)
            )
        L = gather(lo, a)
        M = gather(mid, a)
        H = gather(full, a)
        for level, (vals, pw) in enumerate([(L, 1.5), (M - L, 4), (H - M, 10)]):
            if detail and level == 0:
                continue
            w = m * co**pw * (cam["weight"] if level else 1)
            S[level, point, :3] += vals * w[:, None]
            S[level, point, 3] += w
        used += len(point)
    print(name, used, round(time.time() - t, 1), "s", flush=True)


base = read(bundle / "anna_skin_on_mh_uv_4096_fill.png")[:, :, :3]
S = np.zeros((3, len(P), 4), "f")
stats = {}
x, y, z = P.T
face = (abs(x - 5) < 68) & (y < -75) & (z > 134) & (z < 304) & (N[:, 1] < -0.1)


def save(name, anchor=None):
    col = np.zeros((size * size, 3), "B")
    for s in batches(len(P)):
        a, b, c = S[:, s]
        x, y, z = P[s].T
        # Нейтральная подложка для областей за пределами исходной головы.
        old = base.reshape(-1, 3)[ix[s]].astype("f")
        healthy = (
            (old.max(1) > 88) & (old[:, 0] >= old[:, 2]) & (old[:, 0] - old[:, 1] > 7)
        )
        neutral = np.array([208, 154, 129], "f")
        fallback = (
            neutral + (old - neutral) * (healthy * smooth((z - 108) / 28))[:, None]
        )
        recv = 0.012
        tone = (a[:, :3] + recv * fallback) / (a[:, 3:] + recv)
        color = tone + b[:, :3] / (b[:, 3:] + 0.003) + c[:, :3] / (c[:, 3:] + 0.003)
        # Внутренние поверхности рта и глаз не должны получать рисунок кожи головы.
        mouth = (
            (y < -32)
            & (y > -99)
            & (abs(x - 6) < 32)
            & (abs(z - 182) < 18)
            & (a[:, 3] < 0.015)
        )
        color[mouth] = [91, 38, 38]
        # Не переносим зрачок на внутреннюю поверхность глазницы.
        for center in eyes_mm:
            dist = np.linalg.norm(P[s] - center, axis=1)
            weight = smooth((15.7 - dist) / 1.0)[:, None]
            color += (np.array([135, 71, 60], "f") - color) * weight
        # У исходного скана нет ключиц. Уводим край проекции в нейтральную подложку.
        color = neutral + (color - neutral) * smooth((z - 101) / 42)[:, None]
        if anchor is not None:
            lateral = abs(x - 5)
            falloff = (
                smooth((24 - abs(z - 222)) / 9)
                * smooth((lateral - 20) / 12)
                * smooth((93 - lateral) / 13)
            )
            factor = falloff * smooth((-y - 20) / 25) * smooth((-N[s, 1] + 0.02) / 0.22)
            active = factor > 0
            if active.any():
                xy = np.c_[x[active], 240 - z[active]] / 360 + 0.5
                ref = gather(anchor, xy)[:, :3]
                # Передаём цветность без боковой тени фронтального снимка.
                delta = ref - color[active]
                lum = delta @ np.array([0.2126, 0.7152, 0.0722], "f")
                color[active] += (
                    np.clip(delta - lum[:, None], -12, 12) * factor[active, None]
                )
        col[ix[s]] = np.clip(color + 0.5, 0, 255)
    tex = col.reshape(size, size, 3)
    known = np.zeros(size * size, "B")
    known[ix] = 1
    known = known.reshape(size, size)
    # Добавляем отступ только за пределами UV, без циклического перехода через край.
    for _ in range(16):
        step = cv.dilate(known, np.ones((3, 3), "B"))
        patch = np.where(step != known)
        if not len(patch[0]):
            break
        wt = cv.boxFilter(
            known, cv.CV_16U, (3, 3), normalize=False, borderType=cv.BORDER_CONSTANT
        )[patch]
        sm = cv.boxFilter(
            tex, cv.CV_16U, (3, 3), normalize=False, borderType=cv.BORDER_CONSTANT
        )[patch]
        tex[patch] = np.rint(sm / wt[:, None]).astype("B")
        known = step
    Image.fromarray(tex).save(out / (name + ".png"), compress_level=2)
    audit(name, tex)


def audit(name, tex):
    a = tex.reshape(-1, 3)[ix[face]]
    stats[name] = {
        "face_samples": len(a),
        "dark_pixels": int((a.max(1) < 20).sum()),
        "median_rgb": np.median(a, 0).tolist(),
    }
    print(name, stats[name], flush=True)


mesh = np.load(cache / "b1.npz")
V = np.load(cache / "positions_mm.npy")
eyes_mm = []
for k in (3, 4):
    eye = V[np.unique(mesh["F"][mesh["mat"] == k])]
    eyes_mm.append((eye.min(0) + eye.max(0)) / 2)
audit("A", base)
for num, src in enumerate(["layers_v2", "layers_artist_eyes", "layers_artist_zones"]):
    folder = layers / src
    for name, cam in json.loads((folder / "views.json").read_text()).items():
        accumulate(folder, name, cam, num > 0)
    if num == 0:
        save("B_direct")
        save("D_anchor", read(folder / "B_front_R4096.png"))
    if num == 2:
        save("C_detail")
stats["coverage_visible"] = float(np.mean(S[0, :, 3] > 0.01))
(out / "projection.json").write_text(json.dumps(stats, indent=2))
assert (
    max(stats[k]["dark_pixels"] for k in ("B_direct", "C_detail", "D_anchor"))
    <= stats["A"]["dark_pixels"]
)
