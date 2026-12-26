"""Verify old/new geometry independently of material order. Share identical map bytes between glTF files."""
from pathlib import Path
import numpy as np,sys,json,struct,hashlib,copy,collections
from urllib.parse import quote
root=Path(sys.argv[1]);old=root.parent/'OldYard01';share=root/'shared';share.mkdir(exist_ok=True)
tex=share/'maps';tex.mkdir(exist_ok=True)
def load(f):
    b=f.read_bytes();assert b[:4]==b'glTF';size=struct.unpack_from('<I',b,12)[0]
    gltf=json.loads(b[20:20+size]);buf=b[28+size:]
    assert len(gltf['buffers'])==1 and len(buf)>=gltf['buffers'][0]['byteLength']
    return gltf,buf
def geometry(g,buf):
    def arr(i):
        d=g['accessors'][i];e=g['bufferViews'][d['bufferView']];n={'SCALAR':1,'VEC3':3,'VEC2':2,'VEC4':4}[d['type']]
        typ={5125:'<u4',5123:'<u2',5126:'<f4',5121:'u1'}[d['componentType']]
        assert 'byteStride' not in e
        return np.frombuffer(buf,dtype=typ,count=d['count']*n,offset=e.get('byteOffset',0)+d.get('byteOffset',0)).reshape(-1,n)
    out={}
    for node in g['nodes']:
        assert not any(t in node for t in ('translation','rotation','scale','matrix','children'))
        m=g['meshes'][node['mesh']]
        triangles=[]
        for p in m['primitives']:
            a=p['attributes']
            for slot in ('POSITION','NORMAL','TEXCOORD_0','COLOR_0'):assert np.isfinite(arr(a[slot])).all()
            xyz=arr(a['POSITION']);indices=arr(p['indices']).reshape(-1,3)
            assert np.max(indices)<len(xyz)
            triangles.append(xyz[indices].reshape(-1,9))
        x=np.concatenate(triangles);x[x==0]=0
        out[node['name']]=(len(x),hashlib.sha256(x[np.lexsort(x.T)].tobytes()).hexdigest())
    return out
report={};hashes={};total=0;total1=0
for f in sorted((root/'models').rglob('*.glb')):
    rel=f.relative_to(root);source=old/rel
    g,buf=load(f);o,ob=load(source)
    oldgeom=geometry(o,ob);current=geometry(g,buf)
    assert oldgeom==current,(rel,set(oldgeom.items())-set(current.items()))
    total+=f.stat().st_size;total1+=source.stat().st_size
    report[rel.as_posix()]={'triangles':sum(n for n,sha in current.values()),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'original':hashlib.sha256(source.read_bytes()).hexdigest(),'parts':current,'orm_materials':sum('metallicRoughnessTexture' in mat['pbrMetallicRoughness'] for mat in g['materials']),'bytes':f.stat().st_size}
    def view(i):
        v=g['bufferViews'][i];a=v.get('byteOffset',0)
        return buf[a:a+v['byteLength']]
    removed=set()
    for im in g['images']:
        idx=im.pop('bufferView');data=view(idx);removed.add(idx)
        sha=hashlib.sha256(data).hexdigest();ext={'image/jpeg':'.jpg','image/png':'.png'}[im['mimeType']]
        fn=hashes.setdefault(sha,im['name'].replace(' ','_')+'_'+sha[:10]+ext)
        (tex/fn).write_bytes(data)
        im['uri']='maps/'+quote(fn)
    remaining=[];payload=bytearray();ids={}
    for i,v in enumerate(g['bufferViews']):
        if i in removed:continue
        while len(payload)%4:payload.append(0)
        ids[i]=len(remaining);remaining.append({**v,'byteOffset':len(payload)});payload+=view(i)
    for ac in g['accessors']:
        ac['bufferView']=ids[ac['bufferView']]
    g['bufferViews']=remaining
    g['buffers'][0]={'byteLength':len(payload),'uri':f.stem+'.bin'}
    (share/(f.stem+'.bin')).write_bytes(payload)
    (share/(f.stem+'.gltf')).write_text(json.dumps(g,ensure_ascii=False,separators=(',',':')),'utf8')
    assert current==geometry(g,payload)
    print(f.stem,report[rel.as_posix()]['triangles'],report[rel.as_posix()]['orm_materials'])
assert len(report)==11
sz=sum(f.stat().st_size for f in share.rglob('*') if f.is_file())
print('BYTES',total1,total,sz,len(hashes))
(root/'work'/'geometry.json').write_text(json.dumps({'v01':total1,'v02':total,'shared':sz,'images':len(hashes),'models':report},ensure_ascii=False,indent=2),'utf8')
