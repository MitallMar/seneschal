"""One visual pass with an explicit immutable allowlist of approved stills. No outbound asset discovery."""
from pathlib import Path
import sys
import ast
import json
import re
import shutil
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runner
from runner import ROOT,BASE,HOME,SLOT,ATTEMPTS,LIMIT,KIT,ATTR,cycle,check,key,read,sha,write,require
from forge.io_core import ART, LIB
from verify import verify

CONTROL=ART/"Creatures02/Kryazh01"
FAMILY=ART/"Creatures01/v02"
CTRL_HASH="286dc2f8a11a421cab8341c2dee71ae6a4b1e5b92908a5daa589c48ff56ceede"
FAMILY_HASH="6d25c742b971b6c8bca91b984d53f2290d5c2845c4fddece6b642a7a42c8eeb7"
JOB=ROOT/"kryazh-art01"


def images():
    from PIL import Image
    verify(CONTROL,CTRL_HASH)
    verify(FAMILY,FAMILY_HASH)
    v,=[v for v in read(LIB/"DI-0010.json")["versions"] if v["rev"]=="drawing01"]
    picture,=[f for f in v["files"] if f["slot"]=="art"]
    target=ART/"ShiftI26/20-motion/ready/M3/семейство/v01/03.png"
    require(sha(target)==picture["sha256"] and target.resolve()==(ART/picture["path"]).resolve(),"drawing lock")
    files={"target":target,"taran":FAMILY/"taran/hero.png","scoop":FAMILY/"scoop/hero.png",
           **{k:CONTROL/"kryazh"/(k+".png") for k in ("hero","profile","high","front")}}
    for p in files.values():
        with Image.open(p) as im:
            require(im.format=="PNG" and not set(im.info)-{"srgb","gamma","dpi"},"unexpected PNG metadata")
    return files


def unchanged(design):
    def motion(f):
        return {x.name:ast.dump(x) for x in ast.parse(f.read_text("utf-8-sig")).body
                if isinstance(x,ast.FunctionDef) and x.name in ("motion","push_foot")}
    require(motion(design/"design.py")==motion(HOME/"received/design.py"),"restore the two motion functions exactly")
    def rig(f):
        return {k:v for k,v in read(f).items() if k not in ("look","tool","choice")}
    require(rig(design/"variant.json")==rig(HOME/"received/variant.json"),"preserve rig and action card, edit look and tool only")
    require(sha(design/"design.py")!=sha(HOME/"received/design.py"),"the design must change")


def submit():
    files=images()
    start=time.monotonic()
    JOB.mkdir(parents=True)
    worker=cycle.prepare("Кряж · художественная проба по семи видам")
    write(JOB/"local.json",dict(worker=str(worker)))
    kit=worker/"kit"
    kit.mkdir()
    for f in KIT:
        shutil.copyfile(BASE/"forge"/f,kit/f)
    shutil.copyfile(BASE/"cards/m3.json",kit/"m3.json")
    (kit/"attributes.txt").write_text(" ".join(ATTR),encoding="utf8")
    shutil.copyfile(cycle.TOOLS/"direct.yml",JOB/"direct.yml")
    for f in SLOT:
        shutil.copyfile(HOME/"received"/f,worker/f)
    for k,p in files.items():
        dest=kit/(k+".png")
        shutil.copyfile(p,dest)
        require(sha(dest)==sha(p),"image copy")
    cycle.ALLOWED=SLOT
    before=cycle.snapshot(worker)
    write(JOB/"before.json",before)
    ask=("You are the artist in an isolated 3D asset workshop. First inspect exactly seven still images "
         "with read_image, each once, use the following paths: "+", ".join("kit/"+k+".png" for k in files)+
         ". target is the drawing of Kryazh. taran and scoop are smaller family relatives, not the target. "
         "hero, profile, high, front are the ACTUAL model to improve. State your own visual diagnosis and "
         "the strongest three changes in Russian. Ground each in directly observed visual differences. "
         "No command execution. Do not edit any file in this turn. Next turn automatically requests implementation.")
    sid,u=cycle.launch(JOB,worker,0,None,ask,850,turn_limit=820,route="direct")
    usage=[u]
    events=[json.loads(line) for line in (JOB/"turn0.jsonl").read_text("utf8").splitlines()]
    calls={e["callId"]:Path(e["input"]["file_path"]).stem for e in events if e["type"]=="tool_call" and e["tool"]=="read_image"}
    seen={calls[e["callId"]] for e in events if e["type"]=="tool_result" and e["status"]=="completed" and e["callId"] in calls}
    write(JOB/"vision.json",dict(count=len(seen),seen=sorted(seen)))
    require(seen==set(files) and cycle.snapshot(worker)==before,"incomplete image delivery or early edits")
    prompt=(HOME/"art.txt").read_text("utf8")+"\n"+(HOME/"task.txt").read_text("utf8").replace(
        "Do not request private assets, photos, model data or videos.","")
    prompt+="\nYou have already inspected the images in this session. Implement the revision now using those observations."
    for i in range(1,ATTEMPTS+1):
        left=LIMIT-(time.monotonic()-start)
        require(left>500,"time cap")
        sid,u=cycle.launch(JOB,worker,i,sid,prompt,left-440,turn_limit=1650,route="direct")
        usage.append(u)
        after=cycle.snapshot(worker)
        require(set(after)==set(before) and all(after[k]==v for k,v in before.items() if k not in SLOT),"worker scope")
        root=JOB/f"try{i}"
        design=root/"design"
        design.mkdir(parents=True)
        for f in SLOT:
            shutil.copyfile(worker/f,design/f)
            require(sha(design/f)==after[f],"concurrent edit")
        try:
            unchanged(design)
        except (ValueError,SyntaxError) as err:
            ok,detail=False,str(err)[:160]
        else:
            ok,detail=check(root,design)
        write(root/"outcome.json",dict(passed=ok,detail=detail))
        cost=sum(x["nano_usd"] for x in usage)
        if ok or i==ATTEMPTS or cost>.35*1e9 or u["partial"]:
            return dict(state="ready" if ok else "rejected",attempts=i,detail=detail,usage=usage,images=len(seen),
                        seconds=round(time.monotonic()-start,1),nano_usd=cost)
        prompt=("Same artistic assignment and permissions. Fix the two files autonomously, no commands. "
                f"Return READY once saved. Remaining submissions: {ATTEMPTS-i}. Controller diagnostics follow.\n"+detail)


if __name__=="__main__":
    if JOB.exists():
        print(read(JOB/"result.json")["state"] if (JOB/"result.json").exists() else "reserved")
        raise SystemExit(0)
    if sys.argv[1:]!=["--approved-stills"]:
        print("No call. Approved set available:",len(images()))
        raise SystemExit(0)
    try:
        result=submit()
    except Exception as e:
        if not JOB.exists():
            raise
        import traceback
        (JOB/"terminal.log").write_text(traceback.format_exc(),encoding="utf8")
        result=dict(state="stopped",reason=type(e).__name__+" "+str(e)[:160])
    write(JOB/"result.json",result)
    print(json.dumps({k:v for k,v in result.items() if k!="usage"},ensure_ascii=False))
    raise SystemExit(0 if result["state"]=="ready" else 1)
