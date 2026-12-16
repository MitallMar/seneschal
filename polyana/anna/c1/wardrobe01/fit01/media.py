"""Matched in-engine frames. No retouching or interpolated poses."""

import sys, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

v = sys.argv[1]
dst = Path(sys.argv[2])
dst.mkdir(exist_ok=True)


def font(size, bold=False):
    return ImageFont.truetype(
        "C:/Windows/Fonts/" + ("segoeuib" if bold else "segoeui") + ".ttf", size
    )


def pair(n, w=572, cx=507, title=""):
    im = Image.new("RGB", (w * 2, 614), "#17212b")
    d = ImageDraw.Draw(im)
    for i, run in enumerate(["control", v]):
        with Image.open(Path(run, n + ".png")) as f:
            im.paste(f.crop((cx - w // 2, 0, cx + w // 2, 550)), (i * w, 64))
        d.text(
            (i * w + 18, 31),
            ["T   /   До", "T   /   Новая посадка"][i],
            font=font(21, True),
            anchor="lm",
            fill=["#d9e2eb", "#8ce0cd"][i],
        )
        d.text(
            ((i + 1) * w - 17, 32), title, font=font(17), anchor="rm", fill="#c0cfdd"
        )
    d.line((w, 0, w, 614), fill="#273644")
    return im


for tag, n, width, cx, title in [
    ("Front", "Tfront", 395, 507, "Стойка"),
    ("Belt", "Twaist", 625, 516, "Пояс"),
    ("Rear", "hem007", 500, 506, "Шаг"),
    ("Run", "hand022", 566, 500, "Бег"),
    ("Hand", "hand037", 590, 505, "Бег"),
    ("Boots", "Tfeet", 480, 507, "Сапоги"),
    ("Side", "Tthree", 420, 507, "Стойка"),
]:
    with (dst / (tag + ".png")).open("xb") as f:
        pair(n, width, cx, title).save(f, format="PNG")


def movie(name, clips):
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1144x614",
        "-r",
        "30",
        "-i",
        "-",
        "-an",
        "-vcodec",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(dst / (name + ".mp4")),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for label, title, count in clips:
            for rate in [1, 1, 2]:
                for i in range(count):
                    caption = title + ("   × 0,5" if rate == 2 else "")
                    frame = pair(label + f"{i:03}", title=caption).tobytes()
                    for _ in range(rate):
                        p.stdin.write(frame)
        p.stdin.close()
        assert p.wait() == 0


movie(
    "Motion",
    [
        ("walk", "Ходьба", 45),
        ("rear", "Ходьба со спины", 45),
        ("run", "Бег", 53),
        ("jog", "Бег со спины", 53),
    ],
)
movie("Close", [("hem", "Подол на шаге", 45), ("hand", "Пояс на бегу", 53)])
