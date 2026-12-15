from PIL import Image, ImageDraw, ImageFont
import sys

n, w = sys.argv[1:3]
w = int(w)
sheet = Image.new("RGB", (3 * w + 6, w + round(w * 0.123)), "#191a1c")
pen = ImageDraw.Draw(sheet)
font = ImageFont.truetype("seguisb.ttf", round(w * 0.05))
for j, a in enumerate((0, 40, 90)):
    x = j * (w + 3)
    im = Image.open(f"frames/{n}_{a}.png")
    sheet.paste(im.resize((w, w), Image.Resampling.LANCZOS), (x, round(w * 0.123)))
    pen.text(
        (x + w / 2, round(w * 0.056)),
        ["M05   /   Анфас", "Три четверти", "Профиль"][j],
        anchor="mm",
        font=font,
        fill="#efddb7",
    )
sheet.save(n + ".jpg", quality=95, subsampling=0)

if n == "M05_clay":
    w = int(sys.argv[2])
    board = Image.new("RGB", (3 * w + 6, 2 * w + round(w * 0.29)), "#191a1c")
    pen = ImageDraw.Draw(board)
    for i, (tag, label) in enumerate(
        [("plain", "Сечения и локальные формы"), ("M05_clay", "Те же формы с поправкой по точкам")]
    ):
        y = i * (w + round(w * 0.145))
        pen.text((w * 1.5, y + round(w * 0.069)), label, anchor="mm", font=font, fill="#efddb7")
        for j, a in enumerate((0, 40, 90)):
            im = Image.open(f"frames/{tag}_{a}.png")
            board.paste(
                im.resize((w, w), Image.Resampling.LANCZOS), (j * (w + 3), y + round(w * 0.145))
            )
    board.save("M05_points.jpg", quality=95, subsampling=0)
