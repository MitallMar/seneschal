"""Rebuild the local, grade-free input from the frozen review sheets."""
from pathlib import Path
import os,hashlib,json,sys,zipfile
from PIL import Image,ImageChops

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def prepare(work):
    source=Path(os.environ['LOCALAPPDATA'])/'Comfy-Desktop/ComfyUI-Shared/output/Seneschal'
    base=Path('outputs')
    sets=[('ustye-five01','vision-skill03/base'),('gearblind01','gearblind02-packets/old'),('gearblind02','gearblind02-packets/new')]
    manifest={}
    files={}
    for batch,packet in sets:
        lock=json.loads((base/packet/'locked.json').read_text(encoding='utf8'))
        items=base/batch/'items.json'
        assert digest(items)==lock['items']
        for i,obj in enumerate(json.loads(items.read_text(encoding='utf-8-sig')),1):
            key=obj['id']
            assert key.isalpha() and key.isascii() and key not in manifest
            sheet=base/packet/f'case{i}/views.png'
            im=Image.open(sheet)
            assert im.mode=='RGB' and im.size==(2048,2048) and not im.info
            for j,s in enumerate('FLBR'):
                p=source/(batch+'_'+key)/'turn'/f'View_{j+1:05}_.png'
                assert digest(p)==lock['images'][key][s]
                x,y=1024*(j%2),1024*(j//2)
                assert not ImageChops.difference(Image.open(p).convert('RGB'),im.crop((x,y,x+1024,y+1024))).getbbox()
            manifest[key]={'batch':batch,'name':obj['name'],'sha256':digest(sheet)}
            files[key]=sheet
    assert len(files)==15
    work.mkdir(parents=True,exist_ok=True)
    (work/'sheets').mkdir()
    with zipfile.ZipFile(work/'sheets.zip','x') as z:
        for key,p in files.items():
            data=p.read_bytes()
            (work/'sheets'/(key+'.png')).write_bytes(data)
            z.writestr(zipfile.ZipInfo('sheets/'+key+'.png'),data)
    with zipfile.ZipFile(work/'sheets.zip') as z:
        assert z.testzip() is None
        assert z.namelist()==['sheets/'+k+'.png' for k in files]
        for key,p in files.items():
            assert z.read('sheets/'+key+'.png')==p.read_bytes()
    (work/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(len(files),'sheets, 60 views verified. ZIP SHA-256',digest(work/'sheets.zip'))

if __name__=='__main__': prepare(Path(sys.argv[1]))
