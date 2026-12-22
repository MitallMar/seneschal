"""Reopen the original seven runs without launching inference. Render a diagnostic contact sheet."""
from pathlib import Path
import json,os,sys
from PIL import Image,ImageDraw,ImageFont

dest=Path(sys.argv[1])
shared=Path(os.environ['LOCALAPPDATA'])/'Comfy-Desktop/ComfyUI-Shared/output/Seneschal'
original=Path('outputs/gear07a')
read=lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
items=read(original/'items.json')
angles=[0,45,90,180,270,315]
paths=list((shared/'MV/raw').glob('20261221-*/subject.txt'))
size=205
canvas=Image.new('RGB',(size*8,50+(size+30)*len(items)),'#192123')
draw=ImageDraw.Draw(canvas)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
for j,title in enumerate(['Klein','Вход MV',*[str(a)+'°' for a in angles]]):
    draw.text((10+j*size,9),title,fill='#ffcb85' if title not in ('45°','315°') else '#a7b5b3',font=font)
for i,row in enumerate(items):
    subject,=[p for p in paths if p.read_text(encoding='utf-8').strip()==row['mv']]
    folder=subject.parent
    meta=read(folder/'run.json')
    assert meta['angles']==angles and meta['ordered_angles']==[0,90,180,270]
    assert [meta[k] for k in ('seed','steps','size','strength')]==[42,30,768,1.0]
    front=shared/('gear07a_'+row['id'])/'text/text_00001_.png'
    with Image.open(front) as a, Image.open(folder/'ref.png') as b:
        assert a.convert('RGB').tobytes()==b.convert('RGB').tobytes()
    y=42+(size+30)*i
    draw.text((10,y),row['name'],font=font,fill='#f3ead5')
    for j,path in enumerate([front,folder/'condition.png',*[folder/f'angle_{a:03}.png' for a in angles]]):
        with Image.open(path) as pic:
            if j:assert pic.size==(768,768)
            canvas.paste(pic.convert('RGB').resize((size-5,size-5),Image.Resampling.LANCZOS),(6+j*size,y+26))
    print(row['id'],meta['peak_torch_mib'])
canvas.save(dest/'raw-views.jpg',quality=96,subsampling=0)
