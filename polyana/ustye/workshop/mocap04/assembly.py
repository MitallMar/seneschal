"""Path once, optional seam and planted-foot correction, no imported contact schedule."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion import *
from import04 import route, movement

def propose(r,D,P,label):
    # Detect persistent stationary, low foot runs in world space. A free foot is not
    # clamped down. For cyclic runs include the previous and next cycles.
    xyz=r.markers(D,P)[:,33:41]
    spec=route(label,len(P))
    path=movement(spec,np.linspace(0,1,len(P)))
    world=xyz+path[:,None,:]
    wrap=label.endswith("Sidestep")
    if wrap:
        world=np.concatenate([world[:-1]-path[-1],world,world[1:]+path[-1]])
    goal=world.copy()
    goal[:,:,2]=np.maximum(goal[:,:,2],0.)
    mask=np.zeros(world.shape[:2],bool)
    for k in range(8):
        v=world[:,k]
        low=abs(v[:,2])<.006
        slow=(norm(np.diff(v,axis=0))<.0055)&low[:-1]&low[1:]
        breaks=np.where(np.diff(np.r_[False,slow,False]))[0]
        for a,b in breaks.reshape(-1,2):
            if b-a<2:
                continue
            center=np.median(v[a:b+1],axis=0)
            center[2]=.00010
            within=norm(v[a:b+1]-center)<.009
            mask[a:b+1,k]=within
            goal[a:b+1,k][within]=center
    if wrap:
        section=slice(len(P)-1,len(P)*2-1)
        goal,mask=goal[section],mask[section]
    return goal-path[:,None,:],mask

def plant(r,D,P,goal):
    # Three fixed lengths per foot. Damped minimum rotation update.
    D=D.copy()
    x0=r.markers(D,P)[:,33:41]
    loc=r.feet[:,None]+np.arange(-2,1)
    links=r.ends[loc]-r.P[loc]
    assert np.max(abs(r.ends[loc[:,:-1]]-r.P[loc[:,1:]]))<2e-6
    for _ in range(6):
        xyz=r.markers(D,P)[:,33:41]
        diff=goal-xyz
        radius=np.maximum(norm(diff),1e-10)
        rhs=diff*np.minimum(.008/radius,1.)[...,None]
        J=cross(mv(D[:,loc],links)).swapaxes(-2,-3).reshape(len(P),8,3,9)
        u=mv(tr(J),np.linalg.solve(J@tr(J)+.00002*np.eye(3),rhs[...,None])[...,0])
        D[:,loc]=rotvec(u.reshape(len(P),8,3,3))@D[:,loc]
        P=r.fk(D,P[:,1])
    return D,P

def sequence(names):
    order=["Sidestep","Brake","Sweep","Snatch"]
    return sorted([n for n in names if n.split("_")[-1] in order],key=lambda n:order.index(n.split("_")[-1]))

def align(r,clips):
    out={name:(D.copy(),P.copy()) for name,(D,P) in clips.items()}
    ordered=sequence(out)
    groups=[]
    if len(ordered)>=2:
        groups.append([(ordered[0],0),(ordered[0],-1),(ordered[1],0)])
    if len(ordered)==3:
        groups.append([(ordered[1],-1),(ordered[2],0)])
    agreed=[]
    # Only join declared interfaces if they already occupy the same state.
    for links in groups:
        Ds=np.stack([out[k][0][i] for k,i in links])
        Ps=np.stack([out[k][1][i] for k,i in links])
        X=r.markers(Ds,Ps)
        if norm(X-X[:1]).max()>.025:
            continue
        u,_,vt=np.linalg.svd(Ds.mean(0))
        mean=u@vt
        assert np.min(np.linalg.det(mean))>.99999
        pos=r.fk(mean,Ps[:,1].mean(0))
        for k,i in links:
            out[k][0][i]=mean
            out[k][1][i]=pos
        agreed.append(links)
    proposals={label:propose(r,*curve,label) for label,curve in out.items()}
    for links in agreed:
        goals=np.stack([proposals[k][0][i] for k,i in links])
        masks=np.stack([proposals[k][1][i] for k,i in links])
        merged=goals.mean(0)
        for foot in range(8):
            use=masks[:,foot]
            if use.any():
                merged[foot]=goals[use,foot].mean(0)
        for k,i in links:
            proposals[k][0][i]=merged
    masks={}
    for label,curve in out.items():
        goal,mask=proposals[label]
        out[label]=plant(r,*curve,goal)
        masks[label]=mask
    return out,dict(merged=agreed,estimated=masks)

def gait(r,donor,tools):
    # Use rest-relative world rotations. No F03 action input. This also handles a
    # wrist whose bind axis and length change. Tools can instead ride the shell.
    assert r.key=="F03"
    out={}
    for name in sequence(donor)[:2]:
        assert name in ("F01_Sidestep","F01_Brake")
        D,P=donor[name]
        D=D.copy()
        if not tools:
            D[:,np.r_[14:18,30:34]]=D[:,1:2]
        out[name.replace("F01","F03")]=D,r.fk(D,P[:,1])
    return out
