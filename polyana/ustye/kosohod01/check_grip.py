"""Evaluate the 36 x 8 x 200 mm strap against triangle surfaces, including between keys."""
from core import *
import sys
from scipy.spatial.transform import Rotation,Slerp

def clip_polygon(poly,dim,sign,h):
    signed=poly[:,dim]*sign-h
    if (signed<=0).all():return poly
    if (signed>0).all():return np.empty((0,3))
    points=[]
    for i,r in enumerate(signed):
        q=signed[i-1]
        if (q<=0.)!=(r<=0.):
            points.append(poly[i-1]+q/(q-r)*(poly[i]-poly[i-1]))
        if r<=0.:points.append(poly[i])
    return np.array(points)

def intervals(tri,width,length):
    # Clip only in the two in-plane directions, then retain the entire normal interval.
    xz=np.abs(tri[:,:,[0,2]])
    half=np.array([width,length])
    use=((tri[:,:,[0,2]].min(1)<=half)&(tri[:,:,[0,2]].max(1)>=-half)).all(1)
    inside=(xz<=half).all((1,2))
    bounds=[[q.min(),q.max()] for q in tri[inside,:,1]]
    for p in tri[use&~inside]:
        for dim,h in [(0,width),(2,length)]:
            for sign in (-1,1):
                if len(p):p=clip_polygon(p,dim,sign,h)
        if len(p):bounds.append([p[:,1].min(),p[:,1].max()])
    return np.asarray(bounds)

def measure(work,folder,tag,base,save):
    cfg=read(source(work,'F03','grip'))
    names,_,_,anim=arrays(folder,tag)
    cl=anim['F03_Snatch']
    grip=cfg['bone_local']
    rows=cfg['poses']
    assert len(rows)==97 and np.allclose(cfg['size'],[.036,.008,.2])
    ix=names.index('palm.R')
    def axis(k):
        return np.array([k[i] for i in ('across','normal','along')]).T
    # In the holding phase use the actual palm basis; retain the external strip elsewhere.
    q=cl['B'][:,ix]+mv(cl['R'][:,ix],np.array(grip['origin'])*1000)
    Q=cl['R'][:,ix]@axis(grip)
    origin=np.array([r['strip']['origin'] for r in rows])@ROT*1000
    rot=ROT.T@np.stack([axis(r['strip']) for r in rows])
    time=np.arange(193)
    R=Slerp(time[::2],Rotation.from_matrix(rot))(time).as_matrix()
    P=np.column_stack([np.interp(time,time[::2],v) for v in origin.T])
    follow=norm(q-P)
    hold=(time>=84)&(time<=140)
    assert follow[hold & (time%2==0)].max()<.002
    raw_R,raw_P=R.copy(),P.copy()
    R[hold]=Q[hold]
    P[hold]=q[hold]
    with np.load(base/'cage.npz') as data:m=dict(data)
    labels=read(base/'parts.json')['parts']
    parts=[p for p in labels if p['bone'] in ('wrist.R','palm.R','finger.R')]
    measurements=[]
    hits=[]
    worst=-1e6
    for t in time:
        upper,lower=np.inf,-np.inf
        for p in parts:
            j=names.index(p['bone'])
            f=m['f'][p['start']:p['start']+p['faces']]
            vertices=(pose(cl,t,m['v'][f],j)-P[t])@R[t]
            if np.any(vertices.min((0,1))>[18,250,100]) or np.any(vertices.max((0,1))<[-18,-250,-100]):continue
            z=intervals(vertices,18.,100.)
            if not len(z):continue
            depth=np.minimum(4-z[:,0],4+z[:,1]).max()
            worst=max(worst,float(depth))
            if depth>.05:hits.append([int(t),p['name'],float(depth)])
            if p['name']=='Sickle':upper=float(z.min())
            if p['name']=='Latch':lower=float(z.max())
        def finite(x):return x if np.isfinite(x) else None
        measurements.append(dict(tick=int(t),upper=finite(upper),lower=finite(lower),gap=finite(upper-lower)))
    land=[measurements[i] for i in time[hold]]
    gap=[r['gap'] for r in land]
    assert all(v is not None for v in gap)
    out=dict(hold=len(land),reference_max_mm=float(follow[hold&(time%2==0)].max()),
             chord_max_mm=float(follow[hold].max()),gap_mm=[min(gap),max(gap)],
             travel_mm=float(norm(q[140]-q[84])),max_depth_mm=worst,hits=hits)
    print(tag,out|dict(hits=hits[:3]),flush=True)
    write(save/'gap.json',out|dict(samples=measurements))
    return out

if __name__=='__main__':
    work,folder,base=map(Path,sys.argv[1:4])
    measure(work,folder,sys.argv[4],base,base)
