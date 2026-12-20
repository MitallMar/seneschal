"""Compare actual sheets without rotating, mirroring or repairing any panel."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root, dest = map(Path, sys.argv[1:3])
rows = [(s.split("=", 1)[0], s.split("=", 1)[1]) for s in sys.argv[3:]]
size = 400
board = Image.new("RGB", (4*size+50, len(rows)*(size+66)+12), "#181c20")
draw = ImageDraw.Draw(board)
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 24)
for r,(title,folder) in enumerate(rows):
    path = root / folder
    with Image.open(path/"Sheet_00001_.png") as f:
        sheet = f.convert('RGB')
    assert sheet.size == (2048,2048)
    y = (size+66)*r
    outlines = []
    draw.text((14,y+11), title, font=font, fill="#f3e5cd")
    for col, label in enumerate(["0°","90°","180°","270°"]):
        x = 10+col*(size+10)
        draw.text((x+size-62,y+11), label, font=font, fill="#d0b88d")
        u, v = col%2*1024, col//2*1024
        panel = sheet.crop((u,v,u+1024,v+1024))
        with Image.open(path/f"View_{col+1:05}_.png") as view:
            assert np.array_equal(panel,view.convert("RGB"))
        mask = panel.convert("L").point(lambda x: 255 if x > 30 else 0)
        left,top,right,bottom = mask.getbbox()
        print(folder,label,round((right-left)/(bottom-top),3))
        outlines.append(np.asarray(mask)>0)
        board.paste(panel.resize((size,size),Image.Resampling.LANCZOS),(x,y+55))
    for i,j in [(0,2),(1,3)]:
        lhs, rhs = outlines[i], outlines[j][:,::-1]
        print("Mirror IoU", i,j, round(100*(lhs&rhs).sum()/(lhs|rhs).sum(),2))
board.save(dest,quality=96,subsampling=0)
