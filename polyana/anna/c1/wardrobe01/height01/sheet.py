from pathlib import Path
import json
from PIL import Image, ImageFont, ImageDraw

w = Path(__file__).parent
rows = json.loads((w / "stats.json").read_text())
ink = "#14202b"
fg = "#edf1f0"
gold = "#ffc794"
sea = "#81ded4"
muted = "#a3b8c2"


def new(width, height):
    return Image.new("RGB", (width, height), ink)


def text(a, x, y, t, n=24, c=fg, b=False, anchor="mm"):
    font = ImageFont.truetype(
        "C:/Windows/Fonts/" + ("segoeuib" if b else "segoeui") + ".ttf", n
    )
    ImageDraw.Draw(a).text((x, y), t, c, font=font, anchor=anchor)


def place(a, id, x, y, scale, box=None):
    o = Image.open(w / (id + ".png")).convert("RGBA")
    if box:
        o = o.crop(box)
    o = o.resize(
        (round(o.width * scale), round(o.height * scale)), Image.Resampling.LANCZOS
    )
    a.paste(o, (x - o.width // 2, y), o)


def save(a, tag):
    a.save(w / (tag + ".png"))


labels = ["Исходная 01Б", "Голова −9%", "Ноги +8 см", "Обе правки", "D и грудь +1,8 см"]


def figures(seq, name, view):
    a = new(490 * len(seq), 1090)
    text(a, 28, 44, "Анна     /     Пропорции в одном масштабе", 33, fg, True, "lm")
    text(
        a,
        28,
        93,
        "Без причёски и рогов     •     Рост измерен от стопы     •     Статические пробы",
        23,
        muted,
        False,
        "lm",
    )
    for i, id in enumerate(seq):
        s = rows[id]
        x = 245 + i * 490
        if i:
            ImageDraw.Draw(a).line((i * 490, 136, i * 490, 1055), fill="#384753")
        text(
            a,
            x,
            163,
            id
            + "   "
            + (
                "Все три правки"
                if id == "E" and len(seq) == 3
                else labels[ord(id) - 65]
            ),
            28,
            gold if id == "A" else sea,
            True,
        )
        place(a, id + view, x, 195, 0.568)
        text(
            a,
            x,
            1035,
            (
                "{:.1f} см     /     {:.2f} головы".format(s["height"], s["units"])
            ).replace(".", ","),
            26,
        )
    save(a, name)


figures("ABCDE", "Five", "front")
figures("ACE", "Three", "turn")
a = new(2060, 893)
text(
    a,
    35,
    46,
    "Один рост 181,7 см     /     Одинаковые плечи и талия",
    34,
    fg,
    True,
    "lm",
)
text(
    a,
    35,
    99,
    "Меняется выступ груди и передней части куртки. Варианты без причёски.",
    26,
    muted,
    False,
    "lm",
)
for j, (key, label) in enumerate(
    [("D", "D    Текущий объём"), ("E", "E    Выступ +1,8 см")]
):
    x = 515 + j * 1030
    text(a, x, 166, label, 32, gold if not j else sea, True)
    place(a, key + "turn", x - 210, 212, 1.05, (182, 48, 638, 657))
    place(a, key + "side", x + 285, 212, 1.05, (220, 48, 570, 657))
ImageDraw.Draw(a).line((1030, 133, 1030, 853), fill="#3d5160")
save(a, "Profile")
