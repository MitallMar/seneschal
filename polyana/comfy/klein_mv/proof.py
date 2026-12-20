"""Visual QA board and pixel checks for the four inputs of Pixal3D."""
import argparse
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont
import numpy as np

p = argparse.ArgumentParser()
p.add_argument('sheet', type=Path)
p.add_argument('output', type=Path)
p.add_argument('--shots', type=Path)
p.add_argument('--crops', type=Path)
p.add_argument('--control', type=Path)
a = p.parse_args()
sheet = Image.open(a.sheet).convert('RGB')
assert sheet.size == (2048, 2048)
panels = [sheet.crop((x, y, x+1024, y+1024)) for y in (0, 1024) for x in (0, 1024)]
if a.crops:
    for i, panel in enumerate(panels, 1):
        path, = a.crops.glob(str(i)+'_*.png')
        assert ImageChops.difference(Image.open(path).convert('RGB'), panel).getbbox() is None
    print('All four crops match pixel for pixel')
rows = [('MV-Adapter', panels)]
if a.control:
    rows.insert(0, ('Контрольные рисунки художника', [
        Image.open(next(a.control.glob(f"0{i}_*_00001.png"))) for i in range(1,5)]))
    def silhouette(im):
        m = im.convert("L").point(lambda v: 255 if v > 20 else 0)
        m = m.crop(m.getbbox())
        m = m.resize((round(m.width * 680 / m.height), 680), Image.Resampling.NEAREST)
        out = Image.new("L", (1024,680))
        out.paste(m, ((1024-m.width)//2,0))
        return np.asarray(out) > 0
    for lhs,rhs in zip(rows[0][1], panels):
        x,y = silhouette(lhs),silhouette(rhs)
        print("IoU",round(100*(x & y).sum() / (x | y).sum(),2))
if a.shots:
    def shot(name):
        return Image.open(a.shots / ('item_'+name+'.png'))
    for title, names in [('Pixal3D     /     проверка в Godot', ['front','side','back','other']),
                         ('Объём     /     игровой ракурс, оборот, сверху, форма без текстуры',
                          ['game','rear','above','clay'])]:
        rows.append((title, [shot(n) for n in names]))
w = 360
canvas = Image.new("RGB", (4*w+50, len(rows)*(w+68)+16), "#171b1e")
d = ImageDraw.Draw(canvas)
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 24)
for r, (label, images) in enumerate(rows):
    y = r*(w+68)
    d.text((16,y+11), label, font=font, fill="#e1dccd")
    for col, image in enumerate(images):
        if label == "MV-Adapter":
            d.text((w-55+col*(w+10), y+11), f"{90*col}°", font=font, fill="#d0b88d")
        im = image.convert("RGBA").resize((w,w),Image.Resampling.LANCZOS)
        canvas.paste(im, (10+col*(w+10), y+57), im.getchannel("A"))
canvas.save(a.output,quality=95)
