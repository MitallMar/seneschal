"""One source glTF and two motion tracks; no mirrored motion on the inactive side."""
from pathlib import Path
import sys
import json
import struct
import hashlib
import numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parent))
import wing as w
from wing import Part,paint
import shell
from forge.gltf import GLB


def dump(path,d):
    with path.open('x',encoding='utf8') as fp:
        json.dump(d,fp,ensure_ascii=False,indent=2)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def norm(a):
    return a/np.maximum(np.linalg.norm(a,axis=1)[:,None],1e-14)


def exterior(obj,prefix,bone):
    raw=obj.to_mesh64()
    props=raw.vert_properties
    f=raw.tri_verts.astype(int)
    label=props[:,-1]>.5
    assert np.all(label[f][:,:1]==label[f])
    out=[]
    for keep in [True,False]:
        ids,inv=np.unique(f[label[f[:,0]]==keep],return_inverse=True)
        tri=inv.reshape(-1,3)
        v=props[ids].copy()
        xyz=v[:,:3]
        if keep:
            nn,tt=v[:,5:8],v[:,8:12]
            # Reflection reverses tangent handedness as well as X.
            mirrored=xyz[:,0]<-1.e-6
            nn[mirrored,0]*=-1
            tt[mirrored,0]*=-1
            tt[mirrored,3]*=-1
            nn=norm(nn)
            tt[:,:3]=norm(tt[:,:3]-nn*np.sum(nn*tt[:,:3],axis=1)[:,None])
            tt[:,3]=np.sign(tt[:,3])
            assert np.min(np.linalg.norm(nn,axis=1))>.99 and np.min(abs(tt[:,3]))>.9
            out.append(Part(prefix,xyz,tri,bone,v[:,12:15],nn,v[:,3:5],tt,0))
        else:
            # The winding is inherited from the boolean solid, including
            # inward surfaces. Smooth only inside the same material patch.
            n=np.zeros_like(xyz)
            a,b,c=xyz[tri].transpose(1,0,2)
            fn=np.cross(b-a,c-a)
            for column in tri.T:np.add.at(n,column,fn)
            x,y,z=xyz.T
            h=.46+.085*np.sin(x*.33-z*.045)+.085*np.cos(z*.13+x*.042)
            h*=.76+.24*np.clip(x/35,0,1)
            if prefix=='Deck':
                channel=np.cos((x-5+.025*z)*.177+.33*np.sin(.07*z))
                base=w.k.mix(paint('251d1f'),paint('594441'),h[:,None])
                tint=w.k.mix(base,paint('ad7743'),(.13*np.maximum(channel,0.)**4)[:,None])
                tint*=np.clip(.33+x[:,None]/55,.33,1)
            else:
                band=np.maximum(np.sin(z*.134+.017*y-.04*x),0)**5
                tint=w.k.mix(paint('281d21'),paint('905633'),(.5*h+.24*band)[:,None])
            out.append(Part(prefix+'Lining',xyz,tri,bone,tint,norm(n)))
    return out


def shell_parts(src,folder):
    complete,deck,lid=shell.skin(src)
    m=complete.to_mesh64()
    assert np.min(m.vert_properties[:,-1])>.99
    data=m.vert_properties
    mirror=data[:,0]<-1.e-6
    norm0=data[:,5:8].copy()
    norm0[mirror,0]*=-1
    tt=data[:,8:12].copy()
    tt[mirror,0]*=-1
    tt[mirror,3]*=-1
    attrs=dict(POSITION=data[:,:3]/1000,NORMAL=norm(norm0),TANGENT=tt,TEXCOORD_0=data[:,3:5],COLOR_0=data[:,12:15])
    from repair import write_glb
    write_glb(src,folder/'Mirror.glb',attrs,m.tri_verts)
    return exterior(deck,'Deck','Chest')+exterior(lid,'Lid','Cover.L')


