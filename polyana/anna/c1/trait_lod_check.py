"""Check PIE colour, distance, rendered face LOD and negative controls."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

p = Path(sys.argv[1])
dest = Path(sys.argv[2])
dest.mkdir()
rows = json.loads((p / "lod.json").read_text())
assert len(rows) == len({r["name"] for r in rows}) == 50
native = rows[0]["render"] is not None
references = np.array(
    [
        [1, 1, 1],
        [1, 0, 0],
        [0, 1, 0],
        [0, 0, 1],
        [1, 1, 0],
        [1, 0, 1],
        [0, 1, 1],
        [1, 0, 1],
    ]
)
auto = {}
edges = {}
stats = {}
for r in rows:
    name = r["name"]
    pic = cv.imread(str(p / (name + ".png")))
    assert pic is not None
    h, w = pic.shape[:2]
    assert (w, h) in ((1185, 484), (1014, 512)), "Relocalize face ROI for new viewport"
    f6_view = (w, h) == (1014, 512)
    lod = r["predict"]
    assert r["after"] == lod and r["fov"] == 22
    active = not name.startswith("base")
    assert r["curve"] == float(active)
    if native:
        assert r["render"] == r["render_after"]
        actual, pred, tris, verts, weight, exists = r["render"]
        assert actual == pred == lod and weight == 10000 * active and exists
        assert stats.setdefault(lod, [tris, verts]) == [tris, verts]
    if name.startswith("lit"):
        continue
    rgb = np.median(
        pic[h // 2 - 3 : h // 2 + 3, w // 2 - 3 : w // 2 + 3, ::-1], axis=(0, 1)
    )
    assert rgb.max() > 70 and np.array_equal(rgb > rgb.max() * 0.65, references[lod]), (
        name,
        rgb,
    )
    if lod in (5, 7):
        assert (rgb.max() > 150) == (lod == 5), (name, rgb)
    r["median_rgb"] = rgb.tolist()
    if name.startswith("auto"):
        assert r["forced"] == -1
        auto.setdefault(lod, []).append(r["cm"][1])
    else:
        assert int(name[-1]) == r["forced"] == lod and r["cm"][1] == 106
        # Ear strip in the calibrated frontal close-up, excluding the legend.
        strip = pic[129:357] if f6_view else pic[180:300]
        cols = np.where((strip.max(2) > 30).sum(0) > 1)[0]
        edges[name] = [int(cols[0]), int(cols[-1])]
assert list(auto) == list(range(8)) and auto[0][-1] == 106
sizes = []
for i in range(8):
    left, right = edges["index" + str(i)]
    bl, br = edges["base" + str(i)]
    assert bl - left > 20 and right - br > 20
    sizes.append(
        {
            "lod": i,
            "span_px": right - left + 1,
            "base_px": br - bl + 1,
            "gains_px": [bl - left, right - br],
            "render_tri_verts": stats.get(i),
        }
    )
report = {
    "viewport": [w, h],
    "sampled_cm": auto,
    "edges": edges,
    "sizes": sizes,
    "samples": rows,
}
print(auto, sizes)
(dest / "lod_check.json").write_text(json.dumps(report, indent=2))
sheet = Image.new("RGB", (1620, 1324), "#101317")
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 21)
bold = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 26)
draw.text(
    (26, 10),
    "Анна C1    /    Поведение ушей на восьми уровнях детализации",
    font=bold,
    fill="#f3c677",
)
draw.text(
    (26, 53),
    "Игровое окно    ·    одинаковая камера    ·    без формы  /  с формой  /  при освещении",
    font=font,
    fill="#c9d1db",
)
for i in range(8):
    y = 98 + 152 * i
    draw.text((24, y + 34), f"LOD {i}", font=bold, fill="#f3c677")
    draw.text((24, y + 75), str(sizes[i]["span_px"]) + " px", font=font, fill="#e1e6ea")
    for j, key in enumerate(("base", "index", "lit")):
        pic = Image.open(p / (key + str(i) + ".png")).convert("RGB")
        crop = pic.crop(
            (53, 105, 961, 370) if f6_view else (264, 130, 920, 322)
        ).resize((490, 143), Image.Resampling.LANCZOS)
        sheet.paste(crop, (120 + 498 * j, y))
sheet.save(dest / "levels.png")
