"""Production graph. Code, configuration, parent receipts and actual bytes select every stage."""
from pathlib import Path
import os
import platform
import shutil
import subprocess as sp
import sys
import time
import cv2
import numpy
import scipy
import PIL
from . import engine, media, plan, score
from .card import resolve
from .gltf import GLB
from .io_core import SRC, USTYE, require, key, read, write, sha, sources, run
from .store import Store

PLAN=["forge/"+x+".py" for x in ("plan","actions","card","forearm","sculpt","surface","pigment","gltf")]
IMPORT=["forge/engine.py","godot/project.godot","../workshop/engine.py"]
SAMPLE=IMPORT+["godot/probe.gd"]
SCORE=["forge/"+x+".py" for x in ("card","score","phase","readback","actions","gltf")]
VIEW=IMPORT+["forge/media.py","godot/stage.gd"]
DCC=["--background","--factory-startup","--disable-autoexec","--threads","5","--python-exit-code","1","--python"]


def bundle_digest(folder, extensions):
    parts={p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob("*"))
           if p.suffix.lower() in extensions and p.is_file()}
    require(parts,"tool package unavailable "+folder.name)
    return key(parts)


def environment(blender, godot, ffmpeg):
    def query(command):
        return sp.check_output(command,timeout=45,creationflags=getattr(sp,"CREATE_NO_WINDOW",0)).decode("utf8").strip()
    version=query([blender,*DCC[:3],"--version"]).splitlines()[0]
    require(version.startswith("Blender 5.2.1"), "Blender version")
    release=query([godot,"--audio-driver","Dummy","--version"])
    require(release.startswith("4.8.stable."),"Godot version")
    packages={}
    for lib in (numpy,scipy,cv2,PIL):
        folder=Path(lib.__file__).resolve().parent
        parts={"version":lib.__version__,"files":bundle_digest(folder,{".py",".pyd",".dll"})}
        libs=folder.with_suffix(".libs")
        if libs.exists():
            parts["dll"]=bundle_digest(libs,{".dll"})
        packages[lib.__name__]=parts
    py=dict(version=sys.version,system=platform.platform(),exe=sha(sys.executable),packages=packages)
    dcc=dict(version=version,exe=sha(blender),options=DCC,
             native={f.name:sha(f) for f in blender.parent.glob("*.dll")},
             io=bundle_digest(blender.parent/"5.2/scripts/addons_core/io_scene_gltf2",{".py",".dll"}))
    runtime=dict(version=release,engine=sha(godot.parent/engine.GUI),console=sha(godot))
    gpu=query(["nvidia-smi","--query-gpu=name,driver_version","--format=csv,noheader"])
    return dict(python=py,blender=dcc,godot=runtime,video=dict(ffmpeg=sha(ffmpeg),gpu=gpu,
                 resolution=media.SIZE,frames=media.FPS))


def cross(blender,folder,src,imported,trace,expected):
    run([blender,*DCC,SRC/"blender/crossings.py","--",1,src,imported,trace,folder],folder/"crossings.log",
        marker="CREATURE_CROSSINGS_OK")
    r=read(folder/"crossings.json")
    samples=sum(c["samples"] for c in r["clips"].values())
    require(samples==expected and r["step"]==1 and r["pairs"]>0,"crossing coverage")
    require(not r["self_rest"] and not any(c["crossings"] for c in r["clips"].values()),"shell crossing")
    return dict(samples=samples,pairs=r["pairs"],bvh=sum(c["bvh"] for c in r["clips"].values()))


def paint(folder,original,factor):
    old=GLB(original)
    old.paint(folder/"body.glb",factor)
    before=old.signatures()
    after=GLB(folder/"body.glb").signatures()
    require(before["appearance"]!=after["appearance"] and
            all(after[k]==v for k,v in before.items() if k!="appearance"),"unisolated material")
    info=dict(factor=factor,base=sha(original),finish=sha(folder/"body.glb"),before=before,after=after)
    write(folder/"finish.json",info)
    return info


def same_engine(folder,base,finish):
    a,b=[read(x/"samples.json") for x in (base,finish)]
    m=a.pop("maps")
    n=b.pop("maps")
    require(m!=n and a==b, "Godot material or key isolation")
    digest=sha(base/"samples.bin")
    require(digest==sha(finish/"samples.bin"),"Godot mesh or motion changed")
    result=dict(before=m,after=n,samples_sha256=digest)
    write(folder/"same.json",result)
    return result


