"""Score exported clips over all actual engine samples. Keep traces and sorted witnesses offline."""
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.spatial.distance import cdist
from scipy.spatial import cKDTree
from .actions import apply, act, intervals, unit, UP
from .card import joins
from .io_core import require, write
from .phase import spans
from .readback import inspect, peak_angle, peak_len


class Gate:
    def __init__(self):
        self.peaks={}
        self.errors=[]
        self.rows=[]
    def record(self,label,value,limit,clip,sample,part="",**evidence):
        value,limit=float(value),float(limit)
        require(np.isfinite(value) and np.isfinite(limit),"nonfinite "+label)
        row=dict(test=label,value=value,limit=limit,clip=clip,sample=int(sample),part=part,**evidence)
        if label not in self.peaks or self.peaks[label]["value"]<value:
            self.peaks[label]=row
        if value>limit:
            self.errors.append(row)
        self.rows.append(row)
    def series(self,label,values,limit,clip,part=""):
        i=int(np.argmax(values))
        self.record(label,values[i],limit,clip,i,part)


def trajectory(gate,meta,name,t,m,route):
    cfg=meta["spec"]
    names=list(meta["bones"])
    require(len(t)==len(m)==len(route),"pose count")
    for j,(k,r) in enumerate(meta["bones"].items()):
        parent=r["parent"]
        rel=(np.linalg.inv(m[:,names.index(parent)])@m[:,j]) if parent else m[:,j]
        delta=apply(rel,r["head"])-r["head"]
        allowance=cfg.get("translation_m",{}).get(k,.0001)
        gate.series("joint_fraction",np.linalg.norm(delta,axis=1)/allowance,1,name,k)
        angle=np.rad2deg(np.arccos(np.clip((np.trace(rel[:,:3,:3],axis1=1,axis2=2)-1)*.5,-1,1)))
        gate.series("angle_fraction",angle/(r["max_deg"]+.1),1,name,k)
        if r["dof"]=="hinge_X":
            gate.series("hinge_axis",np.linalg.norm(rel[:,:3,0]-[1,0,0],axis=1),.0001,name,k)
    for k in cfg["contacts"]:
        j=names.index("upper."+k)
        b=names.index("lower."+k)
        a0=apply(m[:,j],meta["bones"][names[j]]["head"])
        b0=apply(m[:,b],meta["bones"][names[b]]["head"])
        c0=apply(m[:,b],meta["bones"][names[b]]["tail"])
        angle=np.rad2deg(np.arccos(np.clip(np.sum(unit(a0-b0)*unit(c0-b0),1),-1,1)))
        lo,hi=cfg["limbs"][k[1:]]["flex"]
        gate.series("flex_excess_deg",np.maximum(0,np.maximum(lo-angle,angle-hi)),.04,name,k)
    travel=cfg["travel"].get(name,{})
    yaw=np.unwrap(np.arctan2(route[:,1,0],route[:,0,0]))
    gate.record("route_deg",abs(np.rad2deg(yaw[-1])-travel.get("turn",0)),.01,name,len(t)-1)
    gate.record("route_mm",peak_len(route[-1,:3,3]+[0,travel.get("advance",0),0])*1000,.05,name,len(t)-1)
    require(np.max(abs(route[0]-np.eye(4)))<1e-6 and np.max(abs(m[:,0]-np.eye(4)))<2e-6,"route duplicated")


def surface(gate,meta,name,m,p,w,tri,patches):
    """Sample every vertex height. Only triangles with unequal weights can change shape under rigid bones."""
    floor = np.full(len(m),np.inf)
    low = {}
    groups = {k:np.flatnonzero(w[:,i]>.99999) for i,k in enumerate(meta["bones"])}
    for j,(k,inds) in enumerate(groups.items()):
        if not len(inds):
            continue
        v = m[:,j,2,:3]@p[inds].T+m[:,j,None,2,3]
        low[k]=v.min(1)
        floor=np.minimum(floor,low[k])
    blended=np.flatnonzero(w.max(1)<=.99999)
    wt=w[tri]
    deform=tri[np.any(wt[:,1:]!=wt[:,:1],axis=(1,2))]
    worst=np.zeros(len(m))
    if len(blended) or len(deform):
        ix=np.union1d(blended,deform.ravel())
        sub=np.searchsorted(ix,deform)
        edge=np.concatenate([sub[:,[0,1]],sub[:,[0,2]],sub[:,[1,2]]])
        edge=np.unique(np.sort(edge,axis=1),axis=0)
        ref=np.linalg.norm(p[ix[edge[:,0]]]-p[ix[edge[:,1]]],axis=1)
        def cross(x):
            return np.cross(x[...,sub[:,1],:]-x[...,sub[:,0],:],x[...,sub[:,2],:]-x[...,sub[:,0],:])
        area=np.linalg.norm(cross(p[ix]),axis=-1)
        ratio=np.ones(len(m))
        for i in range(0,len(m),48):
            mat=m[i:i+48,:,:3,:]
            v=(w[ix]@mat.reshape(len(mat),len(groups),12)).reshape(len(mat),len(ix),3,4)
            skin=np.einsum("tvab,vb->tva",v,np.c_[p[ix],np.ones(len(ix))])
            floor[i:i+48]=np.minimum(floor[i:i+48],skin[:,:,2].min(1))
            if len(edge):
                dist=np.linalg.norm(skin[:,edge[:,0]]-skin[:,edge[:,1]],axis=2)/ref
                worst[i:i+48]=abs(dist-1).max(1)
                ratio[i:i+48]=(np.linalg.norm(cross(skin),axis=2)/area).min(1)
        gate.series("area_loss",1-ratio,.45,name)
    gate.series("strain",worst,.32,name)
    gate.series("mesh_sink_mm",np.maximum(0,-1000*floor),meta["spec"]["limits"]["floor_mm"],name)
    return floor,low,worst


