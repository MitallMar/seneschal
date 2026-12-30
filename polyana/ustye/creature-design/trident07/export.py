"""Write a fully embedded glTF 2.0 skin. No external files or application drivers."""
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
import sys,hashlib,struct,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import rig,body
from forge.gltf import GLB

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def dump(file,book):
    with file.open('x',encoding='utf8') as fp:
        json.dump(book,fp,ensure_ascii=False,indent=2)

def quats(rot):
    q=Rotation.from_matrix(rot).as_quat()
    if q.ndim>1:
        q[1:]*=np.where((q[1:]*q[:-1]).sum(1)<0,-1.,1.).cumprod()[:,None]
    return q

def export(root,out):
    src=root/'source'
    r=rig.Rig(src)
    parts=body.assembly(src,r)
    out.mkdir(exist_ok=False)
    source=src/'Mirror.glb'
    assert sha(source)==body.case.PIN
    with source.open('rb') as fp:
        n=struct.unpack('<4sIII4s',fp.read(20))[3]
        orig=json.loads(fp.read(n))
        fp.read(8);raw=fp.read()
    buf=bytearray()
    nodes=[]
    gl=dict(asset=dict(version='2.0',generator='M4 Trident07'),scene=0,
        scenes=[dict(nodes=[0],name='Trident07')],nodes=nodes,meshes=[],animations=[],bufferViews=[],accessors=[])
    def view(data):
        j=len(gl['bufferViews'])
        gl['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=len(data)))
        buf.extend(data);buf.extend(bytes(-len(buf)%4))
        return j
    def add(data,ty,dt='<f4',bounds=False):
        a=np.ascontiguousarray(data,dtype=dt)
        assert np.isfinite(a).all()
        desc=dict(bufferView=view(a.tobytes()),componentType={'<u2':5123,'<u4':5125,'<f4':5126}[dt],count=len(a),type=ty)
        if bounds:
            desc.update(min=np.min(a,axis=0).reshape(-1).tolist(),max=np.max(a,axis=0).reshape(-1).tolist())
        gl['accessors'].append(desc)
        return len(gl['accessors'])-1
    for key in ['images','materials','samplers','textures']:
        if key in orig:gl[key]=orig[key]
    for img in gl['images']:
        v=orig['bufferViews'][img['bufferView']]
        j=v.get('byteOffset',0)
        img['bufferView']=view(raw[j:j+v['byteLength']])
    origmat=gl['materials'][0];origmat['name']='Blue carapace'
    origmat['pbrMetallicRoughness'].update(metallicFactor=.42,roughnessFactor=.91)
    tex=len(gl['textures'])
    gl['textures'].append(dict(source=len(gl['images'])))
    gl['images'].append(dict(name='Veins',mimeType='image/png',bufferView=view((src/'Amber.png').read_bytes())))
    gl['materials'].extend([
        dict(name='Flexures',pbrMetallicRoughness=dict(metallicFactor=.035,roughnessFactor=.62)),
        dict(name='Amber',alphaMode='BLEND',emissiveFactor=[.17,.142,.082],emissiveTexture=dict(index=tex),
             pbrMetallicRoughness=dict(baseColorFactor=[1.,1.,1.,.92],metallicFactor=.035,roughnessFactor=.52,baseColorTexture=dict(index=tex)))])
    for i,tag in enumerate(r.names):
        node=dict(name=tag,extras=dict(label=tag,family=r.kind[i],tip=(r.tip[i]/1000).tolist()),translation=(r.local[i,:3,3]/1000).tolist(),
                  rotation=quats(r.local[i,:3,:3]).tolist())
        kids=np.where(r.parent==i)[0].tolist()
        if kids:node['children']=kids
        nodes.append(node)
    bind=r.bind.copy()
    bind[:,:3,3]/=1000
    gl['skins']=[dict(name='Trident',skeleton=0,joints=list(range(len(r.names))),
        inverseBindMatrices=add(bind.transpose(0,2,1),'MAT4'))]
    book=dict(sources={name:sha(src/name) for name in ['Mirror.glb','Case.npz','Skin.npz','Amber.png','fan.json','stations.bin']},
        joints=r.names,parents=r.parent.tolist(),groups=r.kind,heads=r.p.tolist(),tips=r.tip.tolist(),clips=rig.CLIPS,parts={})
    for s in parts:
        assert np.min(s.color)>=0 and np.max(s.color)<=1.+1.e-6
        assert np.max(abs(np.linalg.norm(s.n,axis=1)-1.))<1.e-5
        a=dict(POSITION=add(s.pos/1000,'VEC3',bounds=True),NORMAL=add(s.n,'VEC3'),
             COLOR_0=add(s.color,'VEC3'),JOINTS_0=add(s.j,'VEC4','<u2'),WEIGHTS_0=add(s.w,'VEC4'))
        if s.uv is not None:a.update(TEXCOORD_0=add(s.uv,'VEC2'))
        if s.tangent is not None:a.update(TANGENT=add(s.tangent,'VEC4'))
        gl['scenes'][0]['nodes'].append(len(nodes))
        nodes.append(dict(name=s.tag,extras=dict(label=s.tag),mesh=len(gl['meshes']),skin=0))
        gl['meshes'].append(dict(name=s.tag,primitives=[dict(attributes=a,indices=add(s.tri.ravel(),'SCALAR','<u4'),material=s.mat)]))
        book['parts'][s.tag]=[len(s.pos),len(s.tri)]
    for name,length in rig.CLIPS.items():
        local=r.keys(name)
        times=add(np.arange(length+1)/rig.RATE,'SCALAR',bounds=True)
        end=add(np.array([0.,length/rig.RATE]),'SCALAR',bounds=True)
        anim=dict(name=name,channels=[],samplers=[])
        for i in range(len(r.names)):
            q=quats(local[:,i,:3,:3]);tr=local[:,i,:3,3]/1000
            for target,a in [('translation',tr),('rotation',q),('scale',np.ones_like(tr))]:
                const=np.ptp(a,axis=0).max()<1.e-10
                ac=add(a[[0,-1]] if const else a,'VEC4' if target=='rotation' else 'VEC3')
                anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=i,path=target)))
                anim['samplers'].append(dict(input=end if const else times,output=ac,interpolation='LINEAR'))
        gl['animations'].append(anim)
    gl['buffers']=[dict(byteLength=len(buf))]
    file=out/'Trident07.glb'
    GLB.save(None,file,doc=gl,binary=buf)
    g=GLB(file);p,j,w,f=g.geometry()
    assert g.names==r.names and np.max(abs(g.forward()@g.bind-np.eye(4)))<1.e-5
    book.update(sha=sha(file),vertices=len(p),triangles=len(f),bones=len(r.names))
    dump(out/'model.json',book)
    print(file.name,book['sha'][:12],len(g.names),len(parts),len(p),len(f),file.stat().st_size)

if __name__=='__main__':export(Path(sys.argv[1]),Path(sys.argv[2]))
