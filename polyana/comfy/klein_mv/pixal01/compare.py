"""Mask arm labels for paired visual preference. Reveal the saved grades only after locking."""
import secrets,sys
from PIL import Image,ImageDraw,ImageFont
from run import root,read,sha,put,Path,here

def sources(i):
    c=f'case{i}'
    return dict(pixal=root/c/'views.png',base6=Path('outputs/gear07a-review')/c/'views.png',
        base4=Path('outputs/gear07beta/base4')/c/'views.png',beta4=Path('outputs/gear07beta/beta4')/c/'views.png')

def tile(im,j,n):
    x,y=j%2*1024,j//2*1024
    return im.crop((x,y,x+1024,y+1024)).resize((n,n),Image.Resampling.LANCZOS)

def board(i):
    paths=sources(i)
    d=root/f'case{i}'
    assert sha(paths['pixal'])==read(d/'lock.json')['image']
    p=d/'order.json'
    if not p.exists():put(p,secrets.SystemRandom().sample(list(paths),4))
    order=read(p)
    n=256
    page=Image.new('RGB',(n*4+32,n*4),'#212428')
    pen=ImageDraw.Draw(page)
    for r,key in enumerate(order):
        pen.text((6,r*n+105),'ABCD'[r],font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',22),fill='#e8cc8e')
        im=Image.open(paths[key]).convert('RGB')
        for j in range(4):page.paste(tile(im,j,n),(32+j*n,r*n))
    page.save(d/'pair.jpg',quality=96,subsampling=0)
    # Focus on handles and the blade-edge intersection with the guard.
    if i<=3:
        page=Image.new('RGB',(1056,540))
        for j in range(4):
            im=Image.open(d/('FLBR'[j]+'.png')).convert('RGBA')
            crop=im.crop((380,30,644,570))
            page.paste(crop,(264*j,0),crop)
        page.save(d/'detail.png')

def seal():
    scores=read(here/'blind.json')
    assert len(scores)==7
    mapping={}
    sheets={}
    for i,r in enumerate(scores,1):
        d=root/f'case{i}'
        assert len(r['grade'])==4 and set(r['grade'])<=set('PXU')
        assert r['best'] in 'ABCD'
        sheets[i]=sha(d/'views.png')
        assert sheets[i]==read(d/'lock.json')['image']
        mapping[str(i)]={key:[name,sha(sources(i)[name])] for key,name in zip('ABCD',read(d/'order.json'),strict=True)}
    put(root/'mapping.json',mapping)
    put(root/'blind.json',scores)
    put(root/'control-lock.json',dict(ratings=sha(root/'blind.json'),mapping=sha(root/'mapping.json'),sheets={str(k):v for k,v in sheets.items()}))
    print(sha(root/'control-lock.json'))
if __name__=='__main__':
    if sys.argv[1]=='seal':seal()
    else:
        for i in sys.argv[1:]:board(int(i))
