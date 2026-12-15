"""Plot measured rays, smoothed confidence and actual radial shifts as vertex samples."""

from PIL import Image, ImageDraw, ImageFont
import numpy as np


def frame(name):
    return np.array(Image.open("../frames/" + name + "_0.png").convert("RGB"), int)


for a, b in [("S", "repeat_S"), ("S", "R"), ("L", "G")]:
    e = abs(frame(a) - frame(b))
    print(a, b, "max", e.max(), "mean", e.mean())
w = 465
out = Image.new("RGB", (3 * w, 2 * w + 130), "#171c22")
d = ImageDraw.Draw(out)
font = ImageFont.truetype("seguisb.ttf", 21)


def label(x, y, msg):
    d.text((x, y), msg, font=font, anchor="mm", fill="#f3ede0")


for j, t in enumerate(["Измеренная разность", "Вес переноса", "Смещение сетки"]):
    label((j + 0.5) * w, 25, t)
for i, (name, tag, limit) in enumerate([("S", "S → R", 20), ("L", "L → G", 6)]):
    A = np.load(name + "_rays.npz")
    F = np.load(name + "_field.npz")
    Y = np.load(name + ".npy")
    top = 52 + i * (w + 8)
    label(57, top + 16, tag)
    for j, key in enumerate(["raw", "mask", "dr"]):
        ids = np.where(A["confidence"] > 0 if j == 0 else A["eligible"])[0]
        vals = (A if j == 0 else F)[key]
        for k in ids[np.argsort(Y[ids, 1])]:
            px, _, pz = Y[k]
            x = (j + 0.5) * w + px * 2.24
            y = top + 256 - (pz - 132) * 2.12
            if j == 1:
                c = np.array([35, 46, 57]) + vals[k] * np.array([217, 193, 148])
            else:
                col = np.array([253, 145, 67] if vals[k] > 0 else [85, 182, 251])
                c = 81 + (col - 81) * min(1, abs(vals[k]) / limit)
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=tuple(c.astype(int)))
    label(w * 2.85, top + 16, "± " + str(limit) + " мм")
label(
    w * 1.5,
    2 * w + 105,
    "Синий — внутрь     •     Оранжевый — наружу     •     Светлый вес — сильнее     •     Пусто — нет данных",
)
out.save("../M04_fields.png")
