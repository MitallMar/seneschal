"""Generate small, genuinely decodable PNG/JPEG fixtures for the offline suite.

The previous 517-byte JPEG had a syntactically plausible SOI/SOF/EOI envelope
but Pillow reported 'broken data stream when reading image file'. These files
are authored here from pixels, not hand-made byte strings, and are decoded by
check-fixtures.py before any vision test is allowed to report success.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "fixtures"


def font(size: int):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def make_png(path: Path) -> None:
    image = Image.new("RGB", (224, 112), (246, 248, 252))
    draw = ImageDraw.Draw(image)
    draw.rectangle((8, 8, 216, 104), outline=(24, 38, 64), width=3)
    draw.rectangle((18, 58, 108, 94), fill=(20, 104, 192))
    draw.ellipse((126, 16, 206, 70), fill=(214, 50, 72))
    draw.line((22, 26, 104, 46), fill=(8, 118, 76), width=4)
    draw.text((26, 8), "PNG 7F3A", fill=(10, 20, 30), font=font(19))
    draw.text((122, 78), "IMAGE_ONLY_SENTINEL_4D2A", fill=(80, 20, 100), font=font(13))
    image.save(path, format="PNG", optimize=True)


def make_jpeg(path: Path) -> None:
    image = Image.new("RGB", (224, 112), (255, 250, 240))
    draw = ImageDraw.Draw(image)
    draw.rectangle((8, 8, 216, 104), outline=(60, 30, 10), width=3)
    draw.rectangle((20, 18, 104, 52), fill=(25, 150, 86))
    draw.ellipse((118, 46, 206, 98), fill=(190, 40, 154))
    draw.line((18, 82, 102, 98), fill=(216, 112, 18), width=5)
    draw.text((26, 8), "JPEG B91C", fill=(20, 20, 20), font=font(19))
    draw.text((122, 16), "IMAGE_ONLY_SENTINEL_9E61", fill=(20, 30, 100), font=font(13))
    image.save(path, format="JPEG", quality=91, subsampling=0, optimize=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    png = OUT / "vision-png.png"
    jpeg = OUT / "vision-jpeg.jpg"
    make_png(png)
    make_jpeg(jpeg)
    manifest = {}
    for path in (png, jpeg):
        data = path.read_bytes()
        with Image.open(path) as image:
            image.load()
            manifest[path.name] = {
                "format": image.format,
                "mode": image.mode,
                "size": list(image.size),
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
    (OUT / "fixtures.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest))


if __name__ == "__main__":
    main()
