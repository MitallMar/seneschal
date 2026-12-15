"""Contact prints of unretouched Cycles frames, fixed scale within each series."""

import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

output, size, *tags = sys.argv[1:]
w = int(size)
angles = [0] if tags[0].startswith("size_") else [0, 40, 90]
titles = {
    "size_Basis": "Smart 1",
    "size_S": "S · Масштаб",
    "S": "S · Масштаб",
    "R": "R · Радиусы",
    "M03": "M03 · Отклонена",
    "L": "L · Ориентиры",
    "G": "G · Ориентиры + глубина",
}
h = round(w * 0.123)
color = tags == ["color_G"]
if color:
    tags = tags * 3
out = Image.new(
    "RGB", (len(tags) * (w + 3) - 3, h + (w + 3) * (1 if color else len(angles)) - 3), "#161a1e"
)
draw = ImageDraw.Draw(out)
font = ImageFont.truetype("seguisb.ttf", round(w * 0.052))
for j, t in enumerate(tags):
    x = j * (w + 3)
    title = ["G   /   Анфас", "G   /   Три четверти", "G   /   Профиль"][j] if color else titles[t]
    draw.text(
        (x + w / 2, h * 0.46),
        title,
        anchor="mm",
        font=font,
        fill="#edc995" if t in ["G", "R"] else "#e3e7ed",
    )
    for i, ang in enumerate([angles[j]] if color else angles):
        im = Image.open(Path("../frames") / f"{t}_{ang}.png")
        out.paste(im.resize((w, w), Image.Resampling.LANCZOS), (x, h + i * (w + 3)))
out.save("../" + output + ".jpg", quality=95, subsampling=0)
