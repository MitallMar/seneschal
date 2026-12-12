"""Check ears, eyes and the crossfade in UE59_Trait against its unedited control."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(sys.argv[1])
p = root / "cache/trait"
control, conflict, final = [p / n for n in sys.argv[2:5]]
dest = p / sys.argv[5]
dest.mkdir()


def im(folder, name):
    a = cv.imread(str(folder / (name + ".png")))
    assert a is not None and a.shape == (680, 1800, 3)
    return a


def bounds(a, threshold=30):
    cols = np.where((a.max(axis=2) > threshold).sum(0) > 5)[0]
    assert len(cols) > 500
    return [int(cols[0]), int(cols[-1])]


def rows(folder):
    data = json.loads((folder / "shots.json").read_text())
    indexed = {f"{r['tag']}_{r['angle']}_{r['frame']}": r for r in data}
    assert len(data) == len(indexed)
    return indexed


a, b, c = map(rows, (control, conflict, final))
assert a.keys() == b.keys() and set(c) - set(a) == {"close_0_0"}
assert len(a) == 45 and len(c) == 46
assert all(
    r["post_curve"] == r["curve"] == 1
    and r["override"] == 0
    and r["post"].endswith("ABP_Anna_Trait_C")
    for r in [*b.values(), *c.values()]
)
mix = [f"Blend_0_{n}" for n in range(21, 40)]
assert np.allclose(
    [a[n]["curve"] for n in mix], np.clip((38 - np.arange(21, 40)) / 16, 0, 1)
)
assert np.ptp([c[n]["eye"][2] for n in mix]) > 18

report = {}
for key in ("smile", "blink", "eye", "lip"):
    delta = np.array([a[n][key] for n in a]) - np.array([c[n][key] for n in a])
    if key == "lip":
        delta = np.linalg.norm(delta, axis=1) * 10
    report["max_" + key + ("_mm" if key == "lip" else "_delta")] = float(
        abs(delta).max()
    )
    assert abs(delta).max() < (0.001 if key == "lip" else 0.0001)
report["max_rgb_amber"] = {}
report["front_edges"] = {}
ref = im(control, "Amber_0_0")
for n in a:
    orig, test, after = [im(folder, n) for folder in (control, conflict, final)]
    if a[n]["tag"] in ("Amber", "Return"):
        report["max_rgb_amber"][n] = int(cv.absdiff(orig, after).max())
    if a[n]["angle"] == 0 and a[n]["tag"] not in ("empty", "matte", "repeat"):
        report["front_edges"][n] = [bounds(v) for v in (orig, test, after)]
        for t in (20, 30, 40):
            for v in (test, after):
                assert max(abs(np.subtract(bounds(v, t), bounds(ref, t)))) <= 2
assert max(report["max_rgb_amber"].values()) <= 3
assert bounds(im(control, "Neutral_0_0"))[0] - bounds(ref)[0] > 170
assert bounds(im(control, "Gaze_0_30"))[0] - bounds(ref)[0] > 170
report["mask_repeat_max"] = int(
    cv.absdiff(im(final, "matte_0_0"), im(final, "repeat_0_0")).max()
)
assert report["mask_repeat_max"] <= 10
report["outside_eyes_gt10"] = []
for f in (0, 52, 180, 291):
    diff = cv.absdiff(
        im(final, "matte_0_" + str(f)), im(final, "empty_0_" + str(f))
    ).max(2)
    diff[135:540, 80:750] = 0
    diff[135:540, 1040:1710] = 0
    report["outside_eyes_gt10"].append(int((diff > 10).sum()))
assert not any(report["outside_eyes_gt10"])


def eyes(pic):
    gray = cv.cvtColor(pic, cv.COLOR_BGR2GRAY)
    values = []
    for x, y in [(390, 331), (1403, 340)]:
        area = gray[y - 64 : y - 14, x - 98 : x + 6]
        _, _, st, xy = cv.connectedComponentsWithStats(
            (cv.GaussianBlur(area, (5, 5), 1) > 160).astype("uint8")
        )
        glint = xy[1 + st[1:, 4].argmax()]
        region = gray[y - 27 : y + 28, x - 60 : x + 60]
        _, labels, st, _ = cv.connectedComponentsWithStats(
            (cv.GaussianBlur(region, (5, 5), 1) < 24).astype("uint8")
        )
        k = labels[27, 60]
        assert k > 0
        values.append([*glint, *st[k, 2:4]])
    return np.array(values)


baseline = eyes(im(root / "cache/honey/final", "front_0_0"))
current = eyes(im(final, "close_0_0"))
report["pupil_wh_px"] = current[:, 2:].tolist()
report["glint_delta_px"] = np.linalg.norm((current - baseline)[:, :2], axis=1).tolist()
assert (
    max(report["glint_delta_px"]) < 2
    and np.max(abs(current[:, 2:] - baseline[:, 2:])) < 4
)
(dest / "measure.json").write_text(json.dumps(report, indent=2))
print({k: v for k, v in report.items() if k != "front_edges"})

font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 22)
bold = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 26)
sheet = Image.new("RGB", (1620, 1170), "#101317")
draw = ImageDraw.Draw(sheet)
for col, title in enumerate(
    ["Honey  /  форма в клипе", "Trait  /  форма на персонаже"]
):
    draw.text((24 + col * 810, 16), title, font=bold, fill=("#d7dee5", "#f3c677")[col])
for i, (n, title) in enumerate(
    [
        ("Neutral_0_0", "Без клипа"),
        ("Blend_0_30", "Переход Amber → Gaze   ·   50 %"),
        ("Gaze_0_30", "Gaze   ·   кадр 30"),
        ("Amber_0_180", "Amber   ·   кадр 180"),
    ]
):
    y = 65 + i * 275
    draw.text((24, y), title, font=font, fill="#c9d1db")
    for j, d in enumerate((control, final)):
        view = Image.fromarray(im(d, n)[75:600, :, ::-1]).resize(
            (790, 230), Image.Resampling.LANCZOS
        )
        sheet.paste(view, (10 + j * 810, y + 36))
sheet.save(dest / "comparison.png")
