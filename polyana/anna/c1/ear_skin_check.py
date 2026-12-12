"""Check the material isolation and the directionality of fine albedo detail in F6Skin."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

a = Path(sys.argv[1])
p = a / "cache/f6skin"
q = p / "study3"
out = a / "results"


def read(path):
    return json.loads(path.read_text())


def im(path):
    x = cv.imread(str(path))
    assert x is not None and x.shape == (1250, 1800, 3)
    return x


def sample(mode, angle, label):
    return im(q / f"Study{label}{mode}_{angle}_0.png")


before = read(p / "base.json")["sha256"]
after = read(p / "working.json")["sha256"]
changed = [k for k, v in after.items() if before.get(k) != v]
assert not (set(before) - set(after) - {"AnnaC1.uproject"})
assert len(changed) == 4 and all(
    k.startswith("Content/Anna/EarSkin/")
    or k.endswith("/MI_Face_Skin_Baked_LOD0.uasset")
    for k in changed
)
report = {"changed": changed, "gradient_ratio": {}}


def measure(pic, centers):
    grey = cv.cvtColor(pic, cv.COLOR_BGR2GRAY).astype("f")
    band = cv.GaussianBlur(grey, (0, 0), 0.9) - cv.GaussianBlur(grey, (0, 0), 4)
    result = []
    for x, y in centers:
        box = np.s_[y - 45 : y + 45, x - 54 : x + 54]
        assert grey[box].min() > 50
        dx = cv.Sobel(band[box], -1, 1, 0)
        dy = cv.Sobel(band[box], -1, 0, 1)
        low, high = np.linalg.eigvalsh(np.cov([dx.ravel(), dy.ravel()]))
        assert low > 0
        result.append(float(np.sqrt(high / low)))
    return result


for ang, points in [
    (-30, [(835, 488), (1115, 551), (1225, 695)]),
    (30, [(965, 526), (760, 609), (600, 725)]),
]:
    for layer in ("off", "saved"):
        photo = sample("base", ang, layer)
        if layer == "saved":
            assert np.array_equal(photo, sample("base", ang, "on"))
        report["gradient_ratio"].setdefault(layer, []).extend(measure(photo, points))
for label, values in report["gradient_ratio"].items():
    print(label, np.round(values, 2), np.median(values))
assert max(report["gradient_ratio"]["saved"]) < 1.5
ref = p.parent / "f6/wide"
new = p / "motion"
control = read(ref / "shots.json")
current = read(new / "shots.json")
assert len(current) == len(control) == 54
for r, v in zip(control, current, strict=True):
    assert all(
        r[k] == v[k]
        for k in (
            "tag",
            "frame",
            "angle",
            "eye",
            "lip",
            "smile",
            "blink",
            "curve",
            "post_curve",
            "predicted",
        )
    )
    assert v["post_curve"] == 1 and v["predicted"] == 0
    if r["tag"] in ("close", "matte", "empty", "repeat"):
        name = f"{r['tag']}_{r['angle']}_{r['frame']}.png"
        assert np.array_equal(im(ref / name), im(new / name))
report["motion_samples"] = len(current)
report["lod_span"] = [r["span_px"] for r in read(p / "check/lod_check.json")["sizes"]]
print("PIE", report["lod_span"])
sheet = Image.new("RGB", (1620, 1016), "#13161a")
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 26)
for col, (label, title) in enumerate(
    [("off", "F6   /   исходная кожа"), ("saved", "F6   /   новая фактура")]
):
    draw.text((20 + col * 810, 10), title, font=font, fill="#f3c677")
    for row, (angle, box) in enumerate(
        [(-30, (134, 96, 1734, 1046)), (30, (30, 126, 1630, 1076))]
    ):
        view = Image.fromarray(sample("lit", angle, label)[:, :, ::-1])
        sheet.paste(
            view.crop(box).resize((806, 478), Image.Resampling.LANCZOS),
            (col * 810, 56 + row * 481),
        )
sheet.save(out / "Anna_C1_F6Skin_AB.png")
(out / "Anna_C1_F6Skin.json").write_text(json.dumps(report, indent=2))
