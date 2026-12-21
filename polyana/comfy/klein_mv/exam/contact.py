"""One local proof at two scales. Shows the delivered 1024 px views without corrections."""
from pathlib import Path
import sys,os,json
from PIL import Image,ImageFont,ImageDraw
run=Path(sys.argv[1])
root=Path(os.environ["LOCALAPPDATA"])/'Comfy-Desktop/ComfyUI-Shared/output/Seneschal'
items=json.loads((run/'items.json').read_text(encoding="utf-8-sig"))
def font(size,bold=False):return ImageFont.truetype("C:/Windows/Fonts/segoeui"+("b" if bold else "")+".ttf",size)
def render(size,path,scores):
    width=4*size+40
    canvas=Image.new("RGB",(width,len(items)*(size+55)+84),"#171e20")
    d=ImageDraw.Draw(canvas)
    d.text((16,8),"УСТЬЕ    /    Пять предметов     ·     слепая проверка" if scores else "УСТЬЕ    /    Контрольные виды",font=font(25,True),fill="#f3ddae")
    if scores:d.text((width-18,12),"Codex  /  DeepSeek      + принято    × ошибка    ? неясно",font=font(18),fill="#dee6dc",anchor="ra")
    for i,title in enumerate(["Анфас","Первый профиль","Оборот","Второй профиль"]):
        d.text((16+size*i,48),title,font=font(19),fill="#c9d2c8")
    if scores:
        truth=json.loads((run/'control.json').read_text(encoding='utf-8'))
        obs=json.loads((run/(scores+'.json')).read_text(encoding='utf-8'))
    for j,obj in enumerate(items):
        key=obj['id']
        folder=root/(run.name+'_'+key)/'turn'
        y=82+j*(size+55)
        d.text((16,y),obj['name'],fill="#f3ddae",font=font(20,True))
        for i,k in enumerate("FLBR"):
            x=16+i*size
            if scores:
                a,b=truth[key]["grade"][i],obs[key]["decision"]["verdicts"][k]
                for l,label in enumerate([a,b]):
                    color={"P":"#9ce0b1","X":"#ff9983","U":"#f5d686"}[label]
                    d.text((x+size-68+30*l,y+27),{"P":"+","X":"×","U":"?"}[label],fill=color,font=font(21,True))
            p=folder/f"View_{i+1:05}_.png"
            if p.exists():
                with Image.open(p) as im:canvas.paste(im.convert("RGB").resize((size-8,size-8),Image.Resampling.LANCZOS),(x,y+53))
    canvas.save(run/path,quality=96,subsampling=0)
if len(sys.argv)>2:render(330,sys.argv[2]+".jpg",sys.argv[2])
else:render(345,"baseline.jpg",None)
