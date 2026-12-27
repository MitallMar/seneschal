"""Second, explicitly diagnostic edition. Original outputs remain available for comparison."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import keys
from assembly import align,gait
from import04 import *
from time import perf_counter

def merge(r,source,action):
    # Only one unique action from the new relative. Bridge the receiving pose on
    # the last fraction of braking. Never sample the recipient's locomotion here.
    g=gait(r,source,True)
    D,P=g["F03_Brake"]
    d,p=action
    initial=norm(r.markers(D[-1],P[-1])-r.markers(d[0],p[0])).max()
    assert initial<.03
    follow=np.clip((np.linspace(0,1,len(D))-.60)/.4,0,1)
    w=follow**2*(3-2*follow)
    dq=logrot(d[0]@tr(D[-1]))
    body=P[:,1]+w[:,None]*(p[0,1]-P[-1,1])
    D=rotvec(w[:,None,None]*dq)@D
    g["F03_Brake"]=D,r.fk(D,body)
    g["F03_Snatch"]=action
    return g,dict(donor="F01",source="capture_F01",receiver="F03_Snatch",before_mm=initial*1000,
                 bridge="last 40 percent of brake, then foot projection")

def delivery(base):
    mapping=keys(base)
    donor=None
    for key in FORMS:
        r=Rig(base,key)
        curves={}
        for tag,item in mapping.items():
            if item["asset"]!=key:
                continue
            seed=load(base/"solve/trio"/tag/"rgb.npz")
            a=load(base/"rescue"/(tag+".npz"))
            assert a["film"]==seed["film"] and np.array_equal(a["D"][:,r.tools],seed["D"][:,r.tools])
            if not read(base/"rescue"/(tag+".json"))["frames"]:
                assert np.array_equal(seed["D"],a["D"]) and np.allclose(a["P"],seed["P"])
            curves[item["clip"]]=a["D"],a["P"]
        if key=="F01":
            donor=curves
        corrected,rec=align(r,curves)
        yield "final",key,corrected,rec
        if key=="F03":
            merged,details=merge(r,donor,curves["F03_Snatch"])
            carried,info=align(r,merged)
            yield "shared",key,carried,{**info,**details}

def run(base):
    out=base/"verified"
    files={}
    for label,key,curves,extra in delivery(base):
        id=label+"_"+key
        f=base/label.capitalize()/(key+".glb")
        if not f.exists():
            export(base,key,curves,f)
        validate(f,Rig(base,key),curves)
        write(f.with_suffix(".json"),dict(model=key,rate=30,scale=SCALE[key],sha=digest(f),
              translation="external before scaling, metres Godot +X, no root motion",
              cubic="1.5*u - 0.5*u^3",clips={name:route(name,len(d)) for name,(d,p) in curves.items()},
              details=extra))
        files[id]=key,f
    if not (out/"stage").exists():
        stage(base,out,files)
    measure(base,out)
    from audit import audit
    audit(base,True)

if __name__=="__main__":
    run(Path(sys.argv[1]))
