"""Read the 800x600 probe PNGs, compare only the rock interior. Requires Pillow."""
from pathlib import Path
from statistics import mean
import sys
from PIL import Image

ROOT = Path(sys.argv[1])
# Two manually selected interior patches per view, fixed across all settings.
BOXES = {
    16: [(278, 200, 342, 385), (448, 270, 515, 400)],
    32: [(342, 265, 366, 332), (428, 282, 455, 349)]
}
MODES = ("raw", "mips", "bias05", "bias10", "aniso")


def luminance(name):
    with Image.open(ROOT/(name+".png")) as im:
        if im.size != (800, 600):
            raise ValueError(f"{name}: wrong capture size")
        return im.convert("L")


def compare(key, boxes):
    a = luminance(key)
    b = luminance(key+"_step")
    error = []
    detail = []
    for left, top, right, bottom in boxes:
        for x in range(left, right):
            for y in range(top, bottom):
                p, q = a.getpixel((x,y)), a.getpixel((x+1,y))
                # Camera shifted right by 0.5 px. Light and mesh kept fixed.
                error.append(abs(b.getpixel((x,y)) - (p + q)*0.5))
                detail.append(abs(p-q))
    return len(error), round(mean(error),3), round(mean(detail),3)


for span, boxes in BOXES.items():
    for mode in MODES:
        key = f"{mode}_{span}"
        print(key, *compare(key,boxes))

for a, b in [("02_mcp","03_mapped"),("03_mapped","04_normal"),
             ("04_normal","05_complete"),("05_complete","raw_close")]:
    xs, ys = luminance(a), luminance(b)
    changes = [abs(xs.getpixel((x,y))-ys.getpixel((x,y)))
               for x in range(236,323) for y in range(170,422)]
    print(a,b, "mean absolute difference:", round(mean(changes),4))
