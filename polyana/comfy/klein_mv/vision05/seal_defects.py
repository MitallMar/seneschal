from pathlib import Path
import hashlib,json,sys
from PIL import Image,ImageChops
here=Path(__file__).resolve().parent
base,out,audit=map(Path,sys.argv[1:4])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(base/'lock.json')=='2cab5d8147a7875ca19406bfe04aa24eb3513b61e06c1a3fbedff7d4d0eaf82d'
seal=json.loads((base/'lock.json').read_text())
for p in (base/'views.png',base/'token.blend',base/'v05.txt',audit/'reviewer_instruction_v05.md',here/'brief.txt'):
    assert seal[p.name]==sha(p)
assert not (out/'lock.json').exists()
original=Image.open(base/'views.png')
img=Image.new('RGB',original.size)
for i,slot in enumerate('FLBR'):
    x,y=1024*(i%2),1024*(i//2)
    with Image.open((base if slot=='L' else out)/(slot+'.png')) as frame:
        assert frame.size==(1024,1024) and frame.mode=='RGBA'
        img.paste(frame,(x,y),frame.getchannel('A'))
    box=(x,y,x+1024,y+1024)
    assert bool(ImageChops.difference(original.crop(box),img.crop(box)).getbbox())==(slot!='L')
img.save(out/'views.png')
assert not Image.open(out/'views.png').info
img.resize((880,880),Image.Resampling.LANCZOS).save(out/'preview.png')
lock={p.name:sha(p) for p in (here/'defects.json',out/'views.png',base/'v05.txt',here/'render_defects.py')}
(out/'lock.json').write_text(json.dumps(lock,indent=2),encoding='utf8')
print('Seal',sha(out/'lock.json'),lock)
