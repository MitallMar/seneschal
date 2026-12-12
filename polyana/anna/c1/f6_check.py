"""Check F6 in Unreal against Blender, the Nose control, and the 360-frame Honey motion."""

import hashlib
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

a = Path(sys.argv[1])
p = a / "cache/f6"
out = a / "results"


def read(path):
    return json.loads(path.read_text())


def image(path):
    v = cv.imread(str(path))
    assert v is not None
    return v


def rows(folder):
    samples = read(p / folder / "shots.json")
    assert all(
        r["curve"] == r["post_curve"] == 1
        and r["override"] == 0
        and r["predicted"] == 0
        and r["post"].endswith("ABP_Anna_Trait_C")
        for r in samples
    )
    return {f"{r['tag']}_{r['angle']}_{r['frame']}": r for r in samples}


def edges(pic):
    cols = np.where((pic.max(2) > 30).sum(0) > 5)[0]
    return int(cols[0]), int(cols[-1])


report = {}
before, after, wide = map(rows, ("before", "final", "wide"))
assert len(before) == 52 and len(after) == len(wide) == 54
for k in ["eye", "lip", "smile", "blink"]:
    assert all(before[n][k] == after[n][k] == wide[n][k] for n in before)
spans = [
    edges(image(p / "wide" / (n + ".png")))
    for n, r in wide.items()
    if not r["angle"]
    and r["tag"] not in ("empty", "matte", "repeat", "close", "Reference")
]
assert max(np.ptp(spans, axis=0)) <= 2
report["wide_span"] = np.array(spans).tolist()
diff = cv.absdiff(image(p / "T_F6.png"), image(p.parent / "nose/T_Ala_88.png")).max(2)
assert not diff[:, 591:1450].any()
report["ear_texels"] = int((diff > 0).sum())
for frame in (0, 52, 180, 291):
    mats = [image(p / q / f"matte_0_{frame}.png") for q in ("form", "final")]
    assert np.array_equal(mats[0][:, 400:1400], mats[1][:, 400:1400])
# In the matching orthographic camera compare the projected skin triangles with lit ear silhouettes.
key = np.load(p / "key.npz")
pic = image(p / "wide/Reference_0_0.png")
uv = (key["F"][:, [0, 2]] - [3, 254]) * [1800 / 412, -1800 / 412] + [900, 625]
mask = np.zeros(pic.shape[:2], np.uint8)
for tri in (uv[key["tri"]] * 16).round().astype("i"):
    cv.fillConvexPoly(mask, tri, 1, shift=4)
report["ear_iou"] = []
for roi in [np.s_[380:800, 20:450], np.s_[380:800, 1350:1780]]:
    b = mask[roi] > 0
    u = pic[roi].max(2) > 30
    value = float((b & u).sum() / (b | u).sum())
    assert value > 0.965
    report["ear_iou"].append(value)
lod = read(p / "check2/lod_check.json")
assert all(r["render"] for r in lod["samples"])
report["lod_span"] = [r["span_px"] for r in lod["sizes"]]
assert np.ptp(report["lod_span"]) < 10
sheet = Image.new("RGB", (1512, 1080), "#121416")
font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 26)
draw = ImageDraw.Draw(sheet)
for i, (angle, title) in enumerate(
    [
        (-38, "Слева на экране"),
        (38, "Справа на экране"),
        (-137, "Сзади  ·  слева"),
        (137, "Сзади  ·  справа"),
    ]
):
    x, y = 756 * (i % 2), 540 * (i // 2)
    draw.text((x + 15, y + 7), title, font=font, fill="#f3c677")
    view = Image.open(p / f"wide/Ear_{angle}_0.png")
    sheet.paste(
        view.crop((0, 35, 1800, 1211)).resize((750, 490), Image.Resampling.LANCZOS),
        (x, y + 46),
    )
sheet.save(out / "Anna_C1_F6_views.png")
print(report)
if "--movie" in sys.argv:
    seq = read(p / "movie/shots.json")
    orig = np.array(read(p.parent / "honey/portrait/drivers.json"))
    motion = np.array(
        [[r["frame"], r["smile"], r["blink"], *r["lip"], *r["eye"]] for r in seq]
    )
    assert len(seq) == 360 and np.array_equal(orig[:, :9], motion)
    assert all(
        r["curve"] == r["post_curve"] == 1 and not r["override"] and not r["predicted"]
        for r in seq
    )
    hashes = set()
    bounds = []
    for i in range(360):
        path = p / f"movie/{i:03}.png"
        hashes.add(hashlib.sha256(path.read_bytes()).digest())
        frame = image(path)
        assert frame.shape == (1800, 1800, 3)
        bounds.append(edges(frame[580:1090]))
    assert len(hashes) == 360 and max(np.ptp(bounds, axis=0)) <= 2
    report["movie"] = {
        "distinct": len(hashes),
        "motion_max_delta": 0,
        "edge_range": np.ptp(bounds, axis=0).tolist(),
    }
    print(report["movie"])
    (out / "Anna_C1_F6.json").write_text(json.dumps(report, indent=2))
