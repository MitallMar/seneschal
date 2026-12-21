"""Assemble the four renders, verify the control, seal the independent key."""
from pathlib import Path
import sys,hashlib,json
from PIL import Image
here=Path(__file__).resolve().parent
run=Path(sys.argv[1])
original=Path(sys.argv[2])/'reviewer_instruction_v05.md'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(original)=='818768109876f0500a63800dbbe50557312d298864fee5b98ebf9f5deadcbae3'
assert not (run/'lock.json').exists()
key=json.loads((here/'key.json').read_text(encoding='utf-8'))
img=Image.new('RGB',(2048,2048))
for i,slot in enumerate('FLBR'):
    with Image.open(run/(slot+'.png')) as frame:
        assert frame.size==(1024,1024) and frame.mode=='RGBA'
        alpha=frame.getchannel('A')
        assert (alpha.getpixel((512,512))>127)==key['center_ray_hit'][slot]
        img.paste(frame,(1024*(i%2),1024*(i//2)),alpha)
img.save(run/'views.png')
assert not Image.open(run/'views.png').info
img.resize((880,880),Image.Resampling.LANCZOS).save(run/'preview.png')
with (run/'v05.txt').open('xb') as f:
    f.write(original.read_bytes()+b'\n\n'+(here/'brief.txt').read_bytes())
seal={p.name:sha(p) for p in (here/'key.json',here/'brief.txt',original,run/'views.png',run/'v05.txt',run/'token.blend')}
(run/'lock.json').write_text(json.dumps(seal,indent=2),encoding='utf-8')
print('lock',sha(run/'lock.json'))
