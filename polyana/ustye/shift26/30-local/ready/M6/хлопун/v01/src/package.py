from pathlib import Path
import sys,json,hashlib,shutil
from PIL import Image,ImageDraw,ImageFont
d=Path(sys.argv[1])
target=Path(sys.argv[2])
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
src=Path(__file__).parent
assert not load(d/'geometry.json')['issues']
assert not load(d/'material.json')['issues']
stats=load(d/'motion.json')
for clip in stats['clips'].values():
    assert not clip['contacts'] and clip['fixed_drift']==clip['first']==clip['last']==0
target.mkdir(parents=True,exist_ok=False)
(target/'src').mkdir()
for n in ('M6.blend','M6.glb','build.json','motion.json','material.json','geometry.json'):
    shutil.copyfile(d/n,target/n)
    assert sha(d/n)==sha(target/n)
for p in src.glob('*.py'):shutil.copyfile(p,target/'src'/p.name)
shutil.copytree(d/'views',target/'views')
markers=dict(name='M6_Snap',duration=3.,idle='M6_Wait',idle_duration=2.,trigger_radius_m=1.13,root_motion=False,warning_starts=0.,warning_high=.5,closing_begins=.9,closes=1.1,vulnerable_from=1.1,vulnerable_until=2.1,open_again=3.)
with (target/'timing.json').open('x') as out:json.dump(markers,out,indent=2)
order=['01_ready','03_warn','04_close','02_bud','05_back','06_loop']
labels=['0 с · насторожен','0,8 с · перед хлопком','1 с · смыкание','1,4 с · уязвимость','2,6 с · возврат','Ожидание · вдох']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
out=Image.new('RGB',(1260,715),(28,34,37))
draw=ImageDraw.Draw(out)
for i,n in enumerate(order):
    im=Image.open(d/'views'/(n+'.png')).convert('RGB');im.thumbnail((410,310),Image.Resampling.LANCZOS)
    x,y=420*(i%3)+5,356*(i//3)+2
    draw.text((x+10,y+3),labels[i],font=font,fill=(227,212,182));out.paste(im,(x,y+34))
out.save(target/'Overview.jpg',quality=95,subsampling=0)
out=Image.new('RGB',(996,376),(28,34,37))
draw=ImageDraw.Draw(out)
for row,span in enumerate((16,32)):
    draw.text((12,row*206+5),str(span)+' м',font=font,fill=(227,212,182))
    for k,i in enumerate((0,1,2,3)):
        im=Image.open(d/'views'/(order[i]+'.png')).convert('RGB')
        width=round(3.23*1080/span)
        im.thumbnail((width,round(width*496/660)),Image.Resampling.LANCZOS)
        x=60+k*232+(232-im.width)//2
        y=row*206+32
        draw.text((60+k*232,2+row*206),labels[i],font=font,fill=(227,212,182))
        out.paste(im,(x,y))
out.save(target/'Distance.png')
with (target/'sha256.json').open('x') as out:json.dump({p.relative_to(target).as_posix():sha(p) for p in target.rglob('*') if p.is_file()},out,indent=2)
print(sha(target/'M6.glb'))
