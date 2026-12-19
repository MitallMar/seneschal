"""Read-only integrity and scale check for the four separate PNG views of each figure."""
from pathlib import Path
from PIL import Image
from PIL import ImageChops, ImageFilter
from hashlib import sha256
import sys
root=Path(__file__).parent/'PNG'
views=['01_front','02_nose_left','03_back','04_nose_right']
seen=set()
for nation in ['human','saive','orc','tull']:
    for sex in ['m','f']:
        folder=root/(nation+'_'+sex)
        if 'partial' in sys.argv and len(list(folder.glob('*.png')))<4:continue
        assert sorted(f.stem for f in folder.glob('*.png'))==views
        heights=[]
        sizes=set()
        for v in views:
            p=folder/(v+'.png')
            h=sha256(p.read_bytes()).hexdigest()
            assert h not in seen
            seen.add(h)
            with Image.open(p) as im:
                sizes.add(im.size)
                assert im.format=='PNG'
                a=im.convert('RGB')
                bg=a.crop((0,0,8,im.height)).resize((1,im.height),Image.Resampling.BOX).resize(a.size)
                r,g,b=ImageChops.difference(a,bg).split()
                mask=ImageChops.lighter(r,ImageChops.lighter(g,b)).point(lambda c:255 if c>39 else 0)
                x,y,x2,y2=mask.filter(ImageFilter.MinFilter(5)).getbbox()
                assert min(y,x,im.height-y2,im.width-x2)>=7,(p,x,x2,y,y2)
                heights.append((y-2,y2+2,y2-y+4))
        assert len(sizes)==1,(folder,sizes)
        hh=[int(h[-1]) for h in heights]
        print(folder.name,sizes,'heights',hh,'spread %.2f%%'%((max(hh)/min(hh)-1)*100))
print('Unique PNG',len(seen))
