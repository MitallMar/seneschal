"""Final stand from outside the lab. Only exported actors, portable Godot and view controls."""
from pathlib import Path
import sys,shutil,time,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *

def live(work,dest,items):
    out=dest/"Show"
    runtime=dest/"godot"
    stage=out/"stage"
    if not stage.exists():
        stage.mkdir(parents=True)
        (out/"tmp").mkdir()
        runtime.mkdir()
        for f in (work/"godot").glob("*.exe"):
            shutil.copyfile(f,runtime/f.name)
        (runtime/"_sc_").touch()
        shutil.copyfile(HERE.parent/"workshop/project.godot",stage/"project.godot")
        for key in items:
            shutil.copyfile(dest/key/"v01"/(key+".glb"),stage/(key+".glb"))
        engine(exe(dest),out,"first",["--headless","--import"])
        for key in items:
            f=stage/(key+".glb.import")
            txt=f.read_text()
            assert txt.count("_subresources={}")==1 and 'animation/fps=30' in txt
            txt=txt.replace("_subresources={}",'_subresources={\n"nodes": {\n"PATH:AnimationPlayer": {\n"optimizer/enabled": false\n}\n}\n}')
            txt=txt.replace("meshes/generate_lods=true","meshes/generate_lods=false")
            txt=txt.replace("animation/remove_immutable_tracks=true","animation/remove_immutable_tracks=false")
            f.write_text(txt,encoding="utf-8")
            old=int(time.time())-80
            for p in (f,stage/(key+".glb")):
                os.utime(p,(old,old))
        engine(exe(dest),out,"exact",["--headless","--import"])
    for key,folder in items.items():
        name=key+".glb"
        assert digest(stage/name)==digest(dest/key/"v01"/name)==read(folder/"proof.json")["sha"]
        profile=(stage/(name+".import")).read_text()
        assert '"optimizer/enabled": false' in profile and "animation/remove_immutable_tracks=false" in profile
    configure(out,items)
    engine(exe(dest),out,"launch",["--headless","--quit-after","6"])
    exercise(dest,out,out/"qa",items)
    jobs=[job("K03","Bury",25,"Kolun.png",22,26,1.,0,True,True),
          job("K03","Bury",47,"Stuck.png",-46,24,1.,1,True,True),
          job("K04","Close",32,"Gate.png",23,25,1.,0,True,True),
          job("K04","TurnL",131,"Lane.png",0,57,1.,0,True,True)]
    shoot(dest,out,out/"qa","K03",jobs,"1440x900","screen")
    for f in ("cast.json","project.godot","viewer.gd","hall.tscn","floor.gdshader"):
        txt=(stage/f).read_text(encoding="utf-8")
        assert "_work/" not in txt and "C:/" not in txt and "http://" not in txt
    print("STAND_OK",len(items))

def web(dest):
    text=(HERE/"index.html").read_text(encoding="utf-8")
    fields={}
    for key in ("K03","K04"):
        path=dest/key/"v01"
        data=read(path/"proof.json")
        fields[key]=dict(shots=read(path/"chapters.json"),n=data["samples"],
                         clips=len(data["clips"]),joints=len(data["seams"]),tri=data["triangles"],
                         slip=data["max_slip_mm"],height=data["max_height_mm"])
    (dest/"index.html").write_text(text.replace("__CASES__",json.dumps(fields,ensure_ascii=False)),encoding="utf-8")

if __name__=="__main__":
    work=Path(sys.argv[1])
    dest=Path(sys.argv[2])
    if "--stage" in sys.argv:
        live(work,dest,{"K03":work/"K03"/sys.argv[3],"K04":work/"K04"/sys.argv[4]})
    if "--web" in sys.argv:
        web(dest)
