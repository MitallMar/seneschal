"""Court steel, russet hide, oxblood wool. Object space grain, UV-packed by Equipment Workshop."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from base import RECIPE, require, save
from equipment import atlas
from equipment.audit import load
from equipment.backend import geometry, reopen
from equipment.common import SUFFIXES
from equipment.texture import noise, smooth

# Steel, bright edge, blued iron, latten, wine felt, tanned leather, dark strapping, linen.
SWATCHES = [
    [
        (123, 143, 153, 0.40, 0.65),
        (218, 219, 206, 0.31, 0.76),
        (51, 62, 69, 0.45, 0.58),
        (197, 137, 63, 0.37, 0.69),
        (135, 33, 32, 0.78, 0.0),
        (108, 59, 38, 0.68, 0.0),
        (111, 57, 32, 0.53, 0.0),
        (220, 191, 138, 0.70, 0),
    ],
    [
        (56, 76, 89, 0.36, 0.72),
        (183, 204, 205, 0.27, 0.68),
        (44, 47, 51, 0.45, 0.49),
        (206, 152, 77, 0.36, 0.74),
        (106, 22, 32, 0.74, 0.0),
        (87, 50, 37, 0.58, 0.0),
        (77, 47, 32, 0.58, 0.0),
        (187, 156, 111, 0.68, 0),
    ],
]


def paint(field, recipe, low):
    p = recipe["profile"]
    L = p["length"]
    spec = recipe["design"]["armour"]
    rgb = np.ones((2, *field.shape[:2], 4), np.float32)
    rm = np.ones_like(rgb)
    h = np.zeros(field.shape[:2], np.float32)
    for k in range(len(SWATCHES[0])):
        mask = field[:, :, 3] == k
        if not mask.any():
            continue
        x, y, z, _, _axis, edge, bev, _, _ = field[mask].T
        cx, cy = [np.interp(z, p["stations"], q) for q in np.asarray(p["centers"]).T]
        a = np.arctan2(x - cx, -y + cy)
        r = np.hypot(x - cx, y - cy)
        u = a * r
        v = z
        trim = np.abs(np.rad2deg(a) / spec["arc"])
        large = noise(x * 0.032 + y * 0.027, z * 0.021 - y * 0.014)
        streak = noise(x * 0.59 + y * 0.45, z * 0.038 + x * 0.03)
        dust = noise(0.21 * u + 0.14 * z, 0.58 * z - 0.14 * u)
        micro = noise(1.37 * u - 0.29 * v, 0.71 * u + 1.53 * v)
        lit = np.maximum(edge, 0.0)
        dark = np.minimum(edge, 0.0)
        shade = large * 7 + dust * 6 + micro * 4 + lit * 38 + dark * 28 + bev * 19
        relief = 0.10 * edge + 0.04 * micro
        rough = 0.053 * micro - 0.12 * lit
        if k < 4:
            pits = smooth(-dust - 0.48 * micro, 0.81, 1.52) * smooth(-large, -0.4, 0.4)
            polish = noise(x * 0.94 + y * 0.62, v * 0.036 + x * 0.038)
            scratches = (
                1 - smooth(np.abs(noise(u * 0.19, v * 0.98 + u * 0.44)), 0.035, 0.13)
            ) * smooth(micro, 0.33, 0.72)
            shade += streak * 3 + polish * 4 + scratches * 22 - 28 * pits
            relief += polish * 0.042 - scratches * 0.16 - pits * 0.22
            rough += 0.16 * pits + 0.041 * streak
            if k == 0:
                hi = L * (
                    spec["front"][1]
                    + (spec["side"][1] - spec["front"][1])
                    * (0.36 * trim + 0.64 * np.maximum(0, trim - 0.66) / 0.34)
                )
                lo = L * (
                    spec["front"][0]
                    + (spec["side"][0] - spec["front"][0]) * np.minimum(1, trim / 0.72) ** 1.4
                )
                # The narrow line is an incised channel parallel to the raised rib.
                line = (
                    (1 - smooth(abs(trim - 0.198), 0.002, 0.015))
                    * smooth(v - lo, 21, 34)
                    * smooth(hi - v, 51, 60)
                )
                border = (
                    (1 - smooth(abs(trim - 0.762), 0.003, 0.018))
                    * smooth(v - lo, 8, 14)
                    * smooth(hi - v, 37, 44)
                )
                stamp = 0.0
                for corner in [0.0, 7.0]:
                    stamp += (
                        (1 - smooth(abs(hi - v - 72 + trim * 44 + corner), 0.3, 1.7))
                        * smooth(trim, 0.14, 0.21)
                        * (1 - smooth(trim, 0.55, 0.63))
                    )
                shade += (
                    29 * (1 - smooth(trim, 0.028, 0.112)) - 31 * line - 33 * border - 40 * stamp
                )
                shade -= (
                    19 * (1 - smooth(hi - v, 32, 55))
                    + 12 * smooth(trim, 0.65, 1.0)
                    + 10 * (1 - smooth(v - lo, 6, 36))
                )
                relief -= 0.34 * (line + border + stamp)
                # Light planes alongside the rib and a narrow, dark lower bevel.
                shade += 18 * (1 - smooth(trim, 0.06, 0.22)) - 12 * smooth(trim, 0.29, 0.70)
                rough += 0.06 * line
        else:
            grain = noise(0.9 * u, 0.48 * v + 0.21 * u)
            shade += grain * 10 + 5 * streak + dark * 8
            rough += 0.04 * grain
            relief += grain * 0.07
            if k == 4:
                hi = L * (
                    spec["front"][1]
                    + (spec["side"][1] - spec["front"][1])
                    * (0.36 * trim + 0.64 * np.maximum(0, trim - 0.66) / 0.34)
                )
                gap = hi - v
                seam = (1 - smooth(abs(gap - 23), 0.25, 1.7)) * smooth(
                    np.cos(u * 0.78), -0.7, -0.08
                )
                piping = 1 - smooth(abs(gap - 7), 0.35, 1.85)
                weave = np.sin(3 * u + v) * np.cos(2.4 * v - u)
                shade += weave * 6 - 18 * (1 - smooth(gap, 3, 10)) + seam * 52 + piping * 23
                relief += 0.068 * weave + 0.17 * seam + 0.22 * piping
            if k in (5, 6):
                d = np.minimum.reduce([abs(v - L * band) for band in spec["straps"]])
                stitch = (
                    (1 - smooth(abs(d - 6.1), 0.18, 1.1))
                    * smooth(np.cos(u * 0.86), -0.88, -0.36)
                    * smooth(trim, 0.75, 0.93)
                )
                shade += 36 * stitch + 17 * smooth(d, 7, 9) * (1 - smooth(d, 10, 14))
                relief += 0.22 * stitch
        h[mask] = relief
        for finish, palette in enumerate(SWATCHES):
            color = np.array(palette[k][:3])
            tint = np.array([1.0, 0.945, 0.84]) if k < 4 else np.array([1.0, 0.74, 0.56])
            rgb[finish, mask, :3] = np.clip((color + shade[:, None] * tint) / 255.0, 0.02, 0.985)
            rm[finish, mask, 1] = np.clip(palette[k][3] + rough, 0.24, 0.92)
            rm[finish, mask, 2] = palette[k][4]
    gy, gx = np.gradient(h)
    normal = np.ones_like(rgb[0])
    vec = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    normal[:, :, :3] = 0.5 + 0.5 * vec / np.linalg.norm(vec, axis=2, keepdims=True)
    return [(rgb[k], rm[k], normal.copy()) for k in range(2)]


def links(folder):
    results = {}
    for s in SUFFIXES:
        items = load(folder / ("raw" + s + ".glb"))
        pairs = [
            ("Steel_shield", "Hide_backing"),
            ("Edge_keel", "Steel_shield"),
            ("Cloth_cuff", "Steel_shield"),
            ("Iron_crest", "Cloth_cuff"),
            ("Edge_base", "Steel_shield"),
            ("Bronze_braid", "Cloth_cuff"),
        ]
        for i in ("0", "1"):
            pairs.extend(
                [
                    ("Wrap_strap" + i, "Steel_shield"),
                    ("Iron_axis" + i, "Bronze_ring" + i),
                    ("Iron_axis" + i, "Wrap_strap" + i),
                    ("Iron_bar" + i, "Bronze_ring" + i),
                    ("Hide_tail" + i, "Wrap_strap" + i),
                    ("Iron_loop" + i, "Hide_tail" + i),
                ]
            )
            for j in ("0", "1"):
                pairs.append(("Bronze_tab" + i + j, "Wrap_strap" + i))
        report = {}
        for a, b in pairs:
            t, v, _ = items[a]
            u, w, _ = items[b]
            dist = (
                0.0
                if t.overlap(u)
                else min(min(u.find_nearest(p)[3] for p in v), min(t.find_nearest(p)[3] for p in w))
                * 1000
            )
            report[a + "/" + b] = round(dist, 4)
        results[s or "detail"] = report
    save(folder / "links.json", results)
    bad = {s: {k: v for k, v in q.items() if v > 0.1} for s, q in results.items()}
    require(not any(bad.values()), "missing mounts " + str(bad))


if __name__ == "__main__":
    cmd, *paths = sys.argv[sys.argv.index("--") + 1 :]
    for folder in map(Path, paths):
        if cmd in ("audit", "all"):
            geometry(folder, "watch")
            links(folder)
        if cmd in ("coat", "all"):
            atlas.finish(
                folder,
                folder / "coat",
                atlas.Finish(tuple(RECIPE["material"]), paint, large=1024, small=512),
            )
            reopen(folder)
        print("EQ14_READY", folder.name, flush=True)
