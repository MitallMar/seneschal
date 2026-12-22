"""Local review with full-size comparison, per-camera inspection and direct GLB links."""

import os,json
from PIL import Image,ImageDraw,ImageFont
from compare import tile,sources
from run import here,root,read,Path

score=read(here/'scores.json')
controls=read(here/'blind.json')
items=read(here.parent/'gear01/items.json')
labels=dict(pixal='Pixal3D',base6='MV 6 → 4',base4='MV 4',beta4='Beta 4',pick='Отбор')
def rel(p):return Path(os.path.relpath(p,root)).as_posix()
data=[]
w,h=386,396
sheet=Image.new('RGB',(5*w+48,7*h+110),'#161c20')
draw=ImageDraw.Draw(sheet)
font=lambda sz:ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',sz)
bold=lambda sz:ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',sz)
draw.text((26,8),'Устье    /    Один рисунок, четыре проекции',font=bold(31),fill='#f7e0b7')
for col,(key,title) in enumerate(labels.items()):
    draw.text((24+col*w,60),f'{title}    {sum(score["passed"][key])} / 28',font=bold(22),fill='#a9d8d1')
for i,(item,c) in enumerate(zip(items,controls),1):
    d=root/f'case{i}'
    r=score['rows'][item['id']]
    paths=sources(i)
    paths['pick']=Path(f'outputs/gear07b/case{i}/v{r["pick_index"]}/views.png')
    y=98+h*(i-1)
    for col,key in enumerate(labels):
        x=24+w*col
        draw.text((x,y),(item['name']+'   ·   '+r[key] if col==0 else r[key]+('   ·   v'+str(r['pick_index']) if key=='pick' else '')),font=bold(14),fill='#e8dfd3')
        im=Image.open(paths[key]).convert('RGB')
        for j in range(4):sheet.paste(tile(im,j,177),(x+179*(j%2),y+29+179*(j//2)))
    data.append(dict(name=item['name'],criteria=item['criteria'],id=item['id'],codex=c,score=r,
        paths={k:rel(p) for k,p in paths.items()},audit=read(d/'audit.json')))
sheet.save(root/'comparison.jpg',quality=95,subsampling=0)
html=(here/'review.html').read_text(encoding='utf8')
payload=json.dumps(dict(items=data,score=score,labels=labels),ensure_ascii=False).replace('<',r'\u003c')
(root/'review.html').write_text(html.replace('/*DATA*/',payload),encoding='utf8')
