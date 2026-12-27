"""Compare imported animation and skin with imported reference for each individual asset."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from release import variants
from score import metrics,csvwrite
from import04 import *
from assembly import sequence
from scipy.spatial import cKDTree

def phase(base,r,clip,n):
    feet=read(slot(base,r.key,"feet"))
    assert set(feet)==set(TIPS)
    ground=np.ones((n,8),bool)
    u=np.linspace(0,1,n)
    for k,name in enumerate(TIPS):
        a=feet[name]
        assert norm(r.ends[r.feet[k]]-a["bind_blender"])<.00001
        if clip.endswith("Sidestep"):
            ground[:,k]=(u+a["phase_offset"]+1.e-6)%1 <= .600002
        elif clip.endswith("Brake") and a["brake_air"]:
            lo,hi=a["brake_air"]
            ground[:,k]=~((u>lo+1.e-5)&(u<hi-1.e-5))
        elif clip.endswith("Ambush"):
            lo,hi=a["ambush_air_seconds"]
            ground[:,k]=~((u*1.9>lo+1.e-5)&(u*1.9<hi-1.e-5))
    assert ground.sum(1).min()>=4
    return ground,np.array([feet[k]["local"] for k in TIPS])

def supports(base,r,label,clip):
    G=clip["rawG"]
    P=clip["P"]
    n=len(P)
    grounded,anchors=phase(base,r,label,n)
    feet=P[:,r.feet]+mv(G[:,r.feet],anchors)
    assert norm(feet-r.markers(clip["D"],P)[:,33:41]).max()<.00001
    path=clip["path"]
    world=feet+path[:,None]
    step=label.endswith("Sidestep")
    if step:
        # Keep both ends of a cycle here. A jump on a supported seam contributes to drift.
        world=np.concatenate([world+i*path[-1] for i in range(3)])
        grounded=np.tile(grounded,(3,1))
    phases=[]
    for i,name in enumerate(TIPS):
        starts=np.where(np.diff(np.r_[False,grounded[:,i],False]))[0]
        for lo,hi in starts.reshape(-1,2):
            row=world[lo:hi,i]
            slip=norm(row[:,:2]-row[0,:2])*1000
            lift=abs(row[:,2])*1000
            phases.append(dict(foot=name,first=int(lo),last=int(hi-1),slip=float(slip.max()),
                peak=int((lo+slip.argmax())%n),height=float(lift.max()),height_at=int((lo+lift.argmax())%n)))
    worst=max(phases,key=lambda x:x["slip"])
    highest=max(phases,key=lambda x:x["height"])
    return dict(slip=worst["slip"],slip_foot=worst["foot"],slip_at=worst["peak"]/4,
        height=highest["height"],height_foot=highest["foot"],height_at=highest["height_at"]/4,
        sink=max(0.,-feet[:,:,2].min()*1000),supports=int(grounded.sum(1).min()),phases=len(phases)),phases,feet

def grip(base,r,clip,ref):
    a=read(slot(base,"F03","grip"))
    assert a["bone"]=="palm.R" and a["space"]=="Godot"
    j=NAMES.index(a["bone"])
    origin=np.array(a["bone_local"]["origin"])
    normal=np.array(a["bone_local"]["normal"])
    tip=r.tools[1]
    measured=[]
    for x in (ref,clip):
        X=x["P"][:,j]+mv(x["rawG"][:,j],origin)
        H=mv(x["rawG"][:,j],normal)
        endpoint=r.markers(x["D"],x["P"])[:,42]
        clearance=((endpoint-X)*H).sum(1)
        measured.append((X,H,clearance))
    p,n,g=measured[0]
    x,h,z=measured[1]
    t=np.arange(len(x))/120.
    start,end=a["hold_seconds"]
    use=(t>=start-1e-6)&(t<=end+1e-6)
    assert use.sum()==57
    recorded=np.array([v["origin"] for v in a["poses"]])@C
    assert len(recorded)==len(p[::2])
    return dict(ref_vs_card_mm=quant(norm(recorded-p[::2])*1000),n=int(use.sum()),
                all_mm=quant(norm(x-p)*1000),holding_mm=quant(norm((x-p)[use])*1000),
                normal_deg=quant(np.rad2deg(np.arccos(np.clip((unit(n)*unit(h)).sum(1),-1,1)))[use]),
                tip_projection_delta_mm=quant(abs((g-z)[use])*1000))

def skin_lookup(r,skin):
    # Check every imported vertex against neutral, keeping the binding as part of identity.
    cloud=np.column_stack([r.v,r.owner])
    dist,ix=cKDTree(cloud).query(np.column_stack([skin["rest"],skin["owner"]]))
    assert dist.max()<.00008,dist.max()
    other=cKDTree(np.column_stack([skin["rest"],skin["owner"]])).query(cloud)[0]
    assert other.max()<.00008
    return max(dist.max(),other.max())*1000

def surface(r,skin,cur,ref):
    # Rigid weights verified by engine. Evaluate every imported vertex at every subframe.
    lows=np.full((len(cur["P"]),N),np.inf)
    peaks=np.zeros_like(lows)
    for j in range(1,N):
        local=skin["local"][skin["owner"]==j]
        a=cur["P"][:,j,None]+local@tr(cur["rawG"][:,j])
        b=ref["P"][:,j,None]+local@tr(ref["rawG"][:,j])
        lows[:,j]=a[:,:,2].min(1)
        peaks[:,j]=norm(a-b).max(1)
    i,j=np.unravel_index(lows.argmin(),lows.shape)
    k,m=np.unravel_index(peaks.argmax(),peaks.shape)
    return dict(floor=lows[i,j]*1000,floor_at=i/4,floor_bone=NAMES[j],
        mesh_max=peaks[k,m]*1000,mesh_at=k/4,mesh_bone=NAMES[m],
        blade_min=lows[:,r.tools[0]].min()*1000,blade_at=lows[:,r.tools[0]].argmin()/4),lows[:,1:].min(1),peaks.max(1)

def interfaces(r,takes):
    seq=sequence(takes)
    pairs=[(seq[0],seq[0])]+list(zip(seq,seq[1:]))
    out=[]
    for src,dst in pairs:
        a,b=takes[src],takes[dst]
        p=norm(a["P"][-1]-b["P"][0])*1000
        g=angle(a["D"][-1],b["D"][0])
        v=norm(r.skin(a["D"][-1],a["P"][-1])-r.skin(b["D"][0],b["P"][0]))*1000
        out.append(dict(src=src,dst=dst,mm=float(p.max()),deg=float(g.max()),skin=float(v.max()),
                        joint=NAMES[p.argmax()],turn=NAMES[g.argmax()],ok=int(p.max()<=1 and g.max()<=.5)))
    return out

def event(r,cur,ref):
    a,b=[r.markers(x["D"],x["P"])[:,41] for x in (ref,cur)]
    amp=np.ptp(a,axis=0)
    # Choose the largest excursion in an axis from its first value. Report plateau width.
    j=int(amp.argmax())
    v=a[:,j]-a[0,j]
    sign=1 if v.max()>-v.min() else -1
    x=v*sign
    y=(b[:,j]-b[0,j])*sign
    plateau=np.flatnonzero(x>x.max()-.002)
    dt=np.min(abs(plateau-y.argmax()))/4
    return dict(axis="xyz"[j],sign=sign,span=amp[j]*1000,reference=x.argmax()/4,estimate=y.argmax()/4,
                dt=dt,valid=int(x.max()>=.04),delta=(y.max()-x.max())*1000)

def audit(base,extra=False):
    out=base/("verified" if extra else "engine")
    dst=base/"metrics"/("final" if extra else "")
    dst.mkdir(parents=True,exist_ok=True)
    refs={}
    if extra:
        from finish import delivery
        jobs=delivery(base)
        for key in FORMS:
            _,sk,reference=decode_engine(base,base/"engine","original_"+key)
            refs[key]=sk,reference
    else:
        jobs=variants(base)
    rows=[]
    joins=[]
    events=[]
    grips={}
    supports_all=[]
    # A gait for F03 can be exported immediately after F01. Read all references first.
    for variant,key,curves,_ in sorted(jobs,key=lambda job:job[0]!="original"):
        id=variant+"_"+key
        r,skin,clips=decode_engine(base,out,id)
        bind=skin_lookup(r,skin)
        if variant=="original":
            refs[key]=skin,clips
        skin0,original=refs[key]
        assert all(np.array_equal(skin[k],skin0[k]) for k in skin0)
        joins.extend(dict(key=key,method=variant,**row) for row in interfaces(r,clips))
        for name,c in clips.items():
            ref=original[name]
            attrs=dict(key=key,clip=name,method=variant)
            a,o=(c["D"],c["P"]),(ref["D"],ref["P"])
            target=curves[name]
            pk=norm(c["P"][::4]-target[1]).max()*1000
            gk=angle(c["D"][::4],target[0]).max()
            assert pk<.05 and gk<.01,(id,name,pk,gk)
            assert c["tracks"][2]==len(target[0]),(id,name,c["tracks"])
            pos=metrics(r,o,a)
            foot,phases,feet=supports(base,r,name,c)
            surf,low,peak=surface(r,skin,c,ref)
            supports_all.extend({**attrs,**phase} for phase in phases)
            linear=norm(c["P"]-ref["P"])[:,1:]*1000
            mid=np.arange(len(linear))%4!=0
            q0=tr(c["D"][:,r.parent[1:]])@c["D"][:,1:]
            q1=tr(ref["D"][:,r.parent[1:]])@ref["D"][:,1:]
            speed=angle(c["D"][1:,1:],c["D"][:-1,1:])
            delta=angle(c["D"][1:,1:]@tr(c["D"][:-1,1:]),ref["D"][1:,1:]@tr(ref["D"][:-1,1:]))
            s=SCALE[key]
            mm=max(foot["slip"],foot["height"],foot["sink"],-surf["floor"])
            rows.append(dict(**attrs,**pos,**foot,**surf,scale=s,slip_world=foot["slip"]*s,floor_world=surf["floor"]*s,
                contact_ok=int(mm*s<=4),key95=quant(linear[~mid])[1],between95=quant(linear[mid])[1],
                local95=quant(angle(q0,q1))[1],max_step=speed.max(),max_step_delta=delta.max(),
                transfer_mm=pk,transfer_deg=gk,bind_mm=bind,tracks=c["tracks"][0]))
            events.append(dict(**attrs,**event(r,c,ref)))
            if name.endswith("Snatch"):
                grips[variant]=grip(base,r,c,ref)
            save(dst/"traces"/(id+"_"+name+".npz"),D=c["D"],P=c["P"],path=c["path"],feet=feet,
                low=low,peak=peak,centres=linear,rot=angle(c["D"],ref["D"]),xyz=r.markers(*a))
    assert (len(rows),len(joins))==((13,12) if extra else (74,67))
    csvwrite(dst/"godot.csv",rows)
    csvwrite(dst/"seams.csv",joins)
    csvwrite(dst/"events.csv",events)
    csvwrite(dst/"phases.csv",supports_all)
    write(dst/"grip.json",grips)
    print("GODOT_OK",len(rows),sum(x["n"] for x in rows),len(joins),len(supports_all),
        max(x["transfer_mm"] for x in rows),max(x["transfer_deg"] for x in rows),flush=True)

if __name__=="__main__":
    audit(Path(sys.argv[1]))
