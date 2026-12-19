"""Package the verified Tripo 03 base set from disk. No network calls."""
import hashlib,sys,zipfile,json,struct
from pathlib import Path
from PIL import Image
base=Path(sys.argv[1]).resolve()
names=['human_m','human_f','saive_m','saive_f','orc_m','orc_f','tull_m','tull_f']
sources=[]
outputs=[]
rows=[]
def checksum(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for name in names:
    key=name+'_p2'
    a=base/'Models'/(key+'.fbx')
    b=base/'GLB'/(key+'.glb')
    with a.open('rb') as f:assert f.read(18)==b'Kaydara FBX Binary'
    with b.open('rb') as f:
        magic,version,length,jlen,jkind=struct.unpack('<4sIIII',f.read(20))
        assert magic==b'glTF' and version==2 and length==b.stat().st_size
        gltf=json.loads(f.read(jlen))
    assert not gltf.get('skins')
    assert all(im.get('bufferView') is not None and not im.get('uri') for im in gltf['images'])
    assert all('uri' not in b for b in gltf['buffers'])
    for k in ('front','back','side','portrait','soft','detail','pair','hand_a','hand_b','clay'):
        frame=base/'Frames'/(key+'_'+k+'.png')
        with Image.open(frame) as im: im.verify()
    raw=json.loads((base/'Reports'/(key+'.json')).read_text(encoding="utf-8"))
    sections=json.loads((base/'Reports'/(key+'_sections.json')).read_text(encoding="utf-8"))
    edges=json.loads((base/'Reports'/(key+'_edges.json')).read_text(encoding="utf-8"))
    assert raw['glb']['uv'] and all(len(v)>=3 for v in raw['glb']['channels'])
    assert all(i[1]==[4096,4096] for i in raw['images'])
    data=[sum(o[k] for o in raw['parts']) for k in ('quads','faces','triangles','open_edges','multi_edges','degenerate')]
    r=[name,*data,sum(len(o['components']) for o in edges),*[(sum(len(i['small'])==5 and not i['large'] and not i['open'] for i in s['rows'])) for s in sections]]
    rows.append(r);sources.append(a);outputs.append(b)
    print(' '.join(map(str,r)))
assert len({checksum(p) for p in sources+outputs})==16
for p in ('row_front.png','row_back.png'):
    with Image.open(base/'Frames'/p) as im:im.verify()
for label,files in [('FBX',sources),('GLB',outputs)]:
    z=base/f'Bodies_P2_{label}.zip'
    if not z.exists():
        with zipfile.ZipFile(z,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as ar:
            for src in files:ar.write(src,arcname=src.name)
    with zipfile.ZipFile(z) as ar:
        assert len(ar.namelist())==len(files)==8
        for src in files:assert ar.read(src.name)==src.read_bytes()
    print('ZIP_OK',z.name,z.stat().st_size)
allfiles=[base/'Bodies_P2.blend']+sources+outputs+sorted((base/'Frames').glob('*.png'))+sorted(base.glob('Bodies_P2_*.zip'))
(base/'SHA256SUMS.txt').write_text(''.join(f'{checksum(p)}  {p.relative_to(base).as_posix()}\n' for p in allfiles),encoding='utf-8')
header=['name','quads','fbx_faces','triangles','boundary_edges','multi_edges','zero_faces','components','five_loops_a','five_loops_b']
(base/'Reports'/'counts.csv').write_text(''.join(','.join(map(str,row))+'\n' for row in [header,*rows]),encoding='utf-8')
print('COMPLETE',len(rows))
