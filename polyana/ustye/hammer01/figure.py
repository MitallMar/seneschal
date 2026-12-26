"""Remove only the E02 mesh resources from the Gear26 fitting dummy. No re-export."""
import json,struct,math,hashlib,sys
from pathlib import Path
src=Path('C:/Polyana/Dolya/art/Gear26/scene')
def read(p):
    data=p.read_bytes()
    n=struct.unpack_from('<I',data,12)[0]
    return json.loads(data[20:20+n]),data[28+n:]
def build(source,file,digest):
    assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
    j,buf=read(source);assert not j.get('extensionsUsed')
    # Blender to glTF. Ry(-32) Rx(22) becomes Rz(+32) Rx(22).
    a=math.radians(16);b=math.radians(11)
    assert j['nodes'][1]['name']=='E02'
    j['nodes'][1]=dict(name='SOCKET',translation=[-.368,1.072,.306],
             rotation=[math.cos(a)*math.sin(b),math.sin(a)*math.sin(b),math.sin(a)*math.cos(b),math.cos(a)*math.cos(b)])
    def prune(table,items):
        ix=sorted(set(x[k] for x,k in items))
        j[table]=[j[table][i] for i in ix]
        for x,k in items:x[k]=ix.index(x[k])
    prune('meshes',[(n,'mesh') for n in j['nodes'] if 'mesh' in n])
    pr=[p for m in j['meshes'] for p in m['primitives']]
    prune('materials',[(p,'material') for p in pr])
    tex=[]
    for m in j['materials']:
        for block in (m,m.get('pbrMetallicRoughness',{})):
            for k,v in block.items():
                if k.endswith('Texture') and 'index' in v:tex.append((v,'index'))
    prune('textures',tex)
    prune('images',[(v,'source') for v in j['textures']])
    prune('samplers',[(v,'sampler') for v in j['textures'] if 'sampler' in v])
    prune('accessors',[(p,'indices') for p in pr]+[(p['attributes'],k) for p in pr for k in p['attributes']])
    prune('bufferViews',[(v,'bufferView') for v in j['accessors']+j['images']])
    body=bytearray()
    for v in j['bufferViews']:
        start=v.get('byteOffset',0);v['byteOffset']=len(body)
        body+=buf[start:start+v['byteLength']]
        body+=bytes(-len(body)%4)
    j['buffers']=[dict(byteLength=len(body))]
    head=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode()
    head+=b' '*(-len(head)%4)
    file.write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(head)+len(body)+28,len(head),b'JSON')+head+
                     struct.pack('<I4s',len(body),b'BIN\x00')+body)
    assert read(file)[0]==j
    print(file.name,len(j['meshes']),len(body),j['nodes'][1])
if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
    build(src/'team.glb',out/'near.glb','71e5b2d2d037868c1a26262280543cb80311e586179210a1e6428cdaac119b9d')
    build(src/'team_lod.glb',out/'far.glb','a86440a0a0bc47f6b6291dbd70bc271547dfe5832a7b317fba697c4fb1c5e75d')
