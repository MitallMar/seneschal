"""Create three native Godot import sets and one shared copy of the exact glTF surfaces."""
import json,shutil,hashlib,sys
from pathlib import Path
src=Path(__file__).parent
yard=Path(sys.argv[1]);out=Path(sys.argv[2]);bench=out/'bench'
def sync(name):
    if (src/name).exists():shutil.copyfile(src/name,bench/name)
for name in ['project.godot','quarter.gd','quarter.tscn','export_presets.cfg']:sync(name)
geo=bench/'geo';geo.mkdir(parents=True,exist_ok=True)
registry={};case={};normal=set();maps=set()
for k in ['forge','inn','scales']:
    base=yard/'shared'
    g=json.loads((base/(k+'.gltf')).read_text('utf8'))
    assert g['buffers'][0]['uri']==k+'.bin'
    shutil.copyfile(base/(k+'.bin'),geo/(k+'.bin'))
    case[k]={m['name']:[a['material'] for a in m['primitives']] for m in g['meshes']}
    for i,mat in enumerate(g['materials']):
        p=mat['pbrMetallicRoughness']
        d={}
        for obj,key,key2 in [(p,'baseColorTexture','base'),(p,'metallicRoughnessTexture','orm'),(mat,'normalTexture','normal')]:
            if key not in obj:continue
            val=obj.pop(key)
            file=Path(g['images'][g['textures'][val['index']]['source']]['uri']).name
            if key2=='normal':
                normal.add(file);d['strength']=val.get('scale',1.)
            maps.add(file);d[key2]=file
        name=mat['name']
        if name in registry:assert d==registry[name]['maps'] and mat==registry[name]['mat']
        else:registry[name]={'id':'Map%02d'%len(registry),'maps':d,'mat':dict(mat)}
        mat['name']=registry[name]['id']
    for typ in ['textures','images','samplers']:g.pop(typ,None)
    (geo/(k+'.gltf')).write_text(json.dumps(g,ensure_ascii=False),'utf8')
assert len(maps)==41 and len(normal)==14
(bench/'bindings.json').write_text(json.dumps({row['id']:row['maps'] for row in registry.values()},indent=2),'utf8')
def setup(p,mode,hm=False,nm=False):
    p.parent.mkdir(parents=True,exist_ok=True)
    t=f'''[remap]
importer="texture"
type="CompressedTexture2D"

[deps]
source_file="res://{p.relative_to(bench).as_posix()}"

[params]
compress/mode={mode}
compress/high_quality={"true" if hm else "false"}
compress/high_quality_mode=0
compress/normal_map={1 if nm else 2}
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
roughness/mode=1
process/fix_alpha_border=false
detect_3d/compress_to=0
'''
    if not Path(str(p)+'.import').exists():Path(str(p)+'.import').write_text(t,'utf8')
hashes={}
for name in sorted(maps):
    source=yard/'shared'/'maps'/name
    hashes[name]=hashlib.sha256(source.read_bytes()).hexdigest()
    for profile in ['raw','bc','hq']:
        p=bench/profile/name
        setup(p,3 if profile=='raw' else 2,profile=='hq',name in normal)
        shutil.copyfile(source,p)
        assert hashes[name]==hashlib.sha256(p.read_bytes()).hexdigest()
(bench/'hashes.json').write_text(json.dumps(hashes),'utf8')
for name in ['mud.jpg','walker.glb']:
    p=geo/name
    if name.endswith('.jpg'):setup(p,2)
    shutil.copyfile(yard/'source'/name,p)
print('Verified',len(hashes),'maps in three profiles;',len(registry),'surface materials')
