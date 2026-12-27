"""Offline destructive tests on evidence copies only. Never write into a receipt or live project."""
import argparse
import os
from pathlib import Path
import sys
import shutil
import copy
os.environ["OPENBLAS_NUM_THREADS"]="1"
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from forge.card import resolve
from forge.actions import apply
from forge.engine import invoke, settings, EXE
from forge.forearm import Forearm
from forge.gltf import GLB
from forge.io_core import SRC, read, require, sources, write, key, sha, inside
from forge.pipeline import same_engine
from forge.readback import inspect
from forge.score import Gate, support, trajectory, transitions
from forge.store import Store, Entry


def inputs(root,run):
    records=read(root/"runs"/(run+".json"))["events"]
    items={}
    for e in records:
        receipt=read(root/"records"/(e["key"]+".json"))["receipt"]
        entry=Entry(inside(root/"data",e["folder"]),receipt)
        require(entry.id==e["sha"],"receipt superseded")
        entry.verify()
        items[e["step"]]=entry.path
    return items


def compare(a,b):
    # Exactly one inherited leaf may differ. Prove the stances differ in actual Godot data.
    base,other=[read(v["geometry"]/"plan.json") for v in (a,b)]
    spec=copy.deepcopy(base["spec"])
    old=spec["limbs"]["1"]["sole"][0]
    spec["limbs"]["1"]["sole"][0]=other["spec"]["limbs"]["1"]["sole"][0]
    delta=(spec["limbs"]["1"]["sole"][0]-old)*spec["size"]["girth"]*spec["size"]["stance"]
    require(spec==other["spec"] and delta>.01,"one inherited parameter")
    require(base["clips"]==other["clips"] and base["joins"]==other["joins"],"unrelated schedule changed")
    hashes=[GLB(d["blender"]/"body.glb").signatures() for d in (a,b)]
    require(all(hashes[0][k]!=hashes[1][k] for k in ("geometry","rig","animation")), "stale body")
    def soles(d):
        plan=read(d["geometry"]/"plan.json")
        trace=dict(np.load(d["audit"]/"Idle.npz"))
        return np.array([trace["foot_contact."+k][0] for k in ("L1","R1","L2","R2")])
    actual=soles(b)-soles(a)
    require(np.max(abs(actual-np.outer([1,-1,0,0],[delta,0,0])))<.00001,"observed stance")
    return dict(front_each_mm=delta*1000,measured_delta_mm=(actual*1000).round(5).tolist())


