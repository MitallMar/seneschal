"""One independently shuffled pair per subject, without arm labels on the proof."""
import secrets,sys,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bundle import validate
from generate import originals,root,orig,sha,read

def secure(p,obj):
    if p.exists():assert read(p)==obj
    else:
        with p.open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,indent=2)

def run():
    assert not (root/'control-lock.json').exists()
    rows=list(originals())
    key=root/'mapping.json'
    if not key.exists():
        secure(key,{o['id']:secrets.choice(['beta4','base4']) for i,o,p in rows})
    mapping=read(key)
    assert len(mapping)==7
    inputs={}
    for i,o,raw in rows:
        k=o['id']
        a=mapping[k]
        b='base4' if a=='beta4' else 'beta4'
        assert a in ('base4','beta4')
        for arm in [a,b]:
            validate(arm,i)
            assert read(root/arm/f'case{i}/verified.json')['input']==sha(raw/'condition.png')
        inputs[str(i)]=sha(root/'beta4'/f'case{i}/views.png')
        layout=[('Исходные 6 → 4',Path('outputs/gear07a-review')/f'case{i}/views.png'),
                ('A',root/a/f'case{i}/views.png'),('B',root/b/f'case{i}/views.png')]
        size=353
        page=Image.new('RGB',(size*4+12,(size+33)*3),'#172021')
        draw=ImageDraw.Draw(page)
        font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
        for t,(label,file) in enumerate(layout):
            y=(size+33)*t
            draw.text((10,y+3),o['name']+'   /   '+label,fill='#ebd6ac',font=font)
            im=Image.open(file).convert('RGB')
            for j in range(4):
                x0,y0=j%2*1024,j//2*1024
                page.paste(im.crop((x0,y0,x0+1024,y0+1024)).resize((size-6,size-6),Image.Resampling.LANCZOS),(9+size*j,y+32))
        page.save(root/f'comparison-{i}.jpg',quality=96,subsampling=0)
    secure(root/'locked-inputs.json',inputs)
    secure(root/'blind-hashes.json',{p.name:sha(p) for p in (key,*root.glob('comparison-*.jpg'))})
    print('Seven verified pairs sealed')
if __name__=='__main__':run()
