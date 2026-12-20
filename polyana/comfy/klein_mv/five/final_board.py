"""Final board from approved drawings and preferred Godot captures."""
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(sys.argv[1])
rows=json.loads((root/'manifest.json').read_text(encoding="utf-8"))
w=282
canvas=Image.new("RGB",(w*5+28,340*len(rows)+84),"#151b1e")
d=ImageDraw.Draw(canvas)
def font(size,b=False):return ImageFont.truetype("C:/Windows/Fonts/"+("segoeuib" if b else "segoeui")+".ttf",size)
d.text((20,5),"УСТЬЕ     /     Пять предметов для Blender",font=font(27,True),fill="#eacfa4")
for i,label in enumerate(["Рисунок Klein","Модель · анфас","Оборот","Вид из игры","Форма без материала"]):
    d.text((20+i*w,49),label,font=font(19),fill="#aac1bf")
for i,row in enumerate(rows):
    base=root/row["asset_id"]
    location=(root/row["preferred"]).parent
    y=80+i*340
    d.line((18,y,canvas.width-18,y),fill="#35444a")
    d.text((20,y+8),row["name"],font=font(22,True),fill="#e8e4da")
    d.text((canvas.width-22,y+11),row["asset_id"]+("    /    2 вида" if location!=base else "    /    4 вида"),anchor="ra",font=font(18),fill="#d2af77")
    ref=base/'references/revised.png'
    if not ref.is_file(): ref=base/'references/concept.png'
    paths=[ref]+[location/"preview"/f"item_{a}.png" for a in ('front','back','game','clay')]
    for j,path in enumerate(paths):
        with Image.open(path) as im: thumb=im.convert("RGBA").resize((w-8,w-8),Image.Resampling.LANCZOS)
        canvas.paste(thumb,(18+j*w,y+49),thumb)
canvas.save(root/"preview.jpg",quality=96,subsampling=0)
