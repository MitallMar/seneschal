"""Visible screen coverage. Only the axe changes between unshaded controls."""
from pathlib import Path
import sys,json
from PIL import Image,ImageChops
def measure(root):
    data={}
    for p in sorted(root.glob('mask_*_white.png')):
        q=p.with_name(p.name.replace('_white','_black'))
        diff=ImageChops.difference(Image.open(p).convert('RGB'),Image.open(q).convert('RGB')).convert('L')
        mask=diff.point(lambda v:255 if v>50 else 0)
        x,y,a,b=mask.getbbox()
        assert 0<x<a<256 and 0<y<b<220
        key=p.name[5:-10]
        data[key]=dict(width=a-x,height=b-y,pixels=mask.histogram()[255],peak=diff.getextrema()[1])
        assert data[key]['peak']>=128
    assert len(data)==18
    return data
if __name__=='__main__':
    data=measure(Path(sys.argv[1]))
    for k,v in data.items():print(k,v['width'],v['height'],v['pixels'])
    Path(sys.argv[2]).write_text(json.dumps(data,indent=2),encoding='utf-8')