def challenges(root,items,out):
    bad=[]
    def reject(k,reason,fn):
        try:
            fn()
        except ValueError as e:
            require(reason in str(e),f"{k} wrong failure: {e}")
            bad.append(k)
        else:
            raise AssertionError("false pass "+k)
    src,engine,model=items["geometry"],items["godot"],items["blender"]/"body.glb"
    meta,stats,p,w,tri,orig,clips=inspect(src,model,engine)
    locks=read(SRC/"sources.json")
    select=meta["spec"]["source"]
    first=next(iter(locks[select]))
    reject("wrong_lock","source hash",lambda:sources({select:{first:"0"*64}}))
    g=GLB(model)
    prim=g.doc["meshes"][0]["primitives"][0]
    def mutate(name,i,change):
        raw=bytearray(g.bin)
        a=g.doc["accessors"][i]
        buf=g.doc["bufferViews"][a["bufferView"]]
        path=out/(name+".glb")
        offset=buf.get("byteOffset",0)+a.get("byteOffset",0)
        require(a["componentType"]==5126,"float fixture")
        change(np.frombuffer(raw,offset=offset,dtype="<f4"))
        g.save(path,binary=raw)
        return path
    def shift(a):
        a[0]+=.025
    def swap(a):
        a[:4]=[.62,.38,0.,0.]
    for label,field,change,reason in [("form","POSITION",shift,"position/UV"),("weights","WEIGHTS_0",swap,"weight transfer")]:
        copyfile=mutate(label,prim["attributes"][field],change)
        reject(label,reason,lambda:inspect(src,copyfile,engine))
    path=mutate("timing",g.clips["Walk"]["samplers"][0]["input"],lambda a:a.__setitem__(1,a[1]+.003))
    reject("timing","key rate",lambda:inspect(src,path,engine))
    absent=out/"missing"
    absent.mkdir()
    shutil.copyfile(engine/"samples.bin",absent/"samples.bin")
    data=read(engine/"samples.json")
    data["clips"].pop("Walk")
    write(absent/"samples.json",data)
    reject("omitted_clip","binary frame count",lambda:inspect(src,model,absent))
    # A changed intermediate sample is invisible to endpoint comparisons.
    labels={x["name"]:np.flatnonzero((orig>=x["start"]) & (orig<x["start"]+x["count"])) for x in meta["patches"]}
    t,m,r=[x.copy() for x in clips["Idle"]]
    j=list(meta["bones"]).index("foot.R1")
    m[93,j,1,3]+=.012
    gate=Gate()
    dummy={k:np.zeros(len(t)) for k in meta["clips"]["Idle"]["contacts"]}
    support(gate,meta,"Idle",t,m,r,p,labels,dummy)
    require({"contact_mm","pad_mm"}.issubset({e["test"] for e in gate.errors}) and
            gate.peaks["pad_mm"]["sample"]==93,"subframe slip")
    bad.append("subframe")
    t,m,r=clips["Drive"]
    gate=Gate()
    trajectory(gate,meta,"Drive",t,m,r@r)
    require(gate.peaks["route_mm"]["value"]>1000,"double route")
    bad.append("double_route")
    meta2=copy.deepcopy(meta)
    meta2["joins"].pop()
    reject("lost_join","transition set",lambda:transitions(Gate(),meta2,clips,{}))
    missing=copy.deepcopy(meta)
    del missing["clips"]["Idle"]["contacts"]["foot.R1"]
    reject("foot_missing","contact labels",lambda:support(Gate(),missing,"Idle",*clips["Idle"],p,labels,dummy))
    # Real incorrect 30 Hz import on a copied Godot project.
    dest=out/"lower_rate"
    dest.mkdir()
    (dest/"tmp").mkdir()
    shutil.copytree(engine/"stage",dest/"stage")
    preset=dest/"stage/body.glb.import"
    settings30=preset.read_text("utf8").replace("animation/fps=60","animation/fps=30")
    require("animation/fps=30" in settings30,"wrong rate fixture")
    preset.write_text(settings30,encoding="utf-8")
    os.utime(preset,(946684800,946684800))
    os.utime(dest/"stage/body.glb",(946684800,946684800))
    exe=root/"runtime"/EXE
    invoke(exe,dest,"low",["--headless","--import"])
    invoke(exe,dest,"sample",["--headless","--script","res://probe.gd","--",dest.as_posix()],"CREATURE_ENGINE_OK")
    reject("wrong_fps","key transfer",lambda:inspect(src,model,dest))
    # Corrupted cache output, parameter edit, and changed code must each cause a fresh stage.
    def invoke_cache(v,code):
        store=Store(out/"sandbox",{"python":"test"})
        def write_value(p):
            write(p/"proof.json",v)
            return v
        entry=store.entry("probe",v,[],[code],[],write_value)
        return store.events[-1]["reason"],entry
    val={"time":1}
    initial,x=invoke_cache(val,"forge/actions.py")
    require(initial=="new" and invoke_cache(val,"forge/actions.py")[0]=="verified","cache miss")
    write(x.path/"proof.json",{"time":2})
    require(invoke_cache(val,"forge/actions.py")[0].startswith("invalid"),"stale cache")
    require(invoke_cache(val,"forge/score.py")[0]=="new" and
            invoke_cache({"time":2},"forge/actions.py")[0]=="new","cache dependencies")
    bad+=["damaged_cache","different_code","different_input"]
    for folder in (engine,src):
        require(not folder.is_relative_to(out),"test root isolation")
    return bad


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--work",default="C:/Polyana/_work/Ustye/Creatures01/store",type=Path)
    parser.add_argument("base")
    parser.add_argument("changed")
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    root=args.work.resolve()
    out=args.out.resolve()
    require(not out.is_relative_to(root) and not out.is_relative_to(SRC),"use separate QA root")
    out.mkdir(parents=True)
    a,b=inputs(root,args.base),inputs(root,args.changed)
    info=compare(a,b)
    info["rejected"]=challenges(root,a,out)
    require(inputs(root,args.base)==a and inputs(root,args.changed)==b,"original changed")
    write(out/"result.json",info)
    print("PASS",info)

if __name__=="__main__":
    main()
