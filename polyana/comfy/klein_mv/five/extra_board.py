"""One camera setup per bounding extent. Compare the optional second pass."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
run=Path(sys.argv[1])
img=Image.new("RGB",(1370,4*378+8),"#151a1e")
d=ImageDraw.Draw(img)
font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",21)
for row,(key,name) in enumerate([("prong","Камертонный сучок"),("vessel","Сосуд")]):
    for i,base in enumerate((run,run/"pair01")):
        y=(2*row+i)*378
        d.text((14,y+6),name+"  ·  "+["четыре вида","анфас и оборот"][i],fill="#eacb9d",font=font)
        for j,angle in enumerate(("front","back","game","above")):
            path=base/(base.name+"_"+key)/"shots"/("item_"+angle+".png")
            with Image.open(path) as a:
                small=a.convert("RGBA").resize((330,330),Image.Resampling.LANCZOS)
                img.paste(small,(10+340*j,y+43),small)
img.save(run/"extra.jpg",quality=96)
