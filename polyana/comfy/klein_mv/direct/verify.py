"""Reopen every gallery image and compare the four full-size views after each correction."""
import base64,io,sys,math
from pathlib import Path
from html.parser import HTMLParser
from PIL import Image,ImageChops,ImageStat
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pack import read,images,here,slots,freeze,sha

class Proof(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.links=set()
        self.count=0
        self.articles=0
    def handle_starttag(self,tag,attributes):
        a=dict(attributes)
        if 'id' in a:
            assert a['id'] not in self.ids
            self.ids.add(a['id'])
        if 'href' in a:
            assert a['href'].startswith('#')
            self.links.add(a['href'][1:])
        if tag=='article':
            self.articles+=1
        if tag=='img' and 'src' in a:
            header,payload=a['src'].split(',',1)
            assert header=='data:image/jpeg;base64' and a['alt']
            with Image.open(io.BytesIO(base64.b64decode(payload,validate=True))) as im:
                im.load()
                assert im.size==(1024,1024)
            self.count+=1

root=Path('outputs')
run=root/'gearblind02'
for series,folder in [('old','gearblind01'),('new','gearblind02')]:
    freeze(root/folder,root/'gearblind02-packets'/series)
assert read(here/'control.json')==read(run/'control.json')
reel=Image.open(root/'gearblind02-packets/new/case4/views.png').convert('RGB')
stored=Image.open(Path.home()/'.dsh/attachments/v1/objects/ea/eaa2ef0656c4e34c24cbfae855bc94476501d9a2f3cd6fcfba1c99330aa5dcec')
assert stored.format=='JPEG' and stored.size==reel.size==(2048,2048)
diff=ImageChops.difference(reel,stored.convert('RGB'))
for i,slot in enumerate(slots):
    x,y=i%2*1024,i//2*1024
    st=ImageStat.Stat(diff.crop((x,y,x+1024,y+1024)))
    psnr=10*math.log10(255**2/(sum(v*v for v in st.rms)/3))
    print('reel',slot,round(psnr,2),'dB')
    assert psnr>38 and max(st.mean)<2.3
def verify_edit(key,entry,series):
    answers=read(root/'gearblind02-packets'/series/'direct.json')
    assert entry['slot'] in slots and entry['prompt']==answers[key]['proposal']['prompt']
    assert entry['slot']==answers[key]['proposal']['slot']
    folder=images/(('gearfix02' if series=='old' else run.name)+'_'+key)
    original=images/(('gearblind01' if series=='old' else run.name)+'_'+key)
    assert sha(folder/'turn/Sheet_00001_.png')==sha(original/'turn/Sheet_00001_.png')
    a,b=[Image.open(folder/stage/'Sheet_00001_.png').convert('RGB') for stage in ['turn','fix']]
    assert a.size==b.size==(2048,2048)
    delta=ImageChops.difference(a,b)
    changed=[]
    for i,slot in enumerate(slots):
        x,y=i%2*1024,i//2*1024
        if delta.crop((x,y,x+1024,y+1024)).getbbox():
            changed.append(slot)
    assert changed==[entry['slot']]
total=0
for series,folder in [('old','gearfix02'),('new','gearblind02')]:
    plans=read(root/folder/'fix.json')
    assert plans==read(here/(series+'-fix.json'))
    for key,entry in plans.items():
        verify_edit(key,entry,series)
        total+=1
proof=Proof()
proof.feed((run/'review.html').read_text(encoding='utf-8'))
proof.close()
assert proof.articles==10 and proof.count==50+2*total and proof.links<=proof.ids
print(proof.articles,'items,',proof.count,'decoded images,',total,'isolated edits')
