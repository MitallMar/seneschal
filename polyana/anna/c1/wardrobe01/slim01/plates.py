"""Print comparable front widths and assemble the three plates from the original frames."""

import sys, zipfile, io
import numpy as np
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw

early, art, frames, out = map(Path, sys.argv[1:])


def font(size, bold=False):
    return ImageFont.truetype(
        "C:/Windows/Fonts/" + ("segoeuib" if bold else "segoeui") + ".ttf", size
    )


def spans(fg, y, h):
    row = fg[y]
    segments = np.where(np.diff(np.r_[False, row, False]))[0].reshape(-1, 2)
    return [(x, z) for x, z in segments if z - x > h * 0.025]


for view, title in [
    ("front", "Вид спереди"),
    ("left", "Профиль"),
    ("back", "Вид сзади"),
]:
    with zipfile.ZipFile(early) as z:
        a = Image.open(io.BytesIO(z.read("TRIPO_INPUT/" + view + ".png"))).convert(
            "RGB"
        )
    figures = [a, Image.open(art / (view + ".jpg")).convert("RGB")] + [
        Image.open(frames / (c + view + ".png")).convert("RGB") for c in "ES"
    ]
    width = 390 if view != "left" else 254
    board = Image.new("RGB", (4 * width, 822), "#141b22")
    d = ImageDraw.Draw(board)
    d.text((22, 13), "Анна     /     " + title, font=font(26, True), fill="white")
    d.text(
        (board.width - 20, 31),
        "Одинаковая высота фигур   ·   Положение рук различается",
        anchor="rm",
        font=font(17),
        fill="#bdcbd5",
    )
    for i, im in enumerate(figures):
        x = i * width + width // 2
        col = ["#cbd5dd", "#f5d399", "#dbe7ee", "#7cdec4"][i]
        d.text(
            (x, 78),
            ["Рисунок 4K", "Рисунок 8K", "E   ·   Было", "S   ·   Примерка"][i],
            anchor="mm",
            font=font(22, True),
            fill=col,
        )
        a = np.asarray(im)
        fg = (a[:, :, 2] < 135) if i < 2 else (a.max(2) > 20)
        ys = np.where(fg.any(1))[0]
        top = ys[0]
        h = ys[-1] - top + 1
        print(view, i, top, h)
        mid = im.width / 2
        half = (width - 4) * h / 1200
        assert half < mid and h >= 490
        crop = im.crop((round(mid - half), int(top), round(mid + half), int(top + h)))
        board.paste(
            crop.resize((width - 4, 600), Image.Resampling.LANCZOS),
            (i * width + 2, 112),
        )
        if view == "front":

            def measure(rel, single=True):
                values = []
                for y in range(
                    round(top + h * (rel - 0.004)), round(top + h * (rel + 0.004)) + 1
                ):
                    s = spans(fg, y, h)
                    if single:
                        vals = [z - x for x, z in s if x < mid < z]
                    else:
                        vals = [z - x for x, z in s if x > mid or z < mid]
                    values.extend(vals)
                return np.median(values) * 100 / h

            w = measure(0.357)
            print("waist, thigh, boot", w, measure(0.64, False), measure(0.82, False))
            d.text(
                (x, 747),
                f"{w:.1f} %".replace(".", ","),
                anchor="mm",
                font=font(24, True),
                fill=col,
            )
        else:
            d.text(
                (x, 747),
                ["4K", "8K", "E", "S"][i],
                anchor="mm",
                font=font(20, True),
                fill=col,
            )
    note = {
        "front": "Ширина куртки над поясом в процентах от видимого роста. Замер на уровне 35,7 % от верхней точки.",
        "left": "E и S сняты с одной камеры. Рост без обуви и волос в обоих вариантах 181,7 см.",
        "back": "В S изменены тело, рукава, посадка куртки и пояса. Сапоги и голова сохранены.",
    }
    d.text(
        (board.width // 2, 793), note[view], anchor="mm", font=font(18), fill="#cbd5dd"
    )
    dest = out / (view.capitalize() + ".png")
    assert not dest.exists()
    board.save(dest)
