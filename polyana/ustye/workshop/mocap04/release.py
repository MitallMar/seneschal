"""Only after a frozen solve: write GLBs, keep model provenance and route sidecars."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import keys,original
from assembly import align,gait
from import04 import *
from time import perf_counter

def variants(base):
    mapping=keys(base)
    for key in FORMS:
        r=Rig(base,key)
        source={rec["clip"]:tag for tag,rec in mapping.items() if rec["asset"]==key}
        yield "original",key,{name:original(base,r,name) for name in source},None
        for label,mode,method in [("capture","trio","rgb"),("pair","pair","rgb"),
             ("budget","budget","rgb"),("shape","trio","shape"),("direct","trio","direct")]:
            curves={}
            for name,tag in source.items():
                a=load(base/"solve"/mode/tag/(method+".npz"))
                curves[name]=a["D"],a["P"]
            yield label,key,curves,None
            if label=="capture":
                settled,detail=align(r,curves)
                yield "assembly",key,settled,detail
                if key=="F01":
                    for test,tools in [("transfer",True),("shell",False)]:
                        start=perf_counter()
                        target=Rig(base,"F03")
                        g=gait(target,settled,tools)
                        yield test,"F03",g,dict(source="assembly_F01",tools=tools,seconds=perf_counter()-start)

def production(base):
    results={}
    entry=base/"engine"
    for label,key,curves,extra in variants(base):
        id=label+"_"+key
        if label=="original":
            f=slot(base,key,"glb")
        else:
            folder=base/label.capitalize() if label in ("capture","assembly","transfer") else entry/"controls"/label
            f=folder/(key+".glb")
            if not f.exists():
                export(base,key,curves,f)
            validate(f,Rig(base,key),curves)
            write(f.with_suffix(".json"),dict(model=key,sha=digest(f),scale=SCALE[key],rate=30,
                translation="external before scaling, metres Godot +X, no root motion",
                cubic="1.5*u - 0.5*u^3",clips={name:route(name,len(d)) for name,(d,p) in curves.items()},
                details=extra))
        results[id]=key,f
    assert len(results)==23
    return results

if __name__=="__main__":
    base=Path(sys.argv[1])
    out=base/"engine"
    sources=production(base)
    if not (out/"stage").exists():
        stage(base,out,sources)
    measure(base,out)
