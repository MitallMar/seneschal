"""Trusted factory side of the third-form test. This file is installed only in the isolated runner."""
from pathlib import Path
import numpy as np
from .actions import (EYE,UP,B2G,unit,act,apply,rotate,pose,frame,segment,smooth,hinge,
    hold_point,intervals,keys,path,ramp,stages,transfers,paired,grasp,strike,homogeneous)
from .forearm import Forearm,plane,mirrored,X,Y
from .sculpt import body,leg
from .surface import Surface,circle,power,basis,PI
from .guard import compile_design,require
from .io_core import read

basic=Forearm.sample


def rgb(code):
    return np.array(list(bytes.fromhex(code)),dtype=np.float32)


def mix(a,b,x):
    return a+(b-a)*x[...,None]


exports="EYE UP B2G unit act apply rotate pose frame segment smooth hinge hold_point intervals keys path ramp stages transfers paired grasp strike homogeneous plane mirrored X Y body leg circle power basis PI basic rgb mix".split()
hooks=compile_design((Path(__file__).parent/"design.py").read_text("utf-8-sig"),{k:globals()[k] for k in exports})


class Actor(Forearm):
    def sample(self,name,stride=1):
        m,r,y,on=hooks["motion"](self,name,stride)
        n=self.spec["clips"][name][0]*stride+1
        require(m.shape==(n,len(self.bones),4,4) and r.shape==(n,4,4) and y.shape==(n,),name+" bad sample shape")
        require(all(np.isfinite(x).all() for x in (m,r,y)),name+" nonfinite motion")
        for a in [m,r]:
            basis=a[...,:3,:3]
            require(np.max(abs(basis@basis.swapaxes(-2,-1)-np.eye(3)))<1e-5 and
                    np.max(abs(a[...,3,:]-[0,0,0,1]))<1e-5,name+" scale or transform")
        return m,r,y,on


def create(animal):
    mesh=Surface(animal.bones)
    hooks["sculpt"](mesh,animal)
    require(10<len(mesh.charts)<160,"patch count")
    mesh.atlas(animal.spec["look"]["side"])
    return mesh


def finish(*args):
    values=hooks["finish"](*args)
    require(len(values)==4 and all(np.isfinite(v).all() for v in values),"finish returned invalid channels")
    return values


def measure(meta,p,patches):
    require({"plate","hump.L","hump.R","mantle","mouth","mandible"}<=set(patches),"required patch labels")
    plate=p[patches["plate"]]
    size=np.ptp(plate,axis=0)
    require(size[0]>=1.65 and size[2]>=1.05,f"small face width/height {size.round(3)}")
    humps=[]
    for label,sign in [("hump.L",1),("hump.R",-1)]:
        q=p[patches[label]]
        peak=q[np.argmax(q[:,2])]
        humps.append(peak)
        require(peak[0]*sign>0 and peak[1]<.28 and peak[2]>=2.16 and
                np.ptp(q,axis=0).min()>.4,f"shoulder {label}, peak {peak.round(3)} size {np.ptp(q,axis=0).round(3)}")
    sep=humps[0][0]-humps[1][0]
    valley=p[(abs(p[:,0])<.105)&(p[:,1]<.28),2].max()
    gap=min(q[2] for q in humps)-valley
    require(sep>=.8 and gap>=.10,f"peak separation {sep:.3f}, valley depth {gap:.3f}")
    # Low and high extent measured on the actual forward skin.
    levels=[]
    for a,b in [(.04,.31),(.61,.86)]:
        h=(plate[:,2]-plate[:,2].min())/size[2]
        v=plate[(h>=a)&(h<=b)]
        require(len(v)>3,"undersampled frontal face")
        low=v[v[:,1]<=v[:,1].min()+.25]
        require(np.ptp(low[:,0])>1.0, f"narrow face at z={a}, width {np.ptp(low[:,0]):.3f}")
        levels.append(low.mean(0))
    tilt=np.rad2deg(np.arctan2(abs(levels[1][1]-levels[0][1]),levels[1][2]-levels[0][2]))
    require(tilt<30.,f"plate slope {tilt:.2f} degrees")
    return dict(width=float(size[0]),height=float(size[2]),tilt=float(tilt),
                humps=float(sep),valley=float(gap))


def check_push(gate,meta,name,t,m,route,p,patches,low):
    w=meta["spec"]["tool"]["bone"]
    j=list(meta["bones"]).index(w)
    joint=route@m[:,j]
    point=meta["points"]["edge"]
    plate=p[patches["plate"]]
    front=plate[np.argmin(np.linalg.norm(plate-point,axis=1))]
    edge=apply(joint,point)
    gate.series("tool_surface_mm",1000*np.linalg.norm(apply(joint,front)-edge,axis=1),.05,name,"edge")
    if name=="Brace":
        gate.record("brace_m",edge[-1,2],meta["spec"]["trigger"]["low"],name,len(t)-1)
    if name=="Drive":
        gate.series("rush_m",edge[:,2],meta["spec"]["trigger"]["low"]+.04,name)
    if name=="Push":
        reach=-route[:,1,3]
        require(reach[-1]>=.649 and t[-1]>=2.399 and np.min(np.diff(reach))>=-1e-5,
                f"push route {reach[-1]:.3f} in {t[-1]:.2f}s")
        cfg=meta["spec"]
        cruise=cfg["travel"]["Drive"]["advance"]/meta["clips"]["Drive"]["duration"]
        require(reach[-1]/t[-1]<cruise,"push should be slower than drive")
        require(np.ptp(edge[:,1])>.48,"plate must travel with body")
        sx=np.ptp(plate[:,0])
        for sign in (-1,1):
            side=plate[sign*plate[:,0]>.25*sx]
            buffer=side[side[:,1].argmin()]
            trace=apply(joint,buffer)
            require(trace[0,1]-trace[-1,1]>.40,"working side does not advance")
        gate.series("face_rotation_deg",np.rad2deg(np.arccos(np.clip(joint[:,1,1],-1.,1.))),30.,name)
    return {"edge":edge}
