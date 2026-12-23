"""Camera-matched comparisons. Only the four cardinal views are used for scoring."""
from roundtrip import root,old,here,read,sha,put,Image,first
import subprocess,sys,numpy as np
from PIL import ImageDraw,ImageFont
def compare(i):
    d=root/f'case{i}'
    a=old/d.name
    assert sha(d/'views.png')==read(d/'lock.json')['image']
    images=[]
    masks=[]
    for src in (a,d):
        assert sha(src/'model.glb')==read(src/'generation.json')['model']
        sheet=Image.open(src/'views.png')
        frames=[]
        mm=[]
        for j,k in enumerate('FLBR'):
            im=Image.open(src/(k+'.png'))
            x,y=j%2*1024,j//2*1024
            tile=Image.new('RGB',im.size)
            tile.paste(im,(0,0),im)
            assert tile.tobytes()==sheet.crop((x,y,x+1024,y+1024)).tobytes()
            frames.append(tile)
            mm.append(np.asarray(im.getchannel('A'))>127)
        images.append(frames)
        masks.append(mm)
    stats=[]
    for x,y in zip(*masks):
        stats.append(round(float((x&y).sum()/(x|y).sum()),4))
    put(d/'iou.json',stats)
    page=Image.new('RGB',(1280,644),'#877354')
    for r,frames in enumerate(images):
        for j,f in enumerate(frames):page.paste(f.resize((320,320),Image.Resampling.LANCZOS),(320*j,r*324))
    page.save(d/'pair.jpg',quality=97,subsampling=0)
    print(i,stats)
def seal():
    scores=read(here/'blind.json')
    assert len(scores)==7
    put(root/'blind.json',scores)
    put(root/'mapping.json',{str(i):read(root/f'case{i}/generation.json')['model'] for i in range(1,8)})
    put(root/'control-lock.json',dict(ratings=sha(root/'blind.json'),mapping=sha(root/'mapping.json'),sheets={str(i):sha(root/f'case{i}/views.png') for i in range(1,8)}))
    print(sha(root/'control-lock.json'))
if __name__=='__main__':
    for i in range(1,8):
        if (root/f'case{i}/lock.json').exists():compare(i)
    if 'seal' in sys.argv:seal()
