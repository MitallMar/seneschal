"""Recover a working E31 model from the public index and the indexed local art folder.
python -I -B -X utf8 restore.py DI-0097@v02 C:/Polyana/_work/Ustye/my-new-copy --rebuild
"""
from pathlib import Path
import argparse,sys,json,hashlib,zipfile,subprocess
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here.parent/'library'))
import library as lib, registry as reg
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def restore(ref,target,rebuild,art=reg.DEFAULT_ART):
    cards=reg.read_catalog()
    c,v=reg.resolve(cards,ref)
    if c['family']!='Молоты Устья':raise ValueError('Нужна карточка молота E31')
    slots={f['slot']:f for f in v['files']}
    lib.safe_copy(art,target,c,v,list(slots))
    def local(k):return target/slots[k]['path']
    for k in slots:assert sha(local(k))==slots[k]['sha256']
    recipe=json.loads(local('recipe').read_text(encoding='utf-8'))
    rev=v['rev'];slug=recipe['slug']
    root=local('code').parents[1]
    row=dict(slug=slug,title=recipe['title'],di=c['id'],alias=c['aliases'][0],rev=rev,tier=recipe['tier'],note=v['note'])
    (root/'catalog.json').write_text(json.dumps(dict(default=slug,items=[row]),ensure_ascii=False,indent=2),encoding='utf-8')
    with zipfile.ZipFile(local('code')) as bundle:
        for entry in bundle.infolist():
            name=entry.filename
            dest=(root/'source'/name).resolve()
            if not dest.is_relative_to((root/'source').resolve()) or dest.exists():raise ValueError(name)
            data=bundle.read(name)
            dest.parent.mkdir(exist_ok=True,parents=True);dest.write_bytes(data)
            # Refuse to execute replaced or unknown scripts.
            if rebuild and name.endswith(('.py','.pyw')):
                peer=(here/name).resolve()
                if not peer.is_relative_to(here) or peer.read_bytes().replace(b'\r\n',b'\n').rstrip(b'\n')!=data.rstrip(b'\n'):raise ValueError('Check source revision '+name)
    print(c['id']+'@'+rev,'slots',len(slots),'verified',flush=True)
    if not rebuild:return
    src=root/'source'
    params=json.loads((src/'family.json').read_text(encoding='utf-8'))['limits']
    args=[sys.executable,'-I','-B','-X','utf8',str(src/'make.py'),slug,str(target/'fresh')]
    for key in params:
        if key in recipe:args+=['--set',key+'='+str(recipe[key])]
    subprocess.run(args,cwd=target,check=True)
    same={}
    for k in ['sculta','sculta_lod','raw','raw_lod','glb','lod','special','special_lod','icon','icon_special','master']:
        same[k]=sha(target/'fresh'/local(k).name)==slots[k]['sha256']
    print('MATCH',same)
    if not same['icon'] or not same['icon_special']:
        from PIL import Image
        for k in ('icon','icon_special'):
            with Image.open(local(k)) as first, Image.open(target/'fresh'/local(k).name) as second:
                assert first.size==second.size and first.convert('RGBA').tobytes()==second.convert('RGBA').tobytes()
        print('RGBA IDENTICAL')
    (target/'roundtrip.json').write_text(json.dumps(same,indent=2),encoding='utf-8')
    assert all(same[k] for k in ('sculta','sculta_lod','raw','raw_lod','glb','lod','special','special_lod'))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('ref');p.add_argument('target',type=Path);p.add_argument('--rebuild',action='store_true')
    p.add_argument('--art',type=Path,default=reg.DEFAULT_ART)
    a=p.parse_args()
    restore(a.ref,a.target.resolve(),a.rebuild,a.art.resolve())
