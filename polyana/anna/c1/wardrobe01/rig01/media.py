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


def still(name, letters, view, labels, width):
    im = sheet(["set4"] * len(letters), [k + view for k in letters], labels, width)
    im.save(dst / (name + ".png"))


pair = ["A   ·   01Б", "E   ·   Примерка"]
still(
    "Front",
    "ACDE",
    "front",
    [
        "A   ·   01Б",
        "C   ·   Ноги +8 см",
        "D   ·   C и голова −9%",
        "E   ·   D и грудь +1,8 см",
    ],
    330,
)
still(
    "Waist",
    "EFG",
    "front",
    ["E   ·   Исходная талия", "F   ·   Ширина −5%", "G   ·   Ширина −10%"],
    350,
)
still("Profile", "DE", "chest", ["D   ·   Без прибавки", "E   ·   До +1,8 см"], 460)
still("Neck", "AE", "neck", pair, 580)
panel = Image.new("RGB", (1080, 1212))
for y, view in enumerate(["three", "side"]):
    panel.paste(
        sheet(
            ["set4"] * 3,
            [k + view for k in "AEG"],
            ["A   ·   01Б", "E   ·   Примерка", "G   ·   Талия −10%"],
            360,
        ),
        (0, 606 * y),
    )
panel.save(dst / "Views.png")
worst = sheet(["A04", "E04"], ["close021"] * 2, pair, 520)
worst.save(dst / "Step21.png")
sheet(["A04", "E04"], ["walk044"] * 2, pair, 520).save(dst / "Step44.png")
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
            sheet(["A04", "E04"], [f"{label}{i:03}"] * 2, pair, 520).tobytes()
            for i in range(45)
        ]
        for rate in (1, 1, 2):
            for frame in frames:
                for _ in range(rate):
                    p.stdin.write(frame)
    p.stdin.close()
    assert p.wait() == 0
