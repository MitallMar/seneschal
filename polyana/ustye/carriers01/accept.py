"""Acceptance on the imported GLB. Keep contact schedules independent of sampled skin."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from evaluate import *

def intervals(mask):
    return [[int(a)/120,int(b-1)/120] for a,b in np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)]

def sidecar(info,key):
    out=dict(actor=key,rate=30,root_rate=120,coordinate="Godot metres, t X Z yaw, external parent once, +Z front",clips={})
    for name,r in info["clips"].items():
        xy=[[j/120,x,z,yaw] for j,(x,y,z,yaw) in enumerate(r["path"])]
        masks=np.array(r["stance"])
        out["clips"][name]=dict(duration=r["duration"],root=xy,
             events=[dict(t=frame/30,name=k) for k,frame in r["events"].items()],
             contacts={joint:intervals(masks[:,j]) for j,joint in enumerate(info["feet"])})
    return out

def kolun(a,x,name,p):
    names=a["names"].tolist()
    maul=names.index("palm.R")
    left=names.index("palm.L")
    center=names.index("wrist.R")
    clip=name.split("_")[1]
    result={}
    if clip in ("Cleave","Bury"):
        z=x["low"]
        assert z[:,[i for i in range(34) if i!=maul]].min()>-.004
        mark=132
        assert np.where(z[:,maul]<.001)[0][0]==mark
        assert abs(z[mark,maul])<.00005 and abs(x["high"][:,maul].max()-p["reach"])<.02
        M=x["mat"]
        def target(j):
            return mv(M[:,j,:3,:3],a["ends"][j])+M[:,j,:3,3]
        tip=target(maul)
        assert norm(tip[mark]-p["hammer"])<.0001
        brace=target(left)[60:1+4*(77 if clip=="Bury" else 45)]
        result["brace_mm"]=norm(brace-p["support"]).max()*1000
        assert result["brace_mm"]<4
        result.update(top_m=x["high"][:,maul].max(),strike_s=mark/120,
                      strike_mm=norm(tip[mark]-p["hammer"])*1000)
        if clip=="Bury":
            active=np.where(z[:,maul]<-.001)[0]
            assert active[0]>132 and active[-1]<304
            goal=np.asarray(p["hammer"])-[0,0,p["depth"]]
            span=slice(35*4,71*4+1)
            err=norm(tip[span]-goal)
            elbow=x["P"][:,center]
            lift=np.ptp(elbow[span,2])
            assert err.max()<.002 and lift>.10 and z[:,maul].min()>-p["depth"]-.001
            verts=a["verts"][a["owner"]==maul]
            allv=verts@tr(M[active,maul,:3,:3])+M[active,maul,None,:3,3]
            under=allv[allv[:,:,2]<-.001]
            radius=norm(under[:,:2]-goal[:2]).max()
            assert radius<.42
            result.update(under_s=[active[0]/120,active[-1]/120],max_radius=radius,
                    slip_mm=err.max()*1000,elbow_m=lift,buried_m=-z[:,maul].min(),
                    unstick_m=z[312,maul],brace_stays=int(len(brace)))
        else:
            assert z[:,maul].min()>-.0001 and z[38*4,maul]>.13
            result["rebound_m"]=z[38*4,maul]
    else:
        assert x["low"].min()>=-.004
    return result

def run(folder,key):
    spec=read(folder/"motion.json")
    data=dict(np.load(folder/"shape.npz"))
    meta=read(folder/"measure.json")
    contact=read(folder/"actual-contacts.json")
    reopened=read(folder/"reopen-trial.json")
    for step in ("first","exact","read"):
        assert not (folder/"engine"/(step+".err")).read_bytes().strip()
        assert (folder/"engine"/(step+".exit")).read_text().strip()=="0"
    assert len(spec["clips"])==len(meta["clips"])==len(contact)
    profile=spec["profile"]
    base=meta["clips"][key+"_Idle"]
    assert abs(base["width"]/profile["width"]-1)<.03
    assert abs(base["height"]/profile["height"]-1)<.03
    assert max(r["max_mm"] for r in reopened.values())<.05
    assert digest(folder/(key+".glb"))==meta["sha"]
    extra={}
    for name,stat in meta["clips"].items():
        c=contact[name]
        assert c["n"]==stat["n"] and not c["issues"],(name,c["issues"])
        x=dict(np.load(folder/"trace"/(name+".npz")))
        assert stat["slip_mm"]<4 and stat["height_mm"]<4
        assert stat["stance"]>=4 and stat["max_angle"]<20
        if key=="K03":
            if name.endswith(("Idle","Cleave","Bury")):
                assert stat["stance"]==8
            item=kolun(data,x,name,profile)
        else:
            from gates import gates
            item=gates(data,x,name,profile)
        if item:
            extra[name]=item
    for link in meta["seams"]:
        assert link["mm"]<1 and link["deg"]<.5 and link["slip_mm"]<4
    ctl=key+"_StepR"
    step=dict(np.load(folder/"trace"/(ctl+".npz")))
    assert abs(step["path"][-1,0]+profile["stride"])<1.e-6
    wrong=step["foot"]+step["path"][:,None,:3]@C
    bad=max(row["slip"] for row in contact_runs(wrong,step["mask"]))
    assert bad>150
    meta.update(checks=extra,false_double_mm=bad,blender_mm={k:v["max_mm"] for k,v in reopened.items()},
                triangles=read(folder/"shape.json")["triangles"],donor_mm=spec["donor_mm"],
                phases=sum(len(v) for v in read(folder/"phases.json").values()),
                max_slip_mm=max(r["slip_mm"] for r in meta["seams"]),
                max_height_mm=max(r["height_mm"] for r in meta["clips"].values()),
                bvh=sum(c["pair_tests"] for c in contact.values()))
    write(folder/"anchors.json",spec["feet"])
    write(folder/"route.json",sidecar(spec,key))
    write(folder/"proof.json",meta)
    print("CHECK",extra)
    print("ACCEPT",key,meta["samples"],meta["phases"],meta["bvh"],meta["max_slip_mm"],meta["max_height_mm"],bad)

if __name__=="__main__":
    run(Path(sys.argv[1])/sys.argv[2]/sys.argv[3],sys.argv[2])
