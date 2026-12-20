"""One side-by-side proof of proposed edits before manual selection."""
from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from batch import items,out
run=Path(sys.argv[1])
folder=sys.argv[2]
plans=json.loads((run/(folder+".json")).read_text(encoding="utf-8-sig"))
size=320
img=Image.new("RGB",(2*size+210,size*len(plans)+48),"#191d1f")
draw=ImageDraw.Draw(img)
font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",19)
draw.text((200,9),"До",font=font,fill="#ffe2b6")
draw.text((200+size,9),"После",font=font,fill="#ffe2b6")
row=0
for obj,d in items(run):
    key=obj["id"]
    if key not in plans:continue
    slot=plans[key]["slot"]
    i="FLBR".index(slot)
    x,y=i%2*1024,i//2*1024
    draw.text((10,row*size+60),key+" / "+slot,font=font,fill="#ffe2b6")
    for j,f in enumerate(("turn",folder)):
        with Image.open(out/d.name/f/"Sheet_00001_.png") as sheet:
            img.paste(sheet.crop((x,y,x+1024,y+1024)).resize((size-6,size-6),Image.Resampling.LANCZOS),(200+size*j,46+row*size))
    row+=1
img.save(run/(folder+".jpg"),quality=96)
