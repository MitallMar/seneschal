"""Compose review plates from the paired Blender frames; never modify the inputs."""
from run import root, read
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
here=Path(__file__).parent
items=read(here.parent/"gear01/items.json")
short=["Кромка","Дозор","Старший дозор","Спуск","Глубокий спуск","Шлем","Берег"]
bg="#121719"; ink="#f6eee0"; gold="#edc58e"; soft="#aebfc2"; card="#283139"
def label(page,x,y,s,size=26,color=ink,bold=False,anchor="lm"):
    font=ImageFont.truetype("C:/Windows/Fonts/segoeui"+("b" if bold else "")+".ttf",size)
    ImageDraw.Draw(page).text((x,y),s,font=font,fill=color,anchor=anchor)
def new(w,h): return Image.new("RGB",(w,h),bg)
def tile(page,x,y,w,h,folder,key,crop=None):
    src=Image.open(folder/(key+".png")).convert("RGBA")
    if crop: src=src.crop(crop)
    else:
        # Keep identical framing; only trim horizontal margins on narrow objects.
        width=min(src.width,int(src.height*w/h))
        if width<src.width: src=src.crop(((src.width-width)//2,0,(src.width+width)//2,src.height))
    src.thumbnail((w,h),Image.Resampling.LANCZOS)
    page.paste(card,(x,y,x+w,y+h))
    page.paste(src,(x+(w-src.width)//2,y+(h-src.height)//2),src)
def sheet(i):
    d=root/f"case{i}"
    m=read(d/"metrics.json")
    page=new(2470,1550)
    label(page,35,48,items[i-1]["name"],38,ink,True)
    label(page,2435,48,"УСТЬЕ    /    СРАВНЕНИЕ ГЕОМЕТРИИ      0"+str(i)+"   ‌/   07",22,gold,True,"rm")
    for j,(k,title) in enumerate(zip("FLBRQ",["Анфас","Левый профиль","Оборот","Правый профиль","Под углом"])):
        x=35+j*482
        label(page,x+236,112,title,24,soft,False,"mm")
        for r,p in enumerate(["before","after"]):
            y=152+r*675
            tile(page,x,y,472,620,d/p,k,(0,0,1440,1440) if i>=4 else None)
    for r,p in enumerate(["До   /   Pixal3D","После   /   Direct3D-V3 1.1"]):
        label(page,35,797+r*675,p,25,gold,True)
    label(page,2435,1472,f"Время прохода   {m['seconds']:.1f} с      ·      Треугольники   {m['before']['triangles']:,} → {m['after']['triangles']:,}".replace(","," "),23,soft,False,"rm")
    page.save(d/"sheet.jpg",quality=95,subsampling=0)
def overview():
    page=new(1780,2250)
    label(page,40,44,"УСТЬЕ     /     СНАРЯЖЕНИЕ                                      23.12.2026",22,gold,True)
    label(page,40,104,"Что изменилось после Direct3D-V3 1.1",44,ink,True)
    label(page,40,160,"В каждой паре слева исходная сетка Pixal3D, справа результат уточнения. Один свет и масштаб.",26,soft)
    for i in range(1,8):
        d=root/f"case{i}"
        w=550 if i<=3 else 838
        x=40+((i-1)%3)*574 if i<=3 else 40+((i-4)%2)*860
        y=206 if i<=3 else 915+((i-4)//2)*647
        label(page,x,y+22,f"0{i}    {short[i-1]}",28,gold,True)
        view="F" if i in (1,2,3,4,6) else "Q"
        if i==7:view="L"
        for j,p in enumerate(["before","after"]):
            left=x+j*(w//2+2)
            tile(page,left,y+57,w//2-2,588 if i<=3 else 510,d/p,view,None if i<=3 or i==7 else (0,0,1440,1440))
            label(page,left+w//4,y+(670 if i<=3 else 594),["До","После"][j],22,soft,False,"mm")
    page.save(root/"comparison.jpg",quality=95,subsampling=0)
    page.thumbnail((950,1250),Image.Resampling.LANCZOS)
    page.save(root/"preview.jpg",quality=94)
if __name__=="__main__":
    for i in map(int,sys.argv[1:]): sheet(i)
    if len(sys.argv)==1:
        overview()
        data=[dict(name=t["name"],short=short[i-1],note=note,metrics=read(root/f"case{i}"/"metrics.json"))
              for i,(t,note) in enumerate(zip(items,read(here/"notes.json"),strict=True),1)]
        html=(here/"review.html").read_text(encoding="utf8").replace("/*DATA*/",json.dumps(data,ensure_ascii=False))
        (root/"review.html").write_text(html,encoding="utf8")
