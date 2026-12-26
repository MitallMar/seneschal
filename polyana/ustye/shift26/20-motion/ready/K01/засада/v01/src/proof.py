"""K01 contact sheet and original-size thumbnails at two nominal relative scales."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys,struct
out=Path(sys.argv[1])
raw=(out/'K01.glb').read_bytes()
j=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
clips={a['name']:max(j['accessors'][s['input']]['max'][0] for s in a['samplers']) for a in j['animations']}
assert abs(clips['K01_Ambush']-1.9)<1e-5
summary=dict(clips=clips,vertices=sum(j['accessors'][p['attributes']['POSITION']]['count'] for m in j['meshes'] for p in m['primitives']),
             triangles=sum(j['accessors'][p['indices']]['count']//3 for m in j['meshes'] for p in m['primitives']),joints=len(j['skins'][0]['joints']))
(out/'build.json').write_text(json.dumps(summary,indent=2))
print(summary)
frames=[1,16,22,38,40,43,58]
labels=['Засада','Выход','Взвод','Начало дуги','Сечение','Удар','Стойка']
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
large=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',22)
sheet=Image.new('RGB',(1480,1140),'#1a1b1b')
draw=ImageDraw.Draw(sheet)
for i,(f,label) in enumerate(zip(frames,labels)):
    y=16+i*160
    draw.text((20,y+48),label,font=large,fill='#efcc93')
    draw.text((20,y+80),f'{(f-1)/30:.2f} с   ·   {f}',font=font,fill='#b5b3ac')
    for k in range(3):
        im=Image.open(out/f'Pose_{k}_{f:02d}.png').convert('RGB')
        sheet.paste(im.resize((229,153),Image.Resampling.LANCZOS),(188+234*k,y))
        if k==1:
            for n,px in enumerate([78,35]):
                w=round(2.95*px/1.75);h=round(w*2/3)
                x=969+260*n
                draw.text((x,y+8),f'Человек 1,75 м · {px} px',font=font,fill='#ccc7c1')
                sheet.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x+(150-w)//2,y+90-h//2))
sheet.save(out/'Ambush.png')
