"""Curve the sting toward the mouthparts, starting along the actual terminal segment."""
from pathlib import Path
import copy,sys,json
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.integrate import cumulative_trapezoid
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trident10'))
from motion import GLB,A,dump,sha

PIN='266e9045c7176ccc5ca8aaad8e03e6185e4fa8fd00d4df9a93b33fa581c0a400'
def unit(v):
    return v/np.linalg.norm(v,axis=-1,keepdims=True)
def ease(v):
    t=np.clip(v,0.,1.)
    return t*t*(3.-2.*t)

def guide():
    # Measured longitudinal centres in the binding pose. Local 2D coordinates are
    # forward (+Z), up (+Y). S=0 is the mouth of the last chitinous ring.
    knots=np.array([[188,-103.7],[200,-106.5],[208,-108.3],[215,-109.9],
                    [222,-111.7],[230,-114.5],[238,-118.5],[245,-123.7],
                    [250,-129.],[254.6,-135.9],[257.55,-143.0],[259.55,-149.5],[261,-155.]])
    u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(knots,axis=0),axis=1))]
    u-=u[3]
    src=CubicSpline(u,knots)
    table=np.linspace(u[0],u[-1],4097)
    tree=cKDTree(src(table))
    def station(x):
        t=table[tree.query(x)[1]]
        for k in range(5):
            d=src(t)-x;dp=src(t,1)
            t-=np.sum(dp*d,axis=1)/np.sum(dp*dp+src(t,2)*d,axis=1)
        return t
    L=float(station(np.array([[259.526,-149.385]]))[0])
    angle=np.arctan2(*src(0,1)[::-1])
    s=np.linspace(0,L+3,2049)
    # Increase the turn gradually, so that the root is tangent and the tip faces
    # the mandibles even while hovering. Keep the original arc length.
    phase=np.maximum(s/L,0.)
    theta=angle+(np.deg2rad(34.)-angle)*phase**1.65
    dst=CubicSpline(s,src(0)+cumulative_trapezoid(np.stack([np.cos(theta),np.sin(theta)],1),s,axis=0,initial=0))
    def deform(v):
        x=v[:,0]
        plane=v[:,[2,1]]
        t=station(plane)
        a=unit(src(t,1));b=unit(dst(t,1))
        width=np.sum((plane-src(t))*a[:,::-1]*[-1.,1.],axis=1)
        scale=(1.-.84*ease((t/L-.06)/.99)**1.5)
        centre=dst(t)
        y=centre+b[:,::-1]*[-1.,1.]*(width*scale)[:,None]
        new=np.column_stack([x*scale,y[:,1],y[:,0]])
        return v+(new-v)*ease(t/6.)[:,None]
    return station,deform,L,angle

def build(source,out):
    original=source/'Trident14.glb'
    assert sha(original)==PIN
    g=GLB(original)
    book=json.loads((source/'model.json').read_text('utf8'))
    assert book['sha']==PIN
    doc=copy.deepcopy(g.doc);data=bytearray(g.bin)
    doc['asset']['generator']='M4 Trident15'
    doc['scenes'][0]['name']='Trident15'
    prim=doc['meshes'][0]['primitives'][0]
    attrs=prim['attributes']
    get=lambda k:g.array(attrs[k]).astype(float)
    p=get('POSITION')*1000
    j,w=get('JOINTS_0'),get('WEIGHTS_0')
    station,deform,L,angle=guide()
    end=(w*(j==7)).sum(1)>.25
    mask=end.copy()
    mask[end]=station(p[end][:,[2,1]])>0.
    assert np.min(p[mask,2])>209.
    u=p[mask]
    q=p.copy()
    q[mask]=deform(u)
    e=.0001
    D=np.stack([(deform(u+dv)-deform(u-dv))/(2*e) for dv in np.eye(3)*e],axis=2)
    assert np.min(np.linalg.det(D))>.001
    norm,tan=get('NORMAL'),get('TANGENT')
    norm[mask]=unit((np.linalg.inv(D).transpose(0,2,1)@norm[mask,:,None])[:,:,0])
    tan[mask,:3]=unit((D@tan[mask,:3,None])[:,:,0])
    assert np.max(abs(np.sum(norm*tan[:,:3],axis=1)))<.0001
    allowed=np.zeros(len(data),bool)
    def write(index,value,bounds=False):
        a=doc['accessors'][index]
        view=doc['bufferViews'][a['bufferView']]
        raw=value.astype('<f4')
        start=view['byteOffset']
        assert raw.nbytes==view['byteLength']
        if bounds:
            a['min']=raw.min(0).tolist();a['max']=raw.max(0).tolist()
        data[start:start+raw.nbytes]=raw.tobytes()
        allowed[start:start+raw.nbytes]=True
    for key,arr in [('POSITION',q*.001),('NORMAL',norm),('TANGENT',tan)]:
        write(attrs[key],arr,key=='POSITION')
    # Place the new lowest point on the old target. Shift only Root near impact.
    posed=A.skin_subset((q*.001).astype('f').astype(float)*1000,j.astype(int),w,A.frames(g,'Dive',[56/60.])[0])
    idx=int(posed[:,1].argmin())
    assert mask[idx] and w[idx,0]==1
    delta=np.array(book['target'])-posed[idx]
    m=g.clips['Dive']
    s=m['samplers'][next(c['sampler'] for c in m['channels'] if c['target']==dict(node=0,path='translation'))]
    track=g.array(s['output']).copy()
    phase=np.arange(129)
    track+=(ease((phase-32)/20)-ease((phase-59)/21))[:,None]*delta*.001
    write(s['output'],track)
    out.mkdir()
    dest=out/'Trident15.glb'
    g.save(dest,doc=doc,binary=data)
    h=GLB(dest)
    xyz,ji,wt,f=h.geometry()
    nb=sum(book['parts'][k][0] for k in ('Body','BodyInside'))
    _,inv=np.unique(xyz[:nb],axis=0,return_inverse=True)
    book.update(sha=sha(dest),source=PIN,stem='Trident15',point=int(inv[idx]),rawTip=idx)
    dump(out/'model.json',book)
    for k in ['nodes','skins','animations','images','materials','meshes','textures','samplers']:assert g.doc[k]==h.doc[k]
    for k in ['POSITION','NORMAL','TANGENT']:
        assert np.array_equal(g.array(attrs[k])[~mask],h.array(attrs[k])[~mask])
    assert np.array_equal(np.frombuffer(g.bin,'u1')[~allowed],np.frombuffer(h.bin,'u1')[~allowed])
    report=dict(sha=book['sha'],length=L,baseAngle=float(np.rad2deg(angle)),active=int(mask.sum()),rawTip=idx,
                oldTip=p[25099].tolist(),newTip=q[idx].tolist(),offset=delta.tolist(),minDet=float(np.linalg.det(D).min()))
    print(report,flush=True)
    dump(out/'shape.json',report)
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
