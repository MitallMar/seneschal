"""Freeze the local key before making individual packets. No inference."""
from pathlib import Path
import hashlib, json, os, re, sys
from PIL import Image, ImageChops

here=Path(__file__).resolve().parent
images=Path(os.environ['LOCALAPPDATA'])/'Comfy-Desktop/ComfyUI-Shared/output/Seneschal'
slots='FLBR'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def items(path):
    seq=read(path)
    if len(seq)!=5 or len({o['id'] for o in seq})!=5:
        raise ValueError('five unique IDs required')
    for row in seq:
        if not re.fullmatch('[a-z]{2,18}',row['id']) or len(row['criteria'])!=3:
            raise ValueError('invalid id or criteria')
        for field in [row['name'],row['prompt'],row['mv'],row['source'],*row['criteria']]:
            if not isinstance(field,str) or not field.strip() or len(field)>1800:
                raise ValueError('invalid artist text')
    return seq

def freeze(run, dest, brief=None):
    brief=brief or here/'brief.txt'
    seq=items(run/'items.json')
    control=read(run/'control.json')
    if run.name=='ustye-five01':
        assert sha(run/'control.json')=='58ac7eff1d0e35565a7267b4736ac4fd2dcb2fef3adf3f6c879b687b4fbe9dcb'
        assert read(here.parent/'five/control.json')==control
    assert set(control)=={o['id'] for o in seq}
    for v in control.values():
        if run.name=='ustye-five01':
            assert re.fullmatch('[PX]{4}',v[0]) and v[1].strip()
        else:
            assert re.fullmatch('[PX]{4}',v['grade']) and len(v['why'])==4
    lock={'key':sha(run/'control.json'),'items':sha(run/'items.json'),'brief':sha(brief),'images':{}}
    if run.name=='gearblind01':
        assert sha(run/'locked.json')=='0f7297146ef85824b11e8fc46c73584ff42177f360d8e3f6123cd29dd635c462'
        original=read(run/'locked.json')
        assert original['key']==lock['key']
        assert read(here.parent/'exam/items.json')==seq
    elif run.name=='ustye-five01':
        assert read(here.parent/'five/items.json')==seq
    else:
        assert read(here/'items.json')==seq
    for obj in seq:
        k=obj['id']
        folder=images/(run.name+'_'+k)/'turn'
        sheet=Image.open(folder/'Sheet_00001_.png').convert('RGB')
        assert sheet.size==(2048,2048)
        views={}
        for i,s in enumerate(slots):
            path=folder/f'View_{i+1:05}_.png'
            x,y=i%2*1024,i//2*1024
            pic=Image.open(path).convert('RGB')
            assert pic.size==(1024,1024)
            assert not ImageChops.difference(pic,sheet.crop((x,y,x+1024,y+1024))).getbbox()
            views[s]=sha(path)
        lock['images'][k]=views
    if run.name=='gearblind01':
        assert lock['images']==original['images']
    dest.mkdir(parents=True,exist_ok=True)
    file=dest/'locked.json'
    if file.exists():
        assert read(file)==lock, 'changed inputs'
    else:
        file.write_text(json.dumps(lock,indent=2),encoding='utf-8')
    print('Control lock',sha(file))
    for i,obj in enumerate(seq,1):
        key=obj['id']
        path=dest/f'case{i}'
        path.mkdir(exist_ok=True)
        sheet=Image.open(images/(run.name+'_'+key)/'turn/Sheet_00001_.png').convert('RGB')
        out=path/'views.png'
        if not out.exists():
            sheet.info.clear()
            sheet.save(out)
        with Image.open(out) as check:
            assert not check.info and check.tobytes()==sheet.tobytes() and out.stat().st_size<=10485760
        prompt=brief.read_text(encoding='utf-8')+'\n'+obj['name']+'\n'+'\n'.join(obj['criteria'])
        task=path/'task.txt'
        if not task.exists():
            task.write_text(prompt,encoding='utf-8')
        assert task.read_text(encoding='utf-8')==prompt
        print(i,key,out.stat().st_size)

if __name__=='__main__':
    if sys.argv[1]=='validate':
        print([obj['id'] for obj in items(Path(sys.argv[2]))])
    else:
        freeze(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]) if len(sys.argv)>3 else None)
