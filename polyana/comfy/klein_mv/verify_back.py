"""Verify the assembled sheet, export exact tiles and a four-view proof."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_fill_holes, binary_erosion

original, result, dest = map(Path, sys.argv[1:])
def pixels(path):
    return np.asarray(Image.open(path).convert("RGB"))

before, after = pixels(original), pixels(result)
assert before.shape == after.shape == (2048,2048,3)
back = after[1024:,:1024]
assert np.array_equal(back,pixels(result.with_name(result.name.replace("Sheet_", "Back_"))))
def contour(x):
    return binary_fill_holes(np.asarray(Image.fromarray(x).convert('L')) > 30)
prev = contour(before[1024:,:1024])
current = contour(back)
print("silhouette XOR",np.count_nonzero(prev ^ current))
print("outside changed",np.count_nonzero((before[1024:,:1024]!=back)[~prev]))
print("dark pixels inside",np.count_nonzero((back.max(axis=2)<50) & binary_erosion(prev,iterations=16)))
assert np.array_equal(prev,current)
assert np.array_equal(before[1024:,:1024][~prev],back[~prev])
dest.mkdir(exist_ok=True,parents=True)
board=Image.new("RGB",(1640,468),"#181c20")
draw=ImageDraw.Draw(board)
font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",23)
for i,title in enumerate(["Анфас", "Первый профиль", "Оборот · Klein", "Второй профиль"]):
    x,y = (i%2)*1024, (i//2)*1024
    im=after[y:y+1024,x:x+1024]
    diff=(before[y:y+1024,x:x+1024]!=im).any(axis=2)
    print(title,int(diff.sum()))
    assert bool(diff.any())==(i==2)
    path=dest/f"View_{i+1:05}_.png"
    Image.fromarray(im).save(path)
    assert np.array_equal(pixels(path),im)
    draw.text((12+408*i,11),title,font=font,fill="#f3e5cd")
    board.paste(Image.fromarray(im).resize((400,400),Image.Resampling.LANCZOS),(8+408*i,58))
board.save(dest/"Four.png")
