"""Retrieve only public CC0 donor GLBs from Mesh2Motion. No file uploads."""
from pathlib import Path
import sys,hashlib,urllib.request,json,struct
REV='342da14956893dab0d2a4687588c2ce09f423e01'
REPO='Mesh2Motion/mesh2motion-app'
folder='static/assets/human/'
NAMES='climbup-1m-rm slide roll-rm sword-block walk-relaxed idle-shield slide-start slide-exit'.split()
def get(out):
    out.mkdir(exist_ok=True,parents=True)
    records={}
    lock=Path(__file__).with_name('donors.json')
    expected=json.loads(lock.read_text('utf8')) if lock.exists() else {}
    for key in ['skeleton.glb','model.glb']+['animations/'+k+'.glb' for k in NAMES]:
        path=out/Path(key).name
        url=f'https://raw.githubusercontent.com/{REPO}/{REV}/{folder}{key}'
        b=path.read_bytes() if path.exists() else urllib.request.urlopen(url,timeout=18).read()
        if b[:4]!=b'glTF' or len(b)!=struct.unpack_from('<I',b,8)[0]:raise ValueError(key)
        j=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
        assert all('uri' not in x for table in ('images','buffers') for x in j.get(table,[]))
        records[key]=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),url=url)
        if expected and expected[key]!=records[key]:raise ValueError('donor mismatch '+key)
        if not path.exists():path.write_bytes(b)
        print(path.name,len(b),len(j['nodes']),len(j.get('skins',[])),[a['name'] for a in j.get('animations',[])])
    (out/'donors.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':get(Path(sys.argv[1]))
