"""Assemble the independent artwork review and its matching in-engine footage."""
import os,sys,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from body import *
from forge import engine,media
from forge.delivery import motion,smoke,static_files
from forge.io_core import key,sources
from forge.gltf import GLB

PLAYER=BASIS/"stage/stage.gd"
DRAWINGS=ART/"Creatures02/Kryazh04-Drawings"


def film(src,scratch):
    exe=engine.runtime(src.parent,Path("C:/Deepseek/_tools/godot-4.8"))
    dest=src/"media"
    dest.mkdir()
    scratch.mkdir()
    (scratch/"tmp").mkdir()
    shutil.copytree(src/"godot/stage",scratch/"stage")
    plan=read(src/"plan.json")
    report=read(src/"checks/report.json")
    media.scene(scratch,{"body":("Кряж 04",plan)})
    shutil.copyfile(PLAYER,scratch/"stage/stage.gd")
    shots=media.stills(plan,report)
    n=0
    for name,c in plan["clips"].items():
        angle={"Drive":"lane","TurnR":"high","Walk":"profile"}.get(name,"hero")
        for i in range(round(c["duration"]*30)):
            shots.append(media.view("body",name,i/30,angle,f"f{n:05}.jpg",
                        label="Кряж 04   ·   "+media.TITLE.get(name,"Теснение")))
            n+=1
    stats=media.capture(exe,scratch,dest,shots)
    result=media.encode(shutil.which("ffmpeg"),scratch,dest,n)
    write(dest/"proof.json",dict(movie=result,frames=len(stats)))
    print("GODOT FILM",len(stats),n)


def issue(src,beauty,out):
    info=read(src/"checks/report.json")
    fold=read(src/"checks/folds.json")
    require(info["samples"]==3583 and not info["errors"] and len(fold)>=30 and
            all(r["plate"]>0 and not r["folds"] for r in fold.values()),"gate")
    plan=read(src/"plan.json")
    require(not out.exists(),"choose a new destination")
    out.mkdir(parents=True)
    exe=engine.runtime(out,src.parent/"runtime")
    engine.prepare(exe,out,{"kryazh":src/"body.glb"},60)
    engine_dir=out/"stage"
    media.scene(out,{"kryazh":("Кряж 04",plan)})
    shutil.copyfile(PLAYER,engine_dir/"stage.gd")
    shutil.copyfile(BASE/"godot/exercise.gd",engine_dir/"exercise.gd")
    shutil.copyfile(BASIS/"Stand.cmd",out/"Stand.cmd")
    folder=out/"kryazh"
    folder.mkdir()
    for f in (src/"media").iterdir():
        if f.suffix in (".png",".json",".mp4"):
            shutil.copyfile(f,folder/f.name)
    for name in ("BaseColor.png","Normal.png","ORM.png","Height16.png","body.blend"):
        shutil.copyfile(src/name,folder/name)
    write(folder/"route.json",motion(plan))
    proof=dict(body=sha(src/"body.glb"),checks=info,collisions={"samples":info["samples"],
               "method":"area and edges every frame, selected BVH contacts under folds",
               "bvh_samples":len(fold)},folds=fold,reopen=read(src/"reopen.json"),
               views=read(src/"media/proof.json"),reused=None)
    write(folder/"proof.json",proof)
    for i,name in enumerate(["portrait","side","face","top","rear"]):
        shutil.copyfile(beauty/f"{i}.png",out/(name+".png"))
    shutil.copyfile(beauty/"Sculpt.blend",folder/"Sculpt.blend")
    for path in [REFERENCE,DRAWINGS/"views.png",DRAWINGS/"profile.png"]:
        shutil.copyfile(path,out/path.name)
    for i in ["hero","profile","front","high","warm","silhouette","field","far","action"]:
        shutil.copyfile(BASIS/"kryazh"/(i+".png"),out/("old_"+i+".png"))
    shutil.copyfile(HERE/"review.html",out/"index.html")
    smoke(exe,out)
    summary=dict(kryazh=dict(glb=proof["body"],poses=info["samples"],joins=info["joins"],
                 clips=info["clips"],reused_motion=False,proof=key(proof)))
    locks={"DI-0010@drawing01":{"art":sha(REFERENCE)}}
    sources(locks)
    write(out/"release.json",dict(files=static_files(out),summary=summary,sources=locks))
    print("PACK_OK",sha(out/"release.json"))


if __name__=="__main__":
    f={"film":film,"issue":issue}[sys.argv[1]]
    f(*(Path(x).resolve() for x in sys.argv[2:]))
