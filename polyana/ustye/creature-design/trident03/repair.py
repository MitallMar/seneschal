"""A local repair of a specific Pixal result. No synthesis or texture repainting."""
from pathlib import Path
import numpy as np
import cv2
import igl.copyleft.cgal as cgal
from scipy.spatial import cKDTree
from scipy import sparse
from scipy.sparse.linalg import spsolve
import hashlib
import json
import struct
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mesh import geometry,groups,measure

PIN='494f5465e8d18a9c66e98c2780118df27b1ab3acf9eed054cdeaa9bd6728bc72'


def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1.e-12)


def edge_loops(f):
    links=f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    _,indices,counts=np.unique(np.sort(links,axis=1),axis=0,return_index=True,return_counts=True)
    assert counts.max()==2
    border=links[indices[counts==1]]
    # Reverse the existing boundary for consistent patch orientation.
    nxt={b:a for a,b in border}
    assert len(nxt)==len(border)
    loops=[]
    while nxt:
        a=next(iter(nxt))
        v=[a]
        while True:
            x=nxt.pop(v[-1])
            if x==a:break
            v.append(x)
        loops.append(np.array(v))
    return loops


def disk(boundary):
    # Zip successively smaller rings, then solve a harmonic patch on the given rim.
    n=len(boundary)
    rings=10
    size=n
    prev=np.arange(n)
    faces=[]
    angles=np.linspace(0,2*np.pi,n,endpoint=False)
    uv=np.c_[np.cos(angles),np.sin(angles)]
    for k in range(1,rings):
        m=len(prev)
        cnt=round(n*(1-k/rings))
        cur=np.arange(size,size+cnt)
        size+=cnt
        a=np.linspace(0,2*np.pi,cnt,endpoint=False)
        uv=np.vstack([uv,(1-k/rings)*np.c_[np.cos(a),np.sin(a)]])
        i=j=0
        while i<m or j<cnt:
            if (i+1)*cnt<=(j+1)*m:
                faces.append([prev[i%m],prev[(i+1)%m],cur[j%cnt]])
                i+=1
            else:
                faces.append([prev[i%m],cur[(j+1)%cnt],cur[j%cnt]])
                j+=1
        prev=cur
    for a,b in zip(prev,np.roll(prev,-1)):
        faces.append([a,b,size])
    uv=np.vstack([uv,[0,0]])
    f=np.array(faces)
    m=sparse.csr_matrix((np.ones(f.size),(f.ravel(),np.roll(f,-1,axis=1).ravel())),shape=(size+1,)*2)
    m=m.maximum(m.T)
    A=sparse.diags(m.sum(1).A.ravel())-m
    inside=spsolve(A[n:,n:].tocsc(),m[n:,:n]@boundary)
    points=np.vstack([boundary,inside])
    normal=np.zeros_like(points)
    x,y,z=points[f].transpose(1,0,2)
    fn=np.cross(y-x,z-x)
    assert np.min(np.linalg.norm(fn,axis=1))>1.e-12
    for ids in f.T:
        np.add.at(normal,ids,fn)
    return points,f,unit(normal),uv


def write_glb(src,dst,attr,tri):
    with src.open('rb') as f:
        n=struct.unpack('<4sIII4s',f.read(20))[3]
        doc=json.loads(f.read(n))
        f.read(8)
        raw=f.read()
    old=doc['bufferViews']
    doc['bufferViews']=[]
    doc['accessors']=[]
    data=bytearray()
    def view(b):
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=len(b)))
        data.extend(b)
        data.extend(bytes(-len(data)%4))
        return len(doc['bufferViews'])-1
    for im in doc['images']:
        v=old[im['bufferView']]
        j=v.get('byteOffset',0)
        im['bufferView']=view(raw[j:j+v['byteLength']])
    def add(a,index=False):
        a=a.astype('<u4' if index else '<f4')
        acc=dict(bufferView=view(a.tobytes()),componentType=5125 if index else 5126,count=len(a),
                 type='SCALAR' if index else 'VEC'+str(a.shape[1]))
        if not index:
            acc.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        doc['accessors'].append(acc)
        return len(doc['accessors'])-1
    prim=doc['meshes'][0]['primitives'][0]
    prim.update(attributes={k:add(a) for k,a in attr.items()},indices=add(tri.ravel(),True))
    doc['asset']['generator']='Pixal3D / Trident03 local underside repair'
    doc['buffers']=[dict(byteLength=len(data))]
    js=json.dumps(doc,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    with dst.open('xb') as f:
        f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(data),len(js),b'JSON'))
        f.write(js)
        f.write(struct.pack('<I4s',len(data),b'BIN\0'))
        f.write(data)


def atlas(src):
    with src.open('rb') as f:
        n=struct.unpack('<4sIII4s',f.read(20))[3]
        doc=json.loads(f.read(n))
        f.read(8)
        raw=f.read()
    view=doc['bufferViews'][doc['images'][0]['bufferView']]
    off=view.get('byteOffset',0)
    return cv2.imdecode(np.frombuffer(raw[off:off+view['byteLength']],np.uint8),1)[:,:,::-1]


