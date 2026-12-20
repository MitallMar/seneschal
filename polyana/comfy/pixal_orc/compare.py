"""Make QA contact sheets and an offline comparison from Blender renders."""
import base64
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(sys.argv[1])
control = Path(sys.argv[2]) if len(sys.argv) > 2 else root
views = [0, 90, 180, 270]
angles = [0, 45, 90, 135, 180, 225, 270, 315, 360, 405]
colors = [0, 45, 90, 180, 270]
bg = "#20252b"
models = {"Pixal": "Pixal3D", "TripoHD": "Tripo HD", "Smart1": "Tripo Smart 1"}
refs = dict(zip(views, sorted((control / "result/3d/PixalOrc01/views").glob("*_00001.png")), strict=True))


def frame(name, angle, mode):
    if name == "Ref":
        return Image.open(refs[angle]).convert("RGB")
    directory = root if name == "Pixal" else control
    return Image.open(directory / f"{name}_{mode}_{angle:03}.png").convert("RGBA")


def display(name, angle, mode, size):
    img = frame(name, angle, mode)
    if name == "Ref":
        return img.resize((size, size), Image.Resampling.LANCZOS)
    out = Image.new("RGB", (size, size), bg)
    img = img.resize((size, size), Image.Resampling.LANCZOS)
    out.paste(img, mask=img.getchannel("A"))
    return out


def mask(name, angle):
    img = frame(name, angle, "clay")
    m = img.convert("L") if name == "Ref" else img.getchannel("A")
    m = m.point(lambda v: 255 if v > (20 if name == "Ref" else 127) else 0)
    m = m.crop(m.getbbox())
    m = m.resize((round(m.width * 680 / m.height), 680), Image.Resampling.NEAREST)
    out = Image.new("L", (1024, 680))
    out.paste(m, ((1024 - m.width) // 2, 0))
    return np.asarray(out) > 0


def sheet(names, chosen, mode, size, path):
    gap = 5
    step = size + gap
    pic = Image.new("RGB", (step * len(names) - gap, step * len(chosen) + 60), "#12161b")
    draw = ImageDraw.Draw(pic)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 25)
    small = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    for col, n in enumerate(names):
        x = col * step
        draw.text((x+15, 13), models.get(n, "Референс"), font=font, fill="#94dbcd" if n == "Pixal" else "#e2e4e6")
        if n in models:
            directory = root if n == "Pixal" else control
            count = json.loads((directory / (n+".json")).read_text())["triangles"]
            draw.text((x+size-15, 22), f"{count:,} трис".replace(",", " "), font=small, anchor="ra", fill="#9eaab6")
        for row, angle in enumerate(chosen):
            pic.paste(display(n, angle, mode, size), (x, 60 + row * step))
    pic.save(root / path, quality=95, subsampling=0)


def encode(im):
    buffer = io.BytesIO()
    im.save(buffer, "JPEG", quality=94, subsampling=0)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()


stats = {}
for name in models:
    stats[name] = {}
    for deg in views:
        ref, cur = mask("Ref", deg), mask(name, deg)
        stats[name][deg] = round(float((cur & ref).sum() / (cur | ref).sum()), 4)
print(stats)
(root / "silhouettes.json").write_text(json.dumps(stats, indent=2))
sheet(["Ref", "Pixal", "TripoHD"], [0, 90], "pbr", 480, "color.jpg")
sheet(["Pixal", "TripoHD", "Smart1"], [0, 45, 90], "clay", 440, "clay.jpg")
sheet(["Pixal", "TripoHD"], [135, 180, 225, 270, 315, 360, 405], "clay", 330, "check.jpg")
images = {}
for mode, steps in [("clay", angles), ("pbr", colors)]:
    for n in models:
        if mode == "pbr" and n == "Smart1":
            continue
        for deg in steps:
            images[f"{n}_{mode}_{deg}"] = encode(display(n, deg, mode, 800))
for deg in views:
    images[f"Ref_{deg}"] = encode(display("Ref", deg, "pbr", 800))
html = Path(__file__).with_name("viewer.html").read_text(encoding="utf-8")
(root / "compare.html").write_text(html.replace("/*FRAMES*/{}", json.dumps(images)), encoding="utf-8")

trials = [("20°", control), ("6°", control / "fov6"), ("3°", control / "fov3")]
if all((d / "Pixal_clay_360.png").exists() for _, d in trials):
    preview = Image.new("RGB", (1320, 1380), "#12161b")
    title = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 25)
    for col, (label, folder) in enumerate(trials):
        x = col * 440
        ImageDraw.Draw(preview).text((x + 14, 12), "Pixal3D   ·   " + label, font=title, fill="#94dbcd")
        for row, name in enumerate(["pbr_000", "clay_045", "clay_360"]):
            im = Image.open(folder / f"Pixal_{name}.png").convert("RGBA").resize((436,436), Image.Resampling.LANCZOS)
            tile = Image.new("RGB", im.size, bg)
            tile.paste(im, mask=im.getchannel("A"))
            preview.paste(tile, (x, 60 + row * 440))
    preview.save(control / "cameras.jpg", quality=95, subsampling=0)
