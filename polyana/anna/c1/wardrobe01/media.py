from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
import json, subprocess

w = Path(__file__).parent
ink = "#17232f"
light = "#e7e8e4"
muted = "#a3b2be"
warm = "#ffc48c"
aqua = "#7ed6d2"


def text(a, x, y, t, n=24, c=light, b=False, anchor="lm"):
    f = ImageFont.truetype(
        "C:/Windows/Fonts/" + ("segoeuib" if b else "segoeui") + ".ttf", n
    )
    ImageDraw.Draw(a).text((x, y), t, c, font=f, anchor=anchor)


def new(size):
    return Image.new("RGB", size, ink)


def get(n):
    return Image.open(w / (n + ".png")).convert("RGBA")


def paste(a, o, x, y, k):
    o = o.resize((round(o.width * k), round(o.height * k)), Image.Resampling.LANCZOS)
    a.paste(o, (x - o.width // 2, y), o)


def save(a, tag):
    a.save(w / (tag + ".png"))


views = ["front", "side", "back", "three"]
labels = ["Спереди", "Профиль", "Сзади", "Три четверти"]
a = new((3770, 1120))
text(
    a,
    44,
    55,
    "АННА     /     01     •     Сравнение в нейтральной позе",
    38,
    light,
    True,
)
text(
    a,
    44,
    112,
    "В каждой паре слева Tripo в походном костюме, справа MetaHuman 01Б без причёски. Единая шкала в сантиметрах.",
    27,
    muted,
)
for i, n in enumerate(views):
    cx = 522 + i * 918
    text(a, cx, 185, labels[i], 29, light, True, "mm")
    for tag, dx in [("T", -223), ("M", 223)]:
        paste(a, get(tag + n), cx + dx, 230 - (1 if tag == "M" else 0), 0.55)
        text(
            a,
            cx + dx,
            1045,
            "Tripo" if tag == "T" else "01Б",
            25,
            warm if tag == "T" else aqua,
            True,
            "mm",
        )
for z in [0, 50, 100, 150, 175]:
    y = round(230 + (1372.5 - z * 7.5) * 0.55)
    text(a, 9, y, str(z), 19, muted)
    for x in range(50, 3740, 17):
        ImageDraw.Draw(a).line((x, y, x + 4, y), fill="#667481", width=1)
save(a, "Views")
a = new((1930, 1280))
text(a, 53, 60, "Анна     /     Посадка костюма", 42, light, True)
text(a, 53, 126, "Tripo", 28, warm, True)
text(a, 158, 126, "и", 24)
text(a, 192, 126, "MetaHuman 01Б", 28, aqua, True)
text(a, 53, 177, "По оси симметрии и опоре  •  без подгонки роста", 23, muted)
for i, n in enumerate(["front", "side"]):
    l = get("T" + n).getchannel("A")
    r = get("M" + n).getchannel("A")
    rr = Image.new("L", r.size)
    rr.paste(r, (0, -1))
    r = rr
    for ch, col in [
        (l, "#a5714d"),
        (r, "#32797e"),
        (ImageChops.darker(l, r), "#b2b8b2"),
        (l, warm),
        (r, aqua),
    ]:
        mask = (
            ImageChops.subtract(
                ch.filter(ImageFilter.MaxFilter(5)), ch.filter(ImageFilter.MinFilter(5))
            )
            if col in [warm, aqua]
            else ch
        )
        o = Image.new("RGBA", ch.size, col)
        o.putalpha(mask)
        paste(a, o, [351, 837][i], 216, 0.68)
text(a, 54, 1218, "Серым показано совпадение проекций.", 23, muted)
rows = json.loads((w / "table.json").read_text(encoding="utf8"))
for i, row in enumerate([["Ориентир", "Tripo", "01Б", "Δ см", "Δ %"]] + rows):
    y = 110 + 48 * i
    if i % 2 == 0:
        ImageDraw.Draw(a).rectangle((1060, y - 23, 1895, y + 24), fill="#213241")
    for j, value in enumerate(row):
        label = (
            value
            if j == 0 or i == 0
            else (
                f"{value:.2f}"
                if j < 3
                else f"{value:+.2f}"
                if j == 3
                else f"{value:+.1f}"
            ).replace(".", ",")
        )
        text(
            a,
            [1074, 1503, 1627, 1760, 1877][j],
            y,
            label,
            23,
            [light, warm, aqua, light, light][j],
            i == 0,
            "lm" if j == 0 else "rm",
        )
for i, line in enumerate(
    [
        "¹ От подошвы Tripo и от стопы 01Б. Рост Tripo босиком неизвестен.",
        "² У Tripo измерена одежда без навесных деталей, у 01Б — тело.",
        "Разница рассчитана относительно Tripo. Длины конечностей по ригу.",
    ]
):
    text(a, 1074, 1104 + 43 * i, line, 22, muted)
save(a, "Measures")
a = new((1850, 1210))
text(a, 42, 55, "Анна     /     Девять частей одного костюма", 36, light, True)
text(
    a,
    42,
    111,
    "Исходная UV-развёртка  •  17 255 вершин  •  детали показаны в разном масштабе",
    25,
    muted,
)
paste(a, get("separate"), 374, 164, 0.70)
for i, t in enumerate(
    [
        "Куртка",
        "Брюки",
        "Левый сапог",
        "Правый сапог",
        "Книга",
        "Пояс и флаконы",
        "Подсумки",
        "Очки",
        "Застёжки",
    ]
):
    x = 891 + i % 3 * 367
    y = 155 + i // 3 * 344
    paste(a, get("part" + str(i)), x, y, 0.54)
    text(a, x, y + 308, t, 25, warm, True, "mm")
save(a, "Parts")
a = Image.new("RGB", (1490, 659), "black")
for i, (t, n) in enumerate(
    [
        ("В покое", "front"),
        ("Три четверти", "three"),
        ("На шаге", "walk014"),
        ("Сзади", "rear007"),
    ]
):
    a.paste(get("result/" + n).crop((324, 0, 696, 550)), (i * 372, 56))
    text(a, i * 372 + 186, 615, t, 23, light, True, "mm")
text(
    a,
    24,
    31,
    "АННА    /    UE 5.9     •     01Б + костюм C     •     Маска под одеждой включена",
    25,
    warm,
    True,
)
save(a, "Anna")
a = new((1460, 1190))
text(a, 30, 44, "Проверка видимости тела в UE 5.9", 36, light, True)
for j, t in enumerate(
    ["Контроль без маски", "Под одеждой скрыто", "Итог с материалом"]
):
    text(a, 430 + j * 404, 111, t, 25, [warm, aqua, light][j], True, "mm")
for i, (n, desc, box) in enumerate(
    [
        ("rear007", "Шаг  /  07", (455, 90, 655, 247)),
        ("elbow022", "Бег  /  22", (530, 188, 730, 345)),
        ("elbow050", "Бег  /  50", (406, 393, 606, 550)),
    ]
):
    y = 150 + i * 336
    text(a, 28, y + 150, desc, 25, light, True)
    for j, path in enumerate(["green", "cutgreen", "result"]):
        paste(a, get(path + "/" + n).crop(box), 430 + j * 404, y, 1.97)
save(a, "Check")
if "sheets" in __import__("sys").argv:
    raise SystemExit
cmd = [
    "ffmpeg",
    "-loglevel",
    "error",
    "-y",
    "-f",
    "rawvideo",
    "-pix_fmt",
    "rgb24",
    "-s",
    "1296x650",
    "-r",
    "30",
    "-i",
    "-",
    "-c:v",
    "libx264",
    "-preset",
    "fast",
    "-crf",
    "15",
    "-pix_fmt",
    "yuv420p",
    "-movflags",
    "+faststart",
    str(w / "Anna.mp4"),
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for mode, count in enumerate([60, 135, 106]):
    for i in range(count):
        a = Image.new("RGB", (1296, 650), "black")
        if mode < 2:
            ns = (
                ["front", "three", "back"]
                if not mode
                else [f"walk{i % 45:03}", f"rear{i % 45:03}"]
            )
            for j, n in enumerate(ns):
                o = get("result/" + n)
                x = 1296 // len(ns)
                a.paste(o.crop((507 - x // 2, 0, 507 + x // 2, 550)), (x * j, 63))
        else:
            a.paste(get("result/elbow%03d" % (i % 53)), (141, 65))
        text(a, 42, 40, "АННА     /     Костюм C", 26, warm, True)
        text(
            a,
            1250,
            40,
            ["Покой", "Шаг   •   2 ракурса", "Бег   •   плечи и локти"][mode],
            26,
            light,
            True,
            "rm",
        )
        text(
            a,
            42,
            622,
            "UE 5.9     /     MetaHuman 01Б     /     Маска под одеждой включена",
            19,
            muted,
        )
        proc.stdin.write(a.tobytes())
proc.stdin.close()
assert not proc.wait()
