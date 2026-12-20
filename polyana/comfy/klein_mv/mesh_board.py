"""One visual report from actual, matched Godot camera captures."""
import sys
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw,ImageChops
out,shared=map(Path,sys.argv[1:])
root=shared/"output/Seneschal"
canvas=Image.new("RGB",(1370,1140),"#1c2023")
draw=ImageDraw.Draw(canvas)
font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",24)
rows=[("Входной лист   ·   MV и Klein",None),("Pixal3D   ·   4 вида", "hybrid_v1"),("Pixal3D   ·   только анфас и оборот","hybrid_pair")]
sheet=Image.open(root/"MV_Klein/Sheet_00001_.png").convert("RGB")
for r,(title,key) in enumerate(rows):
    y=380*r
    draw.text((18,y+7),title,font=font,fill="#efdebd")
    for j,tag in enumerate(["front","side","back","other"]):
        x0,y0=j%2*1024,j//2*1024
        panel=sheet.crop((x0,y0,x0+1024,y0+1024))
        if key:
            if key=="hybrid_v1" or j in (0,2):
                crop=Image.open(root/key/"mesh"/f"{j+1}_00001.png").convert("RGB")
                assert not ImageChops.difference(panel,crop).getbbox()
            panel=Image.open(out/key/"shots"/f"item_{tag}.png")
        panel=panel.convert("RGBA").resize((330,330),Image.Resampling.LANCZOS)
        canvas.paste(panel,(10+j*340,y+43),panel)
canvas.save(out/"pixal_compare.jpg",quality=95)
