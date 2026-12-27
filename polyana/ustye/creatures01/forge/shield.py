"""Vertical disc gauge for M3. The lower arc touches the imported scoop.
Geometric support plus a gravity-only flight, no character mass or combat rules.
"""
import numpy as np
from .actions import apply
from .io_core import require, read, write


def roof(triangles,y,depth,radius):
    """Minimum height of a vertical cylinder centre above the triangles at fixed y.
    Clip to a depth slab. Maximise z + sqrt(r²-x²) on every remaining polygon edge.
    The objective increases with z, hence some edge attains its maximum.
    """
    t=triangles
    ids=(t[:,:,1].min(1)<=y+depth/2)&(t[:,:,1].max(1)>=y-depth/2)
    ids&=(t[:,:,0].min(1)<=radius)&(t[:,:,0].max(1)>=-radius)
    if not ids.any():
        return -10.,None
    t=t[ids]
    a=t[:,[0,1,2],:].reshape(-1,3)
    b=t[:,[1,2,0],:].reshape(-1,3)
    ends,starts=[b],[a]
    for plane in (y-depth/2,y+depth/2):
        hit=((a[:,1]<=plane)&(b[:,1]>plane))|((b[:,1]<=plane)&(a[:,1]>plane))
        if not hit.any():
            continue
        x=a[hit]
        v=b[hit]-x
        section=x+v*((plane-x[:,1])/v[:,1])[:,None]
        require(len(section)%2==0,"slab intersections")
        starts.append(section[::2])
        ends.append(section[1::2])
    a=np.concatenate(starts)
    d=np.concatenate(ends)-a
    lo=np.zeros(len(a))
    hi=np.ones(len(a))
    for k,offset,span in ((0,0,radius),(1,y,depth/2)):
        flat=abs(d[:,k])<1e-12
        v=np.where(flat,1,d[:,k])
        c=(offset-a[:,k])/v
        h=span/abs(v)
        lo=np.where(flat,lo,np.maximum(lo,c-h))
        hi=np.where(flat,hi,np.minimum(hi,c+h))
        hi[flat & (abs(a[:,k]-offset)>span+1e-10)]=-1.
    keep=hi+1e-10>=lo
    if not keep.any():
        return -10.,None
    a,d,lo,hi=[arr[keep] for arr in (a,d,lo,hi)]
    x=d[:,0]
    slope=d[:,2]/np.where(abs(x)>1e-12,x,1.)
    opt=radius*slope/np.sqrt(1+slope**2)
    u=np.clip((opt-a[:,0])/np.where(abs(x)>1e-12,x,1.),lo,hi)
    pts=(a+(d*np.stack([lo,hi,u],0)[:,:,None])).reshape(-1,3)
    h=pts[:,2]+np.sqrt(np.maximum(0,radius*radius-pts[:,0]**2))
    i=int(h.argmax())
    return float(h[i]),pts[i]


def trial(src,audit,out):
    meta=read(src/"plan.json")
    spec=meta["spec"]
    require(spec["tool"]["type"]=="bowl","no bowl")
    geom=dict(np.load(audit/"imported.npz"))
    trace=dict(np.load(audit/"Lift.npz"))
    j=list(meta["bones"]).index("wedge")
    use=np.flatnonzero(geom["weights"][:,j]>.9999)
    faces=geom["faces"]
    tri=np.searchsorted(use,faces[np.isin(faces[:,0],use)])
    p=geom["points"][use]
    hz=spec["rate"]["measure"]
    radius,depth=.262,.046
    y=-1.551
    standby=.496
    gravity=9.81
    step=1./hz
    v=0.
    z=standby
    history=[]
    phase="waiting"
    catch=free=land=None
    for i,skin in enumerate(trace["skin"][:,j]):
        if phase in ("flight","ground"):
            y-=1.42*step if phase=="flight" else 0
        head=apply(skin,p)
        support,point=roof(head[tri],y,depth,radius)
        if phase=="waiting" and support>=standby:
            phase="carry"
            catch=i
        if phase=="carry":
            # A guide holds the test disc upright. It can only be pushed up by the edge.
            # At the guide exit compare the projected arc with the rim at the NEXT depth.
            future,hit=roof(head[tri],y-1.42*step,depth,radius) if v>0 else (support,point)
            if v>0 and z+v*step-gravity*step**2>max(support,future)+.00001:
                phase="flight"
                free=i
                y-=1.42*step
                support,point=future,hit
            else:
                v=(support-z)/step
                z=support
        if phase=="flight":
            v-=gravity*step
            z+=v*step
            if z<=radius:
                z=radius
                phase="ground"
                land=i
        require(z>=support-1e-5, f"disc overlap at {i}: {round(1000*(support-z),3)} mm")
        history.append([float(-y),float(z),phase,float(support),None if point is None else point.tolist()])
    require(None not in (catch,free,land) and 0<catch<free<land<len(history)-1,"incomplete catch cycle")
    require((free-catch)/hz>.1 and (land-free)/hz>.45,"too short")
    peak=max(x[1] for x in history)
    require(peak>1.3 and all(x[4] is not None for x in history[catch:free]),"disc height or contact")
    result=dict(hz=hz,radius=radius,depth=depth,catch=catch,release=free,land=land,top=peak,
                seconds=[round(i/hz,4) for i in (catch,free,land)],advect_mps=1.42)
    # Independent exclusion of the rest of the skinned animal against the disc.
    other=faces[~np.isin(faces[:,0],use)]
    vertices=geom["points"]
    weights=geom["weights"]
    gap=[]
    for i,skin in enumerate(trace["skin"]):
        x,z=history[i][:2]
        transformed=(weights@skin[:,:3].reshape(len(skin),12)).reshape(-1,3,4)
        actual=np.einsum("nij,nj->ni",transformed[:,:,:3],vertices)+transformed[:,:,3]
        depths=actual[other,1]
        f=other[(depths.min(1)<=-x+depth/2)&(depths.max(1)>=-x-depth/2)]
        if len(f):
            low,_=roof(actual[f],-x,depth,radius)
            gap.append(z-low)
    require(not gap or min(gap)>.002, "disc touches non-working surface")
    result["samples"]=len(history)
    write(out/"gauge.json",{**result,"trace":history})
    return result