def soften(pos,idx):
    # Two pre-existing microscopic folds. Smooth only the affected one-rings.
    p,inv=np.unique(pos,axis=0,return_inverse=True)
    f=inv[idx]
    pair=cgal.remesh_self_intersections(p.astype(float),f,detect_only=True,cutoff=5000)[2]
    assert len(pair)==4
    dirty=np.unique(f[pair])
    fan=f[np.isin(f,dirty).any(1)]
    move=np.unique(fan)
    initial=p.copy()
    adj=sparse.csr_matrix((np.ones(f.size),(f.ravel(),np.roll(f,-1,axis=1).ravel())),shape=(len(p),len(p)))
    mat=adj[move]
    for _ in range(4):
        p[move]=.4*p[move]+.6*(mat@p/mat.sum(axis=1).A)
    assert not len(cgal.remesh_self_intersections(p.astype(float),f,detect_only=True,cutoff=5000)[2])
    return p[inv],len(move),float(np.max(np.linalg.norm(p-initial,axis=1)))


def graft_color(pos,tex,art,coords,rim,mid):
    # Interpolate colours along the welded rim, preserving all three atlas images.
    rgb=art[(tex[:,1]*2048).astype(int).clip(0,2047),(tex[:,0]*2048).astype(int).clip(0,2047)]
    dist,j=cKDTree(pos).query(rim,k=14)
    w=1/(.003+dist)**2
    colours=(rgb[j]*w[:,:,None]).sum(1)/w.sum(1,keepdims=True)
    radius=np.linalg.norm(coords,axis=1)
    x=np.arange(len(rim)+1)
    phase=(np.arctan2(coords[:,1],coords[:,0])%(2*np.pi))/(2*np.pi)*len(rim)
    sample=np.stack([np.interp(phase,x,np.r_[c,c[0]]) for c in colours.T],axis=1)
    shade=np.array([189.,103.,16.]) if abs(mid[0])<.03 else np.array([97.,46.,14.])
    a=(radius**2)[:,None]
    colour=sample*a+shade*(1-a)
    colour*=1+.04*np.sin(17*coords[:,:1]+5*coords[:,1:2])
    base=np.array([1887,268])
    anchor=art[base[1],base[0]].astype(float)
    return (base+.5+.35*coords)/2048,np.clip((colour/anchor)**2.2,0,1)


def repair(src,dst):
    assert hashlib.sha256(src.read_bytes()).hexdigest()==PIN
    p,t,attrs,inv,tf=geometry(src)
    x,y,z=p.T.astype(float)
    X=abs(x)
    _,idx,cnt=np.unique(np.sort(t,axis=1),axis=0,return_counts=True,return_inverse=True)
    unique=(cnt[idx]==1)
    assert (~unique).sum()==2
    # Limit the cut to the two connected inner toe roots. The neighbouring, outer
    # forelegs also touch this box: preserve their small intrusions.
    mask=(X>.098)&(X<.181)&(z>.177)&(z<.289)&(y<-.128)
    group=groups(p,t[mask[t].all(1)])
    unwanted=np.bincount(group)[group]>700
    assert unwanted.sum()==4954
    hooks=(X<.068)&(z>.165)&(z<.295)&(y < -.231+X*.20)
    keep=unique&~(unwanted|hooks)[t].any(1)
    loops=edge_loops(t[keep])
    assert sorted(map(len,loops))==[78,82,117]
    ids,remap=np.unique(tf[keep],return_inverse=True)
    new={k:a[ids] for k,a in attrs.items()}
    art=atlas(src)
    new['COLOR_0']=np.ones((len(ids),3),np.float32)
    tris=remap.reshape(-1,3)
    for rim in loops:
        pos,faces,norm,uv=disk(p[rim].astype(float))
        mid=p[rim].mean(0)
        uv,col=graft_color(attrs['POSITION'][ids],attrs['TEXCOORD_0'][ids],art,uv,p[rim],mid)
        tangent=unit(np.cross(norm,np.array([0.,0.,1.])))
        tris=np.vstack([tris,faces+len(new['POSITION'])])
        for k,a in dict(POSITION=pos,NORMAL=norm,TEXCOORD_0=uv,COLOR_0=col,TANGENT=np.c_[tangent,np.ones(len(norm))]).items():
            new[k]=np.vstack([new[k],a])
    new['POSITION'],moved,max_move=soften(new['POSITION'].astype(np.float32),tris)
    write_glb(src,dst,new,tris)
    info=measure(dst)
    info.update(source=PIN,preserved=int(keep.sum()),added=int(len(tris)-keep.sum()),removed=int((~keep).sum()))
    assert not any(info[k] for k in ['boundary_edges','edges_over_two','collapsed_edges'])
    assert len(info['components'])==1 and all(s['feet']==6 for s in info['sections'])
    q,f,att2,*_=geometry(dst)
    assert all(np.array_equal(a[ids],att2[k][:len(ids)]) for k,a in attrs.items() if k!='POSITION')
    assert not len(cgal.remesh_self_intersections(q.astype(float),f,detect_only=True,cutoff=5000)[2])
    info.update(moved=moved,max_move=max_move,crossings=0)
    assert len(edge_loops(f))==0
    return info


if __name__=='__main__':
    dst=Path(sys.argv[2])
    dst.mkdir(exist_ok=False)
    out=repair(Path(sys.argv[1]),dst/'Trident.glb')
    (dst/'mesh.json').write_text(json.dumps(out,indent=2))
    print({k:v for k,v in out.items() if k not in ('sections','attributes')})
