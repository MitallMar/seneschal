"""Private Godot runtime and exact import settings. No game/editor directories."""
from pathlib import Path
import importlib.util
import os
import re
import shutil
import time
from .io_core import SRC, USTYE, require, read, sha

EXE = "Godot_v4.8-stable_win64_console.exe"
GUI = EXE.replace("_console","")
PROFILE = {"nodes/use_name_suffixes":"false","nodes/use_node_type_suffixes":"false",
           "meshes/generate_lods":"false","meshes/force_disable_compression":"true",
           "animation/remove_immutable_tracks":"false","animation/import_rest_as_RESET":"false"}
BASE = USTYE/"workshop/engine.py"


def runtime(root, original):
    dest = root/"runtime"
    dest.mkdir(exist_ok=True,parents=True)
    (dest/"_sc_").touch(exist_ok=True)
    for n in (EXE,GUI):
        src, p = original/n,dest/n
        if not p.exists():
            shutil.copyfile(src,p)
        require(sha(src)==sha(p) and not p.samefile(src), "runtime binary mismatch")
    return dest/EXE


def invoke(exe, out, tag, args, marker=None):
    spec=importlib.util.spec_from_file_location("workshop_engine",BASE)
    engine=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    return engine.engine(exe,out,tag,args,marker)


def settings(path, fps):
    text=path.read_text("utf8")
    require(text.count("_subresources={}")==1,"Godot optimizer options")
    text=text.replace("_subresources={}",'_subresources={\n"nodes": {\n"PATH:AnimationPlayer": {\n"optimizer/enabled": false\n}\n}\n}')
    for k,v in {**PROFILE, "animation/fps":str(fps)}.items():
        text,n=re.subn("^"+re.escape(k)+"=.*$",k+"="+v,text,flags=re.M)
        require(n==1,f"missing import option {k}")
    path.write_text(text,encoding="utf-8")
    return text


def prepare(exe,out,models, fps):
    project=out/"stage"
    project.mkdir()
    (out/"tmp").mkdir()
    shutil.copyfile(SRC/"godot/project.godot",project/"project.godot")
    for name,src in models.items():
        shutil.copyfile(src,project/(name+".glb"))
    invoke(exe,out,"initial",["--headless","--import"])
    expect={}
    for name in models:
        f=project/(name+".glb")
        cfg=project/(name+".glb.import")
        expect[name]=settings(cfg,fps)
        old=int(time.time())-70
        for p in (cfg,f):
            os.utime(p,(old,old))
    result=invoke(exe,out,"exact",["--headless","--import"])
    for name,src in models.items():
        require(sha(src)==sha(project/(name+".glb")), "Godot changed input")
        cfg=(project/(name+".glb.import")).read_text("utf8")
        for k,v in {**PROFILE,"animation/fps":str(fps)}.items():
            require(re.search("^"+re.escape(k)+"="+v+r"(?:\.0)?$",cfg,flags=re.M),f"preset lost {k}")
        require('"optimizer/enabled": false' in cfg,"optimizer")
    return result


def sample(exe,out,src,model):
    plan=read(src/"plan.json")
    version=prepare(exe,out,{"body":model},plan["spec"]["rate"]["bake"])
    for file in (src/"plan.json", SRC/"godot/probe.gd"):
        shutil.copyfile(file,out/"stage"/file.name)
    invoke(exe,out,"probe",["--headless","--script","res://probe.gd","--",out.as_posix()],"CREATURE_ENGINE_OK")
    result=read(out/"samples.json")
    return dict(version=version,vertices=result["vertices"],triangles=result["triangles"],
                samples=sum(v["n"] for v in result["clips"].values()))
