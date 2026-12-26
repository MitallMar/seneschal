"""Rebuild drafts through the real constructor. Match grip buffers and check the new fittings."""
from pathlib import Path
import sys,json,runpy,shutil,hashlib,struct
root,folder=map(Path,sys.argv[1:])
src=root/'source'
sys.path.insert(0,str(src))
import forge,make

def buffers(path):
    data=path.read_bytes()
    n=struct.unpack_from('<I',data,12)[0]
    doc=json.loads(data[20:20+n])
    buf=data[n+28:]
    result={}
    for node in doc['nodes']:
        m=doc['meshes'][node['mesh']]
        p=m['primitives'][0]
        acc=doc['accessors'][p['attributes']['POSITION']]
        vb=doc['bufferViews'][acc['bufferView']]
        off=vb.get('byteOffset',0)+acc.get('byteOffset',0)
        assert acc['type']=='VEC3' and acc['componentType']==5126 and vb.get('byteStride',12)==12
        xyz=buf[off:off+acc['count']*12]
        transform={k:v for k,v in node.items() if k in ('rotation','scale','translation','matrix')}
        result[node['name']]=hashlib.sha256(xyz+json.dumps(transform).encode()).hexdigest()
    return result

def compare(a,b):
    assert set(a)==set(b)
    changed=sorted(k for k in a if a[k]!=b[k])
    assert not {'Hide_grip','Wrap_seam','Iron_stopup','Iron_stopdown','Hide_stopup','Hide_stopdown'}&set(changed)
    assert 'Edge_hone' in changed and 'Wood_haft' in changed
    return changed

folder.mkdir(parents=True,exist_ok=False)
shutil.copytree(root/'figure',folder/'figure')
panel=runpy.run_path(str(src/'constructor.pyw'))
changes={}
for row in panel['choices']:
    slug=row['slug']
    r=forge.recipe(slug,[f'{k}={v}' for k,v in forge.family['examples'][slug].items()])
    out=folder/slug
    panel['draft'](row,r,out)
    assert len(json.loads((out/'draft.json').read_text())['files'])==12
    shutil.copytree(out/'items',folder/'items'/slug)
    for name in ('raw','raw_lod'):
        file=name+'.glb'
        a=buffers(root/'items'/slug/file)
        b=buffers(out/'items'/file)
        changes[slug+'/'+name]=compare(a,b)
        assert a['Hide_grip']==b['Hide_grip']
        try:compare(a,dict(b,Hide_grip='wrong'))
        except AssertionError:pass
        else:raise AssertionError('Changed grip not rejected')
        print(slug,name,len(changes[slug+'/'+name]),'of',len(a),flush=True)
(folder/'delta.json').write_text(json.dumps(changes,indent=2))
make.run_blender('validate.py',[folder,folder/'fit.json',*forge.family['items']],folder/'fit.log',required='ASSEMBLY_OK 12')
print('DRAFTS_OK')
