"""Local review package. Never promote a library version or rewrite a review in place."""
from pathlib import Path
import shutil
import json
import os
import subprocess as sp
from . import media, shield, engine
from .io_core import SRC, require, read, write, sha, key
from .pipeline import VIEW
from .store import inventory, fingerprint

FILES=["forge/delivery.py","gallery.html","godot/exercise.gd","forge/shield.py"]


def motion(plan):
    fps=plan["spec"]["rate"]["bake"]
    hz=plan["spec"]["rate"]["measure"]
    out=dict(actor=plan["spec"]["title"],rate=fps,root_rate=hz,
             coordinate="Godot metres, t X Z yaw radians, external parent once, +Z front",clips={})
    for k,c in plan["clips"].items():
        out["clips"][k]={**c,"root":[[i/hz,*v] for i,v in enumerate(c["root"])],
                         "events":[dict(name=label,t=f/fps) for label,f in c["events"].items()]}
    return out


def disc(pipe,out):
    item=pipe.items["scoop"]
    plan=item["plan"]
    trial=shield.trial(item["prepared"].path,item["trace"].path,out)
    scratch=pipe.store.scratch/"disc"
    scratch.mkdir()
    (scratch/"tmp").mkdir()
    shutil.copytree(item["imported"].path/"stage",scratch/"stage")
    model={**plan,"gauge":read(out/"gauge.json")}
    media.scene(scratch,{"body":("Поддевала",model)})
    takes=[]
    for name in ("catch","release","land"):
        takes.append(media.view("body","Lift",trial[name]/trial["hz"],"gauge",name+".png"))
    n=round(plan["clips"]["Lift"]["duration"]*media.FPS*2)
    for i in range(n):
        takes.append(media.view("body","Lift",i/(media.FPS*2),"gauge",f"f{i:05}.jpg",
                                label="Поддевала    /    Щит на направляющей    ·    ½ скорости"))
    media.capture(pipe.exe,scratch,out,takes)
    movie=media.encode(pipe.ffmpeg,scratch,out,n,"shield")
    return dict(test=trial,movie=movie)


def static_files(dest):
    return {f:h for f,h in inventory(dest).items()
            if f!="release.json" and not f.startswith(("stage/.godot/","runtime/editor_data/","tmp/"))
            and not f.endswith((".uid",".out",".err",".exit"))}


def check_release(path):
    stamp=read(path/"release.json")
    require(static_files(path)==stamp["files"],"release files no longer match")
    for item in stamp["summary"]:
        require(sha(path/"stage"/(item+".glb"))==stamp["summary"][item]["glb"],"stage model")
    return stamp


def smoke(exe,dest):
    engine.invoke(exe,dest,"demo",["--position","15000,15000","--script","res://exercise.gd"],"CREATURE_UI_OK")


def release(pipe,dest):
    pair=pipe.group is not None
    require((pair and list(pipe.items)==["taran","scoop","scoop_clay"]) or
            (not pair and 1<=len(pipe.items)<=2),"release selection")
    token=key(dict(stand=pipe.group.id if pair else [r["visual"].id for r in pipe.items.values()],
                   code=fingerprint(FILES)))
    if dest.exists():
        stamp=check_release(dest)
        require(stamp["token"]==token,"existing release differs, choose a new location")
        require(stamp["summary"]==pipe.summary(),"existing proof mismatch")
        print("verified release",len(stamp["files"]))
        return
    require(not dest.is_relative_to(pipe.work) and not dest.is_relative_to(SRC),"release location")
    base=pipe.items["scoop"] if pair else next(iter(pipe.items.values()))
    if pair:
        gauge=pipe.stage("shield",{},[base["trace"],base["visual"]],VIEW+["forge/shield.py","forge/delivery.py"],
                         ["godot","video"],lambda p:disc(pipe,p))
    dest.mkdir(parents=True)
    # This project is installed and exercised in its final location. It has no cache links.
    exe=engine.runtime(dest,pipe.exe.parent)
    models={k:m["glb"] for k,m in pipe.items.items()}
    engine.prepare(exe,dest,models,base["plan"]["spec"]["rate"]["bake"])
    specs={k:(r["title"],r["plan"]) for k,r in pipe.items.items()}
    if pair:
        specs["scoop"]=(base["title"],{**base["plan"],"gauge":read(gauge.path/"gauge.json")})
    media.scene(dest,specs)
    shutil.copyfile(SRC/"godot/exercise.gd",dest/"stage/exercise.gd")
    (dest/"Stand.cmd").write_text('@echo off\ncd /d "%~dp0"\nstart "" "runtime\\'+engine.GUI+
        '" --audio-driver Dummy --path "%~dp0stage" --script res://stage.gd\n',encoding="ascii")
    display={}
    for k,r in pipe.items.items():
        folder=dest/k
        folder.mkdir()
        report=r["trace"].value
        proof=dict(body=sha(r["glb"]),checks=report,collisions=r["collision"].value,
                   reopen=r["native"].value,views=r["visual"].value,
                   reused=r["isolation"].value if r["isolation"] else None)
        write(folder/"proof.json",proof)
        write(folder/"route.json",motion(r["plan"]))
        if r["isolation"]:
            shutil.copyfile(r["model"].path/"finish.json",folder/"finish.json")
        else:
            shutil.copyfile(r["master"].path/"body.blend",folder/"body.blend")
            for file in ("BaseColor.png","Normal.png","ORM.png"):
                shutil.copyfile(r["prepared"].path/file,folder/file)
        for file in r["media"].iterdir():
            if file.suffix in (".png",".mp4",".json"):
                shutil.copyfile(file,folder/file.name)
        s=r["plan"]["spec"]
        times={}
        progress=0.
        for clip,c in r["plan"]["clips"].items():
            times[media.TITLE.get(clip,clip)]=round(progress,5)
            progress+=c["duration"]
        display[k]=dict(title=r["title"],choice=s["choice"],id=s["id"],size=report["bounds"],
                        tri=report["triangles"],n=report["samples"],joins=report["joins"],phases=report["phases"],
                        peaks={name:report["worst"][name] for name in
                               ["pad_mm","mesh_sink_mm","strain","joint_fraction","link_slip_mm"]},
                        times=times,rate=s["rate"]["measure"],finish=bool(r["isolation"]))
    for item in ((pipe.group,gauge) if pair else ()):
        for file in item.path.iterdir():
            if file.suffix in (".png",".mp4",".json") and file.name not in ("takes.json","movie.json","exposure.json"):
                require(not (dest/file.name).exists(), "duplicate release file")
                shutil.copyfile(file,dest/file.name)
    template=(SRC/"gallery.html").read_text("utf8")
    page=template.replace("__CREATURE_DATA__",json.dumps({"models":display,"test":gauge.value["test"] if pair else None},
                          ensure_ascii=False).replace("<","\\u003c"))
    (dest/"index.html").write_text(page,encoding="utf-8")
    smoke(exe,dest)
    stamp=dict(token=token,summary=pipe.summary(),sources=pipe.pins,files=static_files(dest),code=fingerprint(FILES))
    write(dest/"release.json",stamp)
    check_release(dest)
    print("verified standalone",len(stamp["files"]),"files")
