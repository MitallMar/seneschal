"""One read-only regression suite on pinned production GLBs (no retraining)."""
import os
from pathlib import Path
import sys
os.environ["OPENBLAS_NUM_THREADS"] = "1"
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from forge.actions import (apply, B2G, UP, grasp, hold_point, intervals, keys, paired, path, ramp,
                           rotate, stages, strike, transfers)
from forge.gltf import GLB
from forge.io_core import SRC, read, require, sources, write
from forge.phase import spans


def at_rate(duration, rate):
    return np.linspace(0,duration,round(duration*rate)+1)


def mm(v):
    return float(np.linalg.norm(v,axis=-1).max()*1000)


def regression():
    locks = read(SRC/"sources.json")
    files = sources(locks)
    def get(i, slot="glb"):
        p, = [v for k,v in files.items() if k.startswith(f"DI-{i:04d}@") and k.endswith("/"+slot)]
        return GLB(p) if slot=="glb" else read(p)
    result = {}
    for i in [1,2,3,28,4,5,6,7,8]:
        g = get(i)
        p,j,w,q = g.geometry()
        delta = np.max(np.abs(g.forward()@g.bind-np.eye(4)))
        require(delta<2e-5, f"bind pose {i}")
        row = result[str(i)] = dict(joints=len(g.names),vertices=len(p),triangles=len(q),
                                    clips=len(g.clips),rest_error=float(delta), hash=g.signatures())
        if i in (1,2,3,6,7):
            hound = i<4
            book = get(i,"motion")
            feet = book["paw_rest"] if hound else get(i,"feet")
            clips = ["run"] if hound else [f"K0{i-3}_StepR",f"K0{i-3}_StepL"]
            if i==7:
                clips += ["K04_TurnR","K04_TurnL"]
            row["checked"] = {}
            for c in clips:
                rec = book["clips"][c]
                t = at_rate(rec["duration"],240 if hound else 120)
                sk = g.forward(c,t)
                ref = np.asarray(rec["root"])
                x,z,yaw = [np.interp(t,ref[:,0],a) for a in ref[:,1:].T]
                world = rotate([0.,1.,0.],yaw)
                drift, vertical, worst_double = [],[],[]
                for k,anchor in feet.items():
                    joint = g.names.index("Paw"+k if hound else k)
                    tip = apply(sk[:,joint]@g.bind[joint], anchor) if hound else apply(sk[:,joint],anchor["local"])
                    pt = np.einsum("tij,tj->ti",world,tip)+np.stack([x,np.zeros_like(z),z],1)
                    mask = intervals(t,rec["contacts"][k])
                    require(mask.any(), f"missing support {c}/{k}")
                    values = spans((pt@B2G).tolist(),mask.tolist())
                    second = np.einsum("tij,tj->ti",world,pt)+np.stack([x,np.zeros_like(z),z],1)
                    worst_double += [r[2] for r in spans((second@B2G).tolist(),mask.tolist())]
                    drift.extend(r[2] for r in values)
                    vertical.extend(r[5] for r in values)
                row["checked"][c]=[len(t),len(drift),max(drift),max(vertical),max(worst_double)]
                require(max(drift+vertical)<4 and max(worst_double)>20, f"{i} {c} {row['checked'][c]}")
        if i==5:
            handle = get(i,"grip")
            ref = [r for r in handle["poses"] if handle["hold_seconds"][0]<=r["seconds"]<=handle["hold_seconds"][1]]
            require(len(ref)>4, "short catch")
            t = np.array([r["seconds"] for r in ref])
            joint = get(i).names.index(handle["bone"])
            m = g.forward("F03_Snatch", t)[:,joint]
            target = np.array([r["origin"] for r in ref])
            loc = np.array(handle["bone_local"]["origin"])
            relative = hold_point(m[:,:3,:3], loc, target)
            row["catch_mm"] = mm(m[:,:3,3]-relative[:,:3,3])
            require(row["catch_mm"] < .05, f"grip {row['catch_mm']}")
        if i==6:
            t = at_rate(3.6,120)
            sk = g.forward("K03_Bury", t)
            m = sk[:,g.names.index("palm.R")]
            tip = apply(m,[0,.51,0])@B2G
            target = np.array([-.60,-1.47,0.])
            trace = strike(t, tip[0], tip[88], target,.068,np.array([22,33,35,71,78,108])/30)
            row["bury_mm"] = mm(trace[140:285]-tip[140:285])
            row["clear_m"] = float(tip[312,2])
            require(row["bury_mm"]<2 and mm(tip[132]-target)<.1 and row["clear_m"]>.08,"strike")
        if i==7:
            t = at_rate(1.6,120)
            sk = g.forward("K04_Close",t)
            sides = [g.names.index("palm."+k) for k in ("R","L")]
            wrists = sk[:,sides][...,:3,3]@B2G
            closed = [[-.87,-1.294,.456],[.87,-1.294,.456]]
            trace = paired(t,10/30,32/30,wrists[0],closed)
            row["pair_mm"] = mm(trace[128:]-wrists[128:])
            edges = []
            for n,joint in enumerate(sides):
                v = p[j[:,0]==joint]
                a = sk[128,joint]@g.bind[joint]
                edges.append((max if n==0 else min)(v@a[0,:3]+a[0,3]))
            row["gap_mm"] = float(1000*(edges[1]-edges[0]))
            require(row["pair_mm"]<1 and abs(row["gap_mm"]-34)<1,"pair")
    return result


def mechanics():
    # A full rotation cannot be inferred by interpolating only the endpoint quaternions.
    for count, groups in [(8,2),(12,3),(16,4)]:
        t = at_rate(count,64)
        for yaw,shift in [(0,[0,-1.,0]),(np.pi/2,[0,0,0]),(-2*np.pi,[0,0,0])]:
            root = path(ramp(t,count,.5),shift,yaw)
            anchors = []
            for k in range(groups):
                a = [1.,.2*k,0.]
                local,on,tip = transfers(t,count,k,a,shift,yaw,.12,groups=groups)
                measured = apply(root@local,a)
                require(mm(measured-tip)<1e-8 and stages(on,t), "world transform")
                runs = spans(measured.tolist(),on.tolist())
                require(max(r[2] for r in runs)<1e-7 and max(r[5] for r in runs)<1e-7,"contact slip")
                anchors.append(on)
            require(np.sum(anchors,axis=0).min()==groups-1,"phase count")
    q,held = grasp(t,[0,0,0],[1,.3,0],[2,0,.4],[1,2,3,4,5])
    m = hold_point(rotate(UP,t),[.36,.71,0],q)
    require(mm(apply(m[held],[.36,.71,0])-q[held]) < 1e-8, "orientation dependent grip")


if __name__=="__main__":
    mechanics()
    result = regression()
    if len(sys.argv)>1:
        write(sys.argv[1],result)
    for i,r in result.items():
        print(i, {k:v for k,v in r.items() if k not in ("hash","checked","vertices","triangles","clips","rest_error")},
              {k:[round(x,3) for x in v] for k,v in r.get("checked",{}).items()})
