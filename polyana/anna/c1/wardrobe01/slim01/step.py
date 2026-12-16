from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import subprocess, sys

dst = Path(sys.argv[1])
dst.mkdir(exist_ok=True)
gold = "#edc796"

font = lambda sz, bold=False: ImageFont.truetype(
    "C:/Windows/Fonts/" + ("segoeuib" if bold else "segoeui") + ".ttf", sz
)


def sheet(cols, view, labels, width=340):
    n = len(labels)
    im = Image.new("RGB", (width * n, 606), "black")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, 55), fill="#151a20")
    for i, lab in enumerate(labels):
        img = Image.open(Path(cols[i], view[i] + ".png"))
        x = 507 - width // 2
        im.paste(img.crop((x, 0, x + width, 550)), (width * i, 56))
        d.text(
            (i * width + width // 2, 27),
            lab,
            font=font(19, True),
            anchor="mm",
            fill=gold if i else "#e2e8ef",
        )
        if i:
            d.line((width * i, 0, width * i, 606), fill="#242b33")
    return im


pair = ["E   ·   Было", "S   ·   Примерка"]
with subprocess.Popen(
    [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1040x606",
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
        str(dst / "Step.mp4"),
    ],
    stdin=subprocess.PIPE,
) as p:
    for label in ("walk", "close"):
        frames = [
            sheet(["old", "thint8"], [f"{label}{i:03}"] * 2, pair, 520).tobytes()
            for i in range(45)
        ]
        for rate in (1, 1, 2):
            for frame in frames:
                for _ in range(rate):
                    p.stdin.write(frame)
    p.stdin.close()
    assert p.wait() == 0
