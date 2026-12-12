"""Check the two marks in the calibrated frontal Base Color pass and all paired poses."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(sys.argv[1])
p = root / "cache/nose"
trial, final = [p / n for n in sys.argv[2:4]]
report = {}
src = cv.imread(str(root / "cache/lids/T_Lids_1.png"))
edit = cv.imread(str(p / "T_Ala_88.png"))
diff = cv.absdiff(src, edit).max(2)
report["changed_texels"] = int((diff > 0).sum())
diff[1001:1030, 896:926] = 0
diff[1018:1039, 1137:1153] = 0
assert not diff.any()
for folder, n in [(trial, 64), (final, 14)]:
    rows = json.loads((folder / "shots.json").read_text())
    assert len(rows) == len(list(folder.glob("*.png"))) == n and all(
        r[2] == 0 for r in rows
    )


def im(label, f=0, angle=0, mode="BASE_COLOR"):
    pic = cv.imread(
        str(
            (final if label == "saved" else trial)
            / f"{label}_{f}_{angle}_SCS_{mode}.png"
        )
    )
    assert pic.shape == (600, 1200, 3)
    return pic


def delta(label, f, x, y, k):
    pic = cv.cvtColor(im(label, f), cv.COLOR_BGR2GRAY)

    def mean(i):
        return pic[y - 5 : y + 6, i - 4 : i + 5].mean()

    return round(float((mean(x - k) + mean(x + k)) / 2 - mean(x)), 2)


for f, probes in [
    (0, [(191, 351, 26), (992, 409, 18)]),
    (180, [(159, 268, 22), (1045, 312, 17)]),
]:
    report[str(f)] = {
        n: [delta(n, f, *v) for v in probes]
        for n in ("before", "65", "88", "100", "repeat", "saved")
    }
    assert max(map(abs, report[str(f)]["saved"])) < 4
    assert np.array_equal(im("before", f, 0, "NORMAL"), im("saved", f, 0, "NORMAL"))
    for a in (0, -35, 35):
        assert np.array_equal(im("before", f, a), im("repeat", f, a))
        assert np.array_equal(im("88", f, a), im("saved", f, a))
    assert np.array_equal(im("before", f)[:, 300:900], im("saved", f)[:, 300:900])
print(report)
out = root / "results"
(out / "Anna_C1_Nose.json").write_text(json.dumps(report, indent=2))
sheet = Image.new("RGB", (1440, 1064), "#101317")
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 26)
for j, (name, caption) in enumerate([("before", "До"), ("saved", "После")]):
    draw.text((20 + 720 * j, 10), caption, font=font, fill="#f3c677")
    for i, (f, angle, mode) in enumerate(
        [
            (0, 0, "FINAL_COLOR_LDR"),
            (0, 0, "BASE_COLOR"),
            (180, 0, "FINAL_COLOR_LDR"),
            (0, -35, "FINAL_COLOR_LDR"),
        ]
    ):
        y = 110 if f else 158
        v = im(name, f, angle, mode)[y : y + 372, 60:1140, ::-1]
        sheet.paste(
            Image.fromarray(v).resize((717, 247), Image.Resampling.LANCZOS),
            (720 * j, 56 + 252 * i),
        )
sheet.save(out / "Anna_C1_Nose_AB.png")
