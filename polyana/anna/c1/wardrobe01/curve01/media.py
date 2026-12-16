"""Comparison sheets and fixed time step walk for S, T, U."""

from pathlib import Path
import sys, subprocess
from PIL import Image, ImageDraw, ImageFont
import numpy as np

v, art, dest = sys.argv[1:]
dest = Path(dest)
dest.mkdir(exist_ok=True)
form = Path("form" + v)


def font(size, bold=True):
    return ImageFont.truetype(
        "C:/Windows/Fonts/" + ("segoeuib" if bold else "segoeui") + ".ttf", size
    )


titles = ["S    /    Исходная", "T    /    Мягче", "U    /    Объёмнее"]


def strip(imgs, labels=titles):
    w, h = imgs[0].size
    board = Image.new("RGB", (w * len(imgs), h + 56), "#182028")
    d = ImageDraw.Draw(board)
    for i, (label, img) in enumerate(zip(labels, imgs, strict=True)):
        assert img.size == (w, h)
        board.paste(img.convert("RGB"), (i * w, 56))
        d.text(
            (w * i + w // 2, 27),
            label,
            anchor="mm",
            font=font(21),
            fill=("#e6bc89", "#dce4ec", "#99dfd7", "#ffd195")[i + 4 - len(imgs)],
        )
        if i:
            d.line((i * w, 0, i * w, board.height), fill="#303a44")
    return board


def save(name, im):
    out = dest / (name + ".png")
    assert not out.exists()
    im.save(out)


def frames(view, width, x=507):
    return [
        Image.open(form / (n + view + ".png")).crop(
            (x - width // 2, 0, x + width // 2, 550)
        )
        for n in "STU"
    ]


for name, view, width, x in [
    ("Three", "shape", 450, 539),
    ("Torso", "body", 450, 507),
    ("Profile", "line", 344, 540),
    ("Turn", "three", 340, 507),
    ("Detail", "chest", 498, 539),
]:
    save(name, strip(frames(view, width, x)))
for view in ("front", "back", "left"):
    w = 346 if view != "left" else 228
    img = Image.open(Path(art) / (view + ".jpg")).convert("RGB")
    rows = np.where((np.asarray(img)[:, :, 2] < 135).any(1))[0]
    full = frames(view, w)
    top, bot = np.where((np.asarray(full[0].convert("RGB")).max(2) > 20).any(1))[0][
        [0, -1]
    ]
    scale = (rows[-1] - rows[0] + 1) / (bot + 1 - top)
    half = round(w * scale / 2)
    cx = img.width // 2
    crop = img.crop((cx - half, rows[0], cx + half, rows[-1] + 1)).resize(
        (w, bot + 1 - top), Image.Resampling.LANCZOS
    )
    save(
        view.capitalize(),
        strip(
            [crop] + [im.crop((0, top, w, bot + 1)) for im in full],
            ["Рисунок 8K"] + titles,
        ),
    )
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
    "1080x606",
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
    str(dest / "Step.mp4"),
]
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
    for label in ("walk", "close"):
        for rate in [1, 1, 2]:
            for i in range(45):
                imgs = [
                    Image.open(Path(run + v, f"{label}{i:03}.png")).crop(
                        (327, 0, 687, 550)
                    )
                    for run in ("startS", "midT", "fullU")
                ]
                frame = strip(imgs).tobytes()
                for _ in range(rate):
                    p.stdin.write(frame)
    p.stdin.close()
    assert p.wait() == 0