def check_shape(meta,p,patches):
    """Measure features on the actual mesh, not on centre lines or the drawing."""
    spec=meta["spec"]
    tool=spec["tool"]
    shell=p[patches["keel" if tool["type"]=="wedge" else "scoop"]]
    metrics=dict(bounds_m=np.ptp(shell,axis=0).tolist())
    front=shell[shell[:,1]<shell[:,1].min()+.023]
    metrics["edge_width_m"]=float(np.ptp(front[:,0]))
    require(len(front)>=10 and metrics["edge_width_m"]>.15,"missing cutting face")
    if tool["type"]=="wedge":
        require(not any(k.startswith("horn.") for k in patches) and
                abs(metrics["edge_width_m"]-tool["width"]*spec["size"]["girth"])<.02,"blunt wedge")
    else:
        seat=meta["points"]["seat"]
        rim=shell[np.abs(shell[:,1]-seat[1])<.025]
        left,right=[p[patches["horn."+s]] for s in ("L","R")]
        metrics.update(seat_depth_m=float(rim[:,2].max()-seat[2]),
                       rim_width_m=float(np.ptp(rim[:,0])),
                       tip_span_m=float(left[:,0][left[:,2].argmax()]-right[:,0][right[:,2].argmax()]),
                       clear_width_m=float(left[:,0].min()-right[:,0].max()))
        require(metrics["seat_depth_m"]>.22 and metrics["clear_width_m"]>.524
                and abs(left[:,2].max()-right[:,2].max())<.001,"bowl and paired tusks")
    return metrics