def write(src,path,parts,book):
    with src.open('rb') as fp:
        n=struct.unpack('<4sIII4s',fp.read(20))[3]
        orig=json.loads(fp.read(n))
        fp.read(8);raw=fp.read()
    count=len(w.NAMES)
    nodes=[]
    for i,name in enumerate(w.NAMES):
        node=dict(name=name,translation=(w.OFF[i]/1000).tolist())
        kids=[k for k,parent in enumerate(w.PARENT) if parent==i]
        if kids:node['children']=kids
        nodes.append(node)
    doc=dict(asset=dict(version='2.0',generator='Trident04 / Single left wing'),scene=0,
             scenes=[dict(nodes=[0])],nodes=nodes,meshes=[],animations=[],bufferViews=[],accessors=[])
    buf=bytearray()
    def view(data):
        j=len(doc['bufferViews'])
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=len(data)))
        buf.extend(data)
        buf.extend(bytes(-len(buf)%4))
        return j
    for key in ['images','materials','samplers','textures']:
        if key in orig:doc[key]=orig[key]
    for img in doc['images']:
        v=orig['bufferViews'][img['bufferView']]
        j=v.get('byteOffset',0)
        img['bufferView']=view(raw[j:j+v['byteLength']])
    doc['materials'][0]['name']='Elytra'
    for name,r in [('Inner',.63),('Amber',.39)]:
        doc['materials'].append(dict(name=name,pbrMetallicRoughness=dict(metallicFactor=.03,roughnessFactor=r)))

    def add(data,ty,dt='<f4',bounds=False):
        a=np.ascontiguousarray(data,dtype=dt)
        assert np.isfinite(a).all()
        ac=dict(bufferView=view(a.tobytes()),componentType={'<u2':5123,'<u4':5125,'<f4':5126}[dt],count=len(a),type=ty)
        if bounds:
            ac.update(min=np.min(a,axis=0).reshape(-1).tolist(),max=np.max(a,axis=0).reshape(-1).tolist())
        doc['accessors'].append(ac)
        return len(doc['accessors'])-1
    bind=w.BIND.copy()
    bind[:,:3,3]/=1000
    doc['skins']=[dict(name='Trident',skeleton=0,joints=list(range(count)),
        inverseBindMatrices=add(bind.transpose(0,2,1),'MAT4'))]
    for part in parts:
        n=len(part.x)
        ids=np.zeros((n,4),int)
        ids[:,0]=part.j
        values=np.zeros((n,4))
        values[:,0]=1
        attr=dict(POSITION=add(part.x/1000,'VEC3',bounds=True),NORMAL=add(part.n,'VEC3'),
                  COLOR_0=add(part.color,'VEC3'),JOINTS_0=add(ids,'VEC4','<u2'),WEIGHTS_0=add(values,'VEC4'))
        if part.uv is not None:
            attr.update(TEXCOORD_0=add(part.uv,'VEC2'),TANGENT=add(part.tangent,'VEC4'))
        doc['scenes'][0]['nodes'].append(len(nodes))
        nodes.append(dict(name=part.name,skin=0,mesh=len(doc['meshes'])))
        doc['meshes'].append(dict(name=part.name,primitives=[dict(attributes=attr,
             indices=add(part.f.ravel(),'SCALAR','<u4'),material=part.mat)]))
        book['parts'][part.name]=[len(part.x),len(part.f)]
    for name in w.LENGTHS:
        t,rot=w.clip(name)
        times=add(t,'SCALAR',bounds=True)
        anim=dict(name=name,channels=[],samplers=[])
        for i in range(count):
            q=Rotation.from_matrix(rot[:,i]).as_quat()
            q[1:]*=np.where((q[1:]*q[:-1]).sum(1)<0,-1.,1.).cumprod()[:,None]
            tr=np.broadcast_to(w.OFF[i]/1000,(len(t),3))
            for target,a in [('translation',tr),('rotation',q),('scale',np.ones_like(tr))]:
                ac=add(a,'VEC4' if target=='rotation' else 'VEC3')
                anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=i,path=target)))
                anim['samplers'].append(dict(input=times,output=ac,interpolation='LINEAR'))
        doc['animations'].append(anim)
    doc['buffers']=[dict(byteLength=len(buf))]
    GLB.save(None,path,doc=doc,binary=buf)


def build(src,folder):
    folder.mkdir(exist_ok=False)
    parts=shell_parts(src,folder)+w.organs()
    file=folder/'Trident04.glb'
    book=dict(source=sha(src),parts={},joints=w.NAMES)
    write(src,file,parts,book)
    model=GLB(file)
    xyz,ids,weight,faces=model.geometry()
    assert model.names==w.NAMES and np.allclose(xyz,np.vstack([p.x for p in parts])/1000)
    assert np.all(weight[:,0]==1.) and np.array_equal(ids[:,0],np.concatenate([p.j for p in parts]))
    for tag in w.LENGTHS:
        t,rot=w.clip(tag)
        m=model.forward(tag,t)
        m[:,:,:3,3]*=1000
        err=np.max(abs(m-w.forward(rot)))
        print('read',tag,len(t),err)
        assert err<.001
    book.update(sha=sha(file),vertices=len(xyz),triangles=len(faces))
    dump(folder/'model.json',book)
    print('built',book['sha'][:12],book['vertices'],book['triangles'])


if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]))
