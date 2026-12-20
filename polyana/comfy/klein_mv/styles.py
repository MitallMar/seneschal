"""One comparison sheet from three existing local Klein outputs."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont
root, dest = map(Path, sys.argv[1:])
samples = [
    ("Исходный промпт", "atlas_shim/text/text_00001_.png"),
    ("Добавлена только манера", "Klein/ustye_00001_.png"),
    ("Новая редакция художника", "ustye_artist/text/text_00001_.png")]
canvas = Image.new("RGB", (1488,558), "#1b2024")
draw = ImageDraw.Draw(canvas)
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 24)
for i,(label,name) in enumerate(samples):
    x=12+492*i
    draw.text((x+4,14),label,font=font,fill="#efeadf")
    with Image.open(root/name) as image:
        assert image.size == (1024,1024)
        canvas.paste(image.convert("RGB").resize((480,480),Image.Resampling.LANCZOS),(x,64))
canvas.save(dest,quality=96)
