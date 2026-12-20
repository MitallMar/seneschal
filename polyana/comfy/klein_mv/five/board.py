from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from batch import items,out

def board(run,mode):
    size=296
    labels={"front":["Задание художника · Klein"],"turn":["Klein","Анфас","Профиль 1","Оборот","Профиль 2"],"mesh":["Klein","Pixal · спереди","Профиль","Оборот","Игровая камера"],"check":["Вход · оборот","Вход · правка","Форма","Сверху","Снизу"],"approved":[]}[mode]
    records=list(items(run))
    if mode in ("approved","mesh"):
        if mode=="approved":labels=["Концепт","Анфас","Профиль 1","Оборот","Профиль 2"]
        import json
        selected=json.loads((run/"selection.json").read_text(encoding="utf-8-sig"))
    width=5 if mode=="front" else len(labels)
    result=Image.new("RGB",(width*size+24,48+(1 if mode=="front" else len(records))*(size+26)+8),"#151a1e")
    d=ImageDraw.Draw(result)
    font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",19)
    for i,lab in enumerate(labels):d.text((16+i*size,9),lab,font=font,fill="#dbbd88")
    for j,(obj,path) in enumerate(records):
        folder=out/path.name
        pics=[folder/"text/text_00001_.png"]
        if mode in ("approved","mesh") and selected[obj["id"]]=="rebuild":
            pics=[folder/"rebuild/text_00001_.png"]
        if mode=="approved":
            sheet=Image.open(folder/selected[obj["id"]]/"Sheet_00001_.png")
            for u,v in [(0,0),(1024,0),(0,1024),(1024,1024)]:
                pics.append(sheet.crop((u,v,u+1024,v+1024)))
        if mode=="turn":pics+=[folder/"turn"/f"View_{i:05}_.png" for i in range(1,5)]
        if mode=="mesh":pics += [path/"shots"/(a+".png") for a in ("item_front","item_side","item_back","item_game")]
        if mode=="check":pics=[folder/"turn/View_00003_.png",folder/"fix/Back_00001_.png"]+[path/"shots"/(a+".png") for a in ("item_clay","item_above","item_below")]
        y=46+(0 if mode=="front" else j*(size+26))
        x=16+(j*size if mode=="front" else 0)
        d.text((x,y),obj["name"],font=font,fill="#efeadd")
        for i,p in enumerate(pics):
            if isinstance(p,Image.Image):
                result.paste(p.resize((size-8,size-8),Image.Resampling.LANCZOS),(x+i*size,y+29))
            elif p.exists():
                with Image.open(p) as im: im=im.convert("RGBA").resize((size-8,size-8),Image.Resampling.LANCZOS)
                result.paste(im,(x+i*size,y+29),im)
    result.save(run/(mode+".jpg"),quality=95,subsampling=0)
if __name__=="__main__":board(Path(sys.argv[1]),sys.argv[2])
