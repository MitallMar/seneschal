from roundtrip import root,old,here,read,sha,Image
from PIL import ImageDraw, ImageFont
import json
items=read(here.parent/'gear01/items.json')
s=read(here/'scores.json')
rows=[]
def font(n):return ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',n)
page=Image.new('RGB',(2020,7*365+84),'#151c21')
pen=ImageDraw.Draw(page)
for x,title in enumerate(['F · Single','F · Multi-View','L · Single','L · Multi-View','¾ · Single','¾ · Multi-View']):
    pen.text((20+330*x,17),title,font=font(24),fill='#96dfce')
for i,item in enumerate(items,1):
    d=root/f'case{i}'
    a=old/d.name
    r=s['rows'][item['id']]
    c=read(root/'blind.json')[i-1]
    y=58+365*(i-1)
    pen.text((20,y),item['name']+'     /     '+r['single']+'   →   '+r['pixal'],font=font(21),fill='#f0cca5')
    for j,path in enumerate([a/'F.png',d/'F.png',a/'L.png',d/'L.png',d/'one-front.png',d/'two-front.png']):
        im=Image.open(path)
        assert im.size==(1024,1024)
        b=Image.new('RGB',im.size)
        b.paste(im,(0,0),im)
        page.paste(b.resize((322,322),Image.Resampling.LANCZOS),(20+330*j,y+32))
    rows.append(dict(name=item['name'],criteria=item['criteria'],note=c['note'],r=r,first=read(a/'mesh.json')['triangles'],audit=read(d/'audit.json')))
page.save(root/'comparison.jpg',quality=96,subsampling=0)
page.resize((970,1267),Image.Resampling.LANCZOS).save(root/'preview.jpg',quality=95)
payload=json.dumps(dict(rows=rows,summary=s['passed']),ensure_ascii=False).replace('<',r'\u003c')
(root/'review.html').write_text((here/'review.html').read_text(encoding='utf8').replace('/*DATA*/',payload),encoding='utf8')
