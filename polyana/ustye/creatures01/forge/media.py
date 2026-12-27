"""Scripted Godot takes, full movie read-back and bounded evidence for the reviewer."""
from pathlib import Path
import math
import shutil
import subprocess as sp
import cv2
import numpy as np
from PIL import Image, ImageChops
from .engine import invoke, prepare
from .io_core import SRC, read, require, run, sha, write

SIZE=(1280,720)
FPS=30
ANGLES=["hero","front","profile","back","right","high","bottom"]
TITLE={"Idle":"Стойка","Walk":"Шаг","TurnL":"Поворот влево","TurnR":"Поворот вправо",
       "Brace":"Упор","Drive":"Разбег","Strike":"Удар и выход","Lift":"Подхват и сброс"}


def scene(out, specs):
    dest=out/"stage"
    shutil.copyfile(SRC/"godot/stage.gd",dest/"stage.gd")
    config={"models":{}}
    for model,(title,plan) in specs.items():
        name=model+".json"
        write(dest/name,plan)
        config["models"][model]={"title":title,"plan":name}
    write(dest/"config.json",config)


def exposure(path):
    with Image.open(path) as im:
        require(im.size==SIZE, "frame resolution")
        array=np.asarray(im.convert("RGB"),float)
    require(array.std()>2., "blank frame "+path.name)
    return dict(mean=round(float(array.mean()),3),sigma=round(float(array.std()),3),
                clipped=round(float((array.min(axis=-1)>250).mean()),6))


def capture(exe, scratch, out, takes):
    require(len({x["file"] for x in takes})==len(takes)>0,"take list")
    plan=scratch/"takes.json"
    write(plan,takes)
    write(out/"takes.json",takes)
    invoke(exe,scratch,"capture",["--position","15000,15000","--disable-vsync","--resolution","320x180",
                                  "--script","res://stage.gd","--",plan.as_posix()],
           "CREATURE_CAPTURE_OK "+str(len(takes)))
    stats={}
    for take in takes:
        file=take["file"]
        if file.endswith(".png"):
            stats[file]=exposure(scratch/file)
            shutil.copyfile(scratch/file,out/file)
    require(stats and stats[next(iter(stats))]["clipped"]<.02,"exposure")
    write(out/"exposure.json",stats)
    return stats


def encode(ffmpeg,scratch,out,n,mode="movie"):
    expected={f"f{i:05}.jpg" for i in range(n)}
    require({p.name for p in scratch.glob("f*.jpg")}==expected, "missing film frames")
    for frame in sorted(expected):
        with Image.open(scratch/frame) as source:
            require(source.size==SIZE,f"frame resolution {frame} {source.size}")
    video=out/(mode+".mp4")
    run([ffmpeg,"-nostdin","-hide_banner","-loglevel","error","-framerate",FPS,"-i",scratch/"f%05d.jpg",
         "-an","-c:v","libx264","-preset","fast","-crf",16,"-pix_fmt","yuv420p","-threads",5,
         "-movflags","+faststart",video],out/"encode.log")
    cap=cv2.VideoCapture(str(video))
    require(cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-FPS)<.01,"film rate")
    max_delta=0.
    changes=[]
    prev=None
    for i in range(n):
        ok,frame=cap.read()
        require(ok and frame is not None and frame.shape[:2]==SIZE[::-1], f"film read {i}")
        thumb=cv2.resize(frame,(160,90),interpolation=cv2.INTER_AREA)
        if prev is not None:
            changes.append(float(cv2.absdiff(thumb,prev).mean()))
        prev=thumb
        if not i%15 or i==n-1:
            raw=np.fromfile(scratch/f"f{i:05}.jpg",np.uint8)
            src=cv2.imdecode(raw,cv2.IMREAD_COLOR)
            max_delta=max(max_delta,float(cv2.absdiff(frame,src).mean()))
    require(not cap.read()[0] and max_delta<7. and np.median(changes)>.04, "film corrupt or still")
    cap.release()
    result=dict(frames=n,fps=FPS,seconds=round(n/FPS,3),max_mae=round(max_delta,4),
                median_delta=round(float(np.median(changes)),4),sha256=sha(video))
    write(out/"movie.json",result)
    return result


def view(model,clip,t,angle,file,**kw):
    return dict(id=model,clip=clip,time=float(t),view=angle,file=file,**kw)


def stills(plan,proof,model="body"):
    action=plan["spec"]["action"]
    clip=action["clip"]
    fps=plan["spec"]["rate"]["bake"]
    hz=plan["spec"]["rate"]["measure"]
    shots=[view(model,"Idle",0,v,v+".png") for v in ("hero","front","profile","high","warm","silhouette","field","far")]
    shots.extend(view(model,"Idle",0,v,"plain_"+v+".png",clay=True) for v in ANGLES)
    for k,i in action["events"].items():
        shots.append(view(model,clip,i/fps,"hero","event_"+k+".png"))
    shots.append(view(model,clip,action["events"].get("hit",action["events"].get("top"))/fps,"profile","action.png"))
    for test in ("mesh_sink_mm","pad_mm","strain","link_slip_mm","joint_fraction"):
        row=proof["worst"][test]
        shots.append(view(model,row["clip"],row["sample"]/hz,"profile" if test!="joint_fraction" else "hero","worst_"+test+".png"))
        if "pair" in row:
            i,j=row["pair"]
            other=i if row["sample"]==j else j
            shots.append(view(model,row["clip"],other/hz,"profile","other_"+test+".png"))
    return shots


