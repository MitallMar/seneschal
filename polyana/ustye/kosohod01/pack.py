"""Rebuild only geometry and PBR in the approved animated container."""
from core import *
import sys,copy

def pack(work,root,maps,dst):
    key=root.name
    g,raw=decode(source(work,key))
    with np.load(root/'cage.npz') as data:m=dict(data)
    with np.load(root/'basis.npz') as data:m.update(dict(data))
    meta=read(root/'parts.json')
    names,parent=bones(g)
    assert names==meta['names'] and parent==meta['parent']
    old=copy.deepcopy(g)
    g.pop('extensionsUsed',None)
    g.update(bufferViews=[],accessors=[],images=[],textures=[])
    payload=bytearray()
    def block(content,kwargs=None):
        payload.extend(bytes(-len(payload)%4))
        v=dict(kwargs or {})
        v.update(buffer=0,byteOffset=len(payload),byteLength=len(content))
        g['bufferViews'].append(v)
        payload.extend(content)
        return len(g['bufferViews'])-1
    def add(x,ft,dt=5126,kind=34962,limits=False):
        x=np.ascontiguousarray(x,dtype=DT[dt]).reshape(-1,WIDTH[ft])
        assert np.isfinite(x).all()
        a=dict(bufferView=block(x.tobytes(),dict(target=kind)),componentType=dt,count=len(x),type=ft)
        if limits:a.update(min=x.min(0).tolist(),max=x.max(0).tolist())
        g['accessors'].append(a)
        return len(g['accessors'])-1
    remap={}
    def preserve(i):
        if i not in remap:
            a=copy.deepcopy(old['accessors'][i])
            v=old['bufferViews'][a['bufferView']]
            offset=v.get('byteOffset',0)
            a['bufferView']=block(raw[offset:offset+v['byteLength']],v)
            remap[i]=len(g['accessors'])
            g['accessors'].append(a)
        return remap[i]
    g['skins'][0]['inverseBindMatrices']=preserve(old['skins'][0]['inverseBindMatrices'])
    for a in g['animations']:
        for q in a['samplers']:
            for field in ('input','output'):q[field]=preserve(q[field])
    vs=m['f'].ravel()
    pos=m['v'][vs]@ROT.T*.001
    n=m['n'].reshape(-1,3)@ROT.T
    tan=m['t'].reshape(-1,3)@ROT.T
    uv=m['uv'].reshape(-1,2)*[1,-1]+[0,1]
    attrs=np.column_stack([pos,n,tan,-m['sign'].ravel(),uv,m['owner'][vs]]).astype('<f4')
    _,i,j=np.unique(attrs,axis=0,return_index=True,return_inverse=True)
    data=attrs[i]
    joints=np.zeros((len(data),4),np.uint8)
    joints[:,0]=data[:,12]
    weights=np.zeros_like(joints,dtype='<f4')
    weights[:,0]=1.
    streams=dict(POSITION=add(data[:,:3],'VEC3',limits=True),NORMAL=add(data[:,3:6],'VEC3'),
                 TANGENT=add(data[:,6:10],'VEC4'),TEXCOORD_0=add(data[:,10:12],'VEC2'),
                 JOINTS_0=add(joints,'VEC4',5121),WEIGHTS_0=add(weights,'VEC4'))
    prim=dict(attributes=streams,indices=add(j,'SCALAR',5123 if len(data)<65535 else 5125,34963),material=0)
    g['meshes'][0]['primitives']=[prim]
    for k in ['albedo','orm','normal']:
        f=maps/(k+'.png')
        g['textures'].append(dict(source=len(g['images'])))
        g['images'].append(dict(name=key+'_'+k,mimeType='image/png',bufferView=block(f.read_bytes())))
    g['materials']=[dict(name=key+'_Slate',doubleSided=False,
        pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1),
                                  metallicFactor=0.,roughnessFactor=1.),
        normalTexture=dict(index=2,scale=1.),occlusionTexture=dict(index=1,strength=.67))]
    g['asset']['generator']='Kosohod01 / Blender 5.2 / '+key
    g['buffers']=[dict(byteLength=len(payload))]
    payload.extend(bytes(-len(payload)%4))
    header=json.dumps(g,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
    header+=b' '*(-len(header)%4)
    dst.parent.mkdir(parents=True,exist_ok=True)
    with dst.open('xb') as f:
        f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(header)+len(payload),len(header),b'JSON'))
        f.write(header)
        f.write(struct.pack('<I4s',len(payload),b'BIN\0'))
        f.write(payload)
    g,b=decode(dst)
    for i,k in remap.items():
        assert buf(old,raw,i).tobytes()==buf(g,b,k).tobytes()
    assert g['nodes']==old['nodes']
    assert np.max(abs(norm(n)-1.))<1e-5 and np.max(abs((n*tan).sum(-1)))<.0002
    for i,k in enumerate(['albedo','orm','normal']):
        v=g['bufferViews'][g['images'][i]['bufferView']]
        assert (maps/(k+'.png')).read_bytes()==b[v['byteOffset']:v['byteOffset']+v['byteLength']]
    print(dst.name,len(data),'split vertices',len(remap),'preserved accessors',digest(dst)[:12])

if __name__=='__main__':
    work,base,target=map(Path,sys.argv[1:4])
    for key in sys.argv[6:]:
        for opt in sys.argv[5]:
            pack(work,base/key,base/key/sys.argv[4]/opt,target/(key+opt+'.glb'))