def tool(gate,meta,name,t,m,route,p,patches,low):
    cfg=meta["spec"]
    joint=cfg["tool"]["bone"]
    j=list(meta["bones"]).index(joint)
    target=route@m[:,j]
    points={k:apply(target,v) for k,v in meta["points"].items()}
    # There must be a physical vertex at every protected working landmark.
    shell=np.concatenate([v for k,v in patches.items() if k in ("keel","scoop") or k.startswith("horn.")])
    for k,v in meta["points"].items():
        i=shell[np.argmin(np.linalg.norm(p[shell]-v,axis=1))]
        gate.series("tool_surface_mm",1000*np.linalg.norm(apply(target,p[i])-points[k],axis=1),.05,name,k)
    edge=points["edge"]
    if name=="Brace":
        gate.record("brace_m",edge[-1,2],cfg["trigger"]["low"],name,len(t)-1)
    if name=="Drive":
        gate.series("rush_m",edge[:,2],cfg["trigger"]["low"]+.04,name)
    if name==cfg["action"]["clip"]:
        events={k:v*cfg["rate"]["measure"]//cfg["rate"]["bake"] for k,v in cfg["action"]["events"].items()}
        if name=="Strike":
            a,b=events["hit"],events["free"]
            goal=np.array([0.,-1.815*cfg["size"]["length"]/3.12,.053*cfg["size"]["height"]/1.72])
            err=np.linalg.norm(edge[a:b+1]-goal,axis=1)*1000
            gate.record("plant_mm",err.max(),cfg["limits"]["hold_mm"],name,a+np.argmax(err),"edge")
            require(edge[events["wind"],2]>.42 and edge[events["clear"],2]>.1,"wind and release")
        elif name=="Lift":
            a,b=events["catch"],events["top"]
            gap=np.linalg.norm(points["tusk.L"]-points["tusk.R"],axis=1)
            require(gap.min()>.6 and np.ptp(gap)<.001 and
                    points["seat"][b,2]-points["seat"][a,2]>.78 and edge[a,2]<.115,"scoop lift")
            require(points["tusk.L"][a,0]>0>points["tusk.R"][a,0], "tusk sides")
            gate.series("tip_symmetry_mm",abs(points["tusk.L"][:,2]-points["tusk.R"][:,2])*1000,.1,name)
            require(low[joint][a]>.005, "scoop through ground")
    return points


def support(gate,meta,name,t,m,route,p,patches,low):
    cfg=meta["spec"]
    names=list(meta["bones"])
    data=meta["clips"][name]["contacts"]
    require(set(data)=={"foot."+k for k in cfg["contacts"]}, "contact labels")
    report={}
    traces={}
    count=np.zeros(len(t),int)
    for joint,ranges in data.items():
        key=joint.split(".")[1]
        on=intervals(t,ranges)
        require(on.any() and (not name in cfg["travel"] or not on.all()), "missing or static phase")
        count+=on
        world=route@m[:,names.index(joint)]
        pad=patches["pad."+key]
        sole=p[pad[np.argmin(p[pad,2])]]
        for kind,anchor in [("contact",meta["bones"][joint]["tail"]),("pad",sole)]:
            xyz=apply(world,anchor)
            runs=spans(xyz.tolist(),on.tolist())
            require(len(runs)==len(ranges), "contact count")
            report[kind+"."+key]=runs
            traces[kind+"."+key]=(on,xyz)
            for a,b,drift,i,j,h,z in runs:
                # The earlier endpoint can be the outlier, including a one-sample slip.
                witness=max((i,j),key=lambda k:float(np.linalg.norm(xyz[k,:2]-xyz[a,:2])))
                gate.record(kind+"_mm",drift,cfg["limits"]["slip_mm"],name,witness,joint,pair=[i,j])
                gate.record(kind+"_height_mm",h,cfg["limits"]["floor_mm"],name,z,joint)
        gate.series("sole_mm",np.where(on,np.abs(low[joint])*1000,0.),cfg["limits"]["floor_mm"],name,joint)
    minimum=2 if name in cfg["travel"] else (4 if name=="Idle" else 3)
    require(count.min()>=minimum and count[0]==count[-1]==len(data),"support count "+name)
    return report,traces,count


def transitions(gate,meta,clips,contacts):
    require(meta["joins"]==joins(meta["clips"]) and len(meta["joins"])>0,"transition set")
    limits=meta["spec"]["limits"]
    for first,second in meta["joins"]:
        _,m,r=clips[first]
        _,n,_=clips[second]
        part=first+" → "+second
        offset=peak_len(m[-1,:,:3,3]-n[0,:,:3,3])*1000
        angle=peak_angle(m[-1,:,:3,:3],n[0,:,:3,:3])
        gate.record("join_mm",offset,limits["join_mm"],first,len(m)-1,part)
        gate.record("join_deg",angle,limits["join_deg"],first,len(m)-1,part)
        for k,(on1,pt1) in contacts[first].items():
            on2,pt2=contacts[second][k]
            require(on1[-1] and on2[0],"transition lost contact")
            ilo=len(on1)-np.argmax(~np.r_[on1[::-1],False])
            ihi=np.argmax(~np.r_[on2,False])
            p=pt1[ilo:,:2]
            q=apply(r[-1],pt2[:ihi])[:,:2]
            distances=cdist(p,q)
            i,j=np.unravel_index(distances.argmax(),distances.shape)
            gate.record("link_slip_mm",distances[i,j]*1000,limits["slip_mm"],first,ilo+i,part+" "+k)


def audit(src,glb,engine,out):
    meta,report,p,w,faces,original,clips=inspect(src,glb,engine)
    out.mkdir(exist_ok=True)
    spec=meta["spec"]
    gate=Gate()
    shape=np.ptp(p,axis=0)
    for i,axis in [(1,"length"),(2,"height")]:
        gate.record("size_pct",100*abs(shape[i]/spec["size"][axis]-1),spec["limits"]["shape_pct"],"Idle",0,axis)
    labels={x["name"]:np.flatnonzero((original>=x["start"]) & (original<x["start"]+x["count"])) for x in meta["patches"]}
    require(len(labels)==len(meta["patches"]) and all(len(v)>0 for v in labels.values()),"patch coverage")
    report["tool"]=check_shape(meta,p,labels)
    patch=np.full(len(p),-1,dtype=int)
    for i,v in enumerate(labels.values()):
        patch[v]=i
    require(patch.min()>=0,"unknown patch")
    np.savez(out/"imported.npz",points=p,weights=w,faces=faces,patch=patch)
    contacts={}
    count=0
    for name,(t,m,r) in clips.items():
        trajectory(gate,meta,name,t,m,r)
        floor,low,stretch=surface(gate,meta,name,m,p,w,faces,labels)
        points=tool(gate,meta,name,t,m,r,p,labels,low)
        rows,traces,supporting=support(gate,meta,name,t,m,r,p,labels,low)
        contacts[name]=traces
        count+=sum(len(v) for k,v in rows.items() if k.startswith("contact"))
        write(out/(name+".json"),rows)
        np.savez_compressed(out/(name+".npz"),seconds=t,floor=floor,strain=stretch,support=supporting,
                            route=r,skin=m,**points,**{"foot_"+k:v[1] for k,v in traces.items()})
    transitions(gate, meta, clips, contacts)
    report.update(bounds=shape.tolist(),clips=len(clips),joins=len(meta["joins"]),phases=count,
                  checks=len(gate.rows),worst=gate.peaks,errors=gate.errors)
    write(out/"checks.json",gate.rows)
    write(out/"report.json",report)
    require(not gate.errors,f"{len(gate.errors)} deviations: {sorted(set(row['test'] for row in gate.errors))} see {out}")
    return report