def single(exe,ffmpeg,out,scratch,engine,plan,proof,title):
    scratch.mkdir()
    (scratch/"tmp").mkdir()
    shutil.copytree(engine/"stage",scratch/"stage")
    scene(scratch,{"body":(title,plan)})
    takes=stills(plan,proof)
    n=0
    for clip,c in plan["clips"].items():
        camera={"Drive":"lane","TurnR":"high","Walk":"profile"}.get(clip,"hero")
        for i in range(round(c["duration"]*FPS)):
            takes.append(view("body",clip,i/FPS,camera,f"f{n:05}.jpg",label=title+"   ·   "+TITLE.get(clip,clip)))
            n+=1
    stats=capture(exe,scratch,out,takes)
    result=encode(ffmpeg,scratch,out,n)
    require(stats["silhouette.png"]["sigma"]>20 and stats["hero.png"]!=stats["warm.png"],"lighting control")
    return dict(frames=len(stats),movie=result)


def rejected(exe,out,scratch,engine,plan,rows):
    """Only for a rejected run that has valid imported poses. Never make a success receipt."""
    cases={}
    for r in rows:
        if r["test"] not in cases or cases[r["test"]]["value"]<r["value"]:
            cases[r["test"]]=r
    scratch.mkdir()
    (scratch/"tmp").mkdir()
    shutil.copytree(engine/"stage",scratch/"stage")
    scene(scratch,{"body":("Контроль",plan)})
    hz=plan["spec"]["rate"]["measure"]
    takes=[view("body",v["clip"],v["sample"]/hz,"profile","fault_"+k+".png") for k,v in cases.items()]
    capture(exe,scratch,out,takes)
    return sorted(cases)


def compare_color(base,finish):
    def delta(f):
        with Image.open(base/f) as a, Image.open(finish/f) as b:
            return float(np.mean(np.asarray(ImageChops.difference(a.convert("RGB"),b.convert("RGB")))))
    d={k:delta(k) for k in ("hero.png","front.png","warm.png","plain_hero.png","silhouette.png")}
    require(min(d["hero.png"],d["front.png"],d["warm.png"])>.5 and max(d["plain_hero.png"],d["silhouette.png"])<.05,
            f"appearance isolation {d}")
    return d


def family(exe,ffmpeg,out,scratch,models,reference):
    scratch.mkdir()
    paths={k:item["glb"] for k,item in models.items()}
    row={k:(item["title"],item["plan"]) for k,item in models.items()}
    fps=next(iter(models.values()))["plan"]["spec"]["rate"]["bake"]
    require(all(x["plan"]["spec"]["rate"]["bake"]==fps for x in models.values()),"mixed import settings")
    paths["previous"]=reference
    row["previous"]=("Таран · v01",{"clips":{}})
    prepare(exe,scratch,paths,fps)
    scene(scratch,row)
    takes=[view("previous","M3_Stand",0,"hero","previous.png")]
    for model in models:
        takes.append(view(model,"Idle",0,"hero",model+".png"))
    a,b=list(models)[:2]
    takes.append(view(a,"Idle",0,"pair","pair.png",other=b))
    takes.append(view(a,"Idle",0,"pair","before_after.png",other="previous",clip2="M3_Stand"))
    n=0
    # Compare homologous actions and each unique organ in the same fixed pair camera.
    for left,right,caption in [("Idle","Idle","Соляная арка    /    Лобачи"),
                               ("Walk","Walk","Шаг    ·    перенос опор"),
                               ("TurnL","TurnL","Разворот    ·    60°"),
                               ("Brace","Brace","Упор    ·    передние лапы расходятся"),
                               ("Drive","Drive","Разбег    ·    камера следует за каждой моделью"),
                               (models[a]["plan"]["spec"]["action"]["clip"],models[b]["plan"]["spec"]["action"]["clip"],
                                "Таран    /    Поддевала")]:
        duration=max(models[a]["plan"]["clips"][left]["duration"],models[b]["plan"]["clips"][right]["duration"])
        for i in range(round(duration*FPS)):
            takes.append(view(a,left,i/FPS,"pair",f"f{n:05}.jpg",other=b,clip2=right,label=caption))
            n+=1
    stats=capture(exe,scratch,out,takes)
    for k,item in models.items():
        with Image.open(out/(k+".png")) as actual,Image.open(item["media"]/"hero.png") as control:
            mae=float(np.asarray(ImageChops.difference(actual.convert("RGB"),control.convert("RGB"))).mean())
            require(mae<.05, f"stand pose {k} disagrees with control {mae}")
    result=encode(ffmpeg,scratch,out,n,"family")
    write(out/"comparison.json",{"source":"DI-0008@v01/glb","camera":"hero","frame":0,
                                 "shots":stats,"old_sha256":sha(reference)})
    return dict(frames=len(stats),movie=result)