class Pipeline:
    def __init__(self,args):
        self.work=args.work.resolve()
        self.blender=args.blender.resolve()
        self.exe=engine.runtime(self.work,args.godot.resolve())
        self.ffmpeg=Path(shutil.which("ffmpeg")).resolve()
        self.card=read(args.card)
        self.locks=read(args.locks)
        self.env=environment(self.blender,self.exe,self.ffmpeg)
        self.store=Store(self.work,self.env)
        self.items={}
        self.pins={}
        self.group=None

    def stage(self,label,params,depends,code,tools,task):
        return self.store.entry(label,params,depends,["forge/__init__.py","forge/pipeline.py",*code],tools,task)

    def form(self,variant,finish=None):
        require(variant in self.card["variants"],"unknown body")
        if finish is not None:
            import re
            require(re.fullmatch("[a-z][a-z0-9_]{0,30}",finish) and finish in self.card["finishes"],
                    "unknown material")
            require(variant+"_"+finish not in self.card["variants"],"ambiguous variant or finish")
        label=variant if finish is None else variant+"_"+finish
        if label in self.items:
            return self.items[label]
        spec=resolve(self.card,variant)
        title=spec["title"]
        lock={spec["source"]:self.locks[spec["source"]]}
        self.pins.update(lock)
        sources(lock)
        node=self.stage
        if finish is None:
            base=None
            prepared=node("geometry",{"spec":spec,"sources":lock},[],PLAN,[],lambda p:plan.produce(spec,p))
            def build(out):
                run([self.blender,*DCC,SRC/"blender/build.py","--",prepared.path,out],out/"build.log",marker="CREATURE_BUILD_OK")
                return GLB(out/"body.glb").signatures()
            master=node("blender",{},[prepared],["blender/build.py","forge/gltf.py"],["blender"],build)
            model=master
        else:
            base=self.form(variant)
            title+=" · "+self.card.get("finish_titles",{}).get(finish,finish)
            prepared,master=base["prepared"],base["master"]
            factor=self.card["finishes"][finish]
            model=node("finish",{"factor":factor},[master],["forge/gltf.py"],[],
                       lambda p:paint(p,master.path/"body.glb",factor))
        src=prepared.path
        meta=read(src/"plan.json")
        glb=model.path/"body.glb"
        def reopen(out):
            run([self.blender,*DCC,SRC/"blender/reopen.py","--",src,master.path/"body.blend",glb,out],
                out/"reopen.log",marker="CREATURE_REOPEN_OK")
            return read(out/"reopen.json")
        native=node("reopen",{},[prepared,master,model],["blender/reopen.py"],["blender"],reopen)
        imported=node("godot",engine.PROFILE,[prepared,model],SAMPLE,["godot"],
                      lambda p:engine.sample(self.exe,p,src,glb))
        if base:
            isolation=node("same",{},[base["imported"],imported,model],["forge/gltf.py"],[],
                           lambda p:same_engine(p,base["imported"].path,imported.path))
            trace,collision=base["trace"],base["collision"]
        else:
            isolation=None
            def measure(p):
                try:
                    return score.audit(src,glb,imported.path,p)
                except ValueError as exc:
                    if (p/"report.json").is_file():
                        rows=read(p/"report.json")["errors"]
                        if rows:
                            try:
                                failed=media.rejected(self.exe,p,self.store.scratch/("fault-"+label),
                                                      imported.path,meta,rows)
                                print("Rejected",len(rows),failed,"frames",p/"fault_*.png")
                            except Exception as diagnostic:
                                print("No frames",diagnostic)
                    raise
            trace=node("audit",{},[prepared,model,imported],SCORE,[],measure)
            collision=node("bvh",{},[prepared,trace],["blender/crossings.py"],["blender"],
                           lambda p:cross(self.blender,p,src,imported.path,trace.path,trace.value["samples"]))
        proof=trace.value
        require(not proof["errors"] and proof["samples"]==collision.value["samples"],"incomplete motion gate")
        def visual(p):
            rendered=media.single(self.exe,self.ffmpeg,p,self.store.scratch/label,imported.path,meta,proof,title)
            if base:
                rendered["appearance_delta"]=media.compare_color(base["media"],p)
            return rendered
        parents=[native,imported,trace,collision]
        if base:
            parents+=[isolation,base["visual"]]
        visual=node("views",{"title":title},parents,VIEW,["godot","video"],visual)
        self.items[label]=dict(title=title,plan=meta,prepared=prepared,master=master,model=model,glb=glb,
            native=native,imported=imported,trace=trace,collision=collision,isolation=isolation,
            visual=visual,media=visual.path)
        return self.items[label]

    def stand(self):
        require("taran" in self.items and "scoop" in self.items, "stand needs both M3 actions")
        pins=sources(self.pins)
        ref=pins["DI-0008@v01/glb"]
        self.group=self.stage("family",dict(models=list(self.items),reference=sha(ref)),
                 [r["visual"] for r in self.items.values()],VIEW,["godot","video"],
                 lambda p:media.family(self.exe,self.ffmpeg,p,self.store.scratch/"common",self.items,ref))
        return self.group

    def summary(self):
        sources(self.pins)
        result={}
        for name,x in self.items.items():
            r=x["trace"].value
            worst=r["worst"]
            peak=worst["pad_mm"]
            result[name]=dict(clips=r["clips"],poses=r["samples"],phases=r["phases"],joins=r["joins"],
                  peak_mm=round(peak["value"],4),witness=[peak["clip"],peak["sample"]],
                  proof=x["trace"].id,glb=sha(x["glb"]),reused_motion=bool(x["isolation"]),
                  movie=x["visual"].value["movie"]["frames"])
        return result
