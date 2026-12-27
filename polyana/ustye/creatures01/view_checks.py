"""Check window independence and diagnostics on copies of a successful single-form run."""
import os
from pathlib import Path
import shutil
import sys
os.environ["OPENBLAS_NUM_THREADS"]="1"
sys.path.insert(0,str(Path(__file__).resolve().parent))
from challenge import inputs
from forge import engine, media, score
from forge.io_core import SRC, read, require, sha, write


def test(work,job,target):
    root=work.resolve()
    target=target.resolve()
    require(not target.is_relative_to(root) and not target.is_relative_to(SRC),"use separate test folder")
    src=inputs(root,job)
    target.mkdir(parents=True)
    spec=target/"test"
    shutil.copytree(src["geometry"],spec)
    plan=read(spec/"plan.json")
    # Tighten only the limit, retaining the actual imported motion as the input.
    plan["spec"]["limits"]["slip_mm"]=.1
    write(spec/"plan.json",plan)
    report=target/"rejected"
    try:
        score.audit(spec,src["blender"]/"body.glb",src["godot"],report)
    except ValueError as exc:
        require("deviations" in str(exc),"wrong test failure "+str(exc))
    else:
        raise AssertionError("ignored slip")
    errors=read(report/"report.json")["errors"]
    stage=target/"proof"
    exe=root/"runtime"/engine.EXE
    kinds=media.rejected(exe,report,stage,src["godot"],plan,errors)
    require("pad_mm" in kinds,"lost witness")
    frame=next(x for x in read(report/"takes.json") if x["file"]=="fault_pad_mm.png")
    worst=max((r for r in errors if r["test"]=="pad_mm"),key=lambda x:x["value"])
    require(frame["clip"]==worst["clip"] and
            abs(frame["time"]*plan["spec"]["rate"]["measure"]-worst["sample"])<1e-6,"wrong failure frame")
    shutil.copyfile(SRC/"godot/resize_test.gd",stage/"stage/resize_test.gd")
    shots=[media.view("body","Idle",0,"hero",f"same{i}.png") for i in range(24)]
    write(target/"takes.json",shots)
    engine.invoke(exe,stage,"resize",["--position","15000,15000","--disable-vsync","--resolution","320x180",
              "--script","res://resize_test.gd","--",(target/"takes.json").as_posix()],"CREATURE_CAPTURE_OK 24")
    logs=(stage/"resize.out").read_text("utf8")
    require(logs.count("RESIZE ")==5,"missed resize")
    require(len({sha(target/x["file"]) for x in shots})==1,"capture instability")
    stats=media.exposure(target/"same0.png")
    require(inputs(root,job)==src,"changed control")
    print("PASS",len(errors),"exceedances",kinds,"five resizes, 24 identical frames",stats)


if __name__=="__main__":
    test(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]))
