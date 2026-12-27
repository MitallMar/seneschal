"""Local-only commissioning of a new M3 form. See task.txt for the authoring contract."""
from pathlib import Path
import argparse, json, os, re, shutil, subprocess as sp, sys, time, traceback
HOME=Path(__file__).resolve().parent
BASE=HOME.parent/"creatures01"
sys.path[:0]=[str(HOME),str(BASE/"auto"),str(BASE)]
import cycle
from guard import parsed,ATTR,require
from forge.io_core import read,write,key,sha,sources
from forge.card import merge
ROOT=Path("C:/Polyana/_work/Ustye/Creatures02")
SLOT={"design.py":60000,"variant.json":12500}
KIT=["actions.py","surface.py","sculpt.py","forearm.py","pigment.py"]
ATTEMPTS=6
LIMIT=5400
STAMP="Кряж · автономная сборка"
PIN="DI-0010@drawing01"


def edit(file,old,new):
    s=file.read_text("utf8")
    require(s.count(old)==1,"factory interface changed: "+old[:42])
    file.write_text(s.replace(old,new),encoding="utf-8")


def factory(root,design):
    """Compile in a separate tree. No worker path is put on the import path."""
    s=root/"polyana/ustye/creatures01"
    shutil.copytree(BASE,s,ignore=shutil.ignore_patterns("auto","__pycache__"))
    for rel in ("workshop/engine.py","library/catalog/DI-0010.json"):
        dst=s.parent/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(BASE.parent/rel,dst)
    card=read(s/"cards/m3.json")
    variant=read(design/"variant.json")
    require(variant["id"]=="DI-0010" and variant["title"]=="Кряж" and variant["source"]==PIN,"ID or source")
    require(not set(variant)&{"limits","axes","rate","translation_m","contacts","family","adapter","clips_extra"},"protected contract")
    cfg=merge(card["common"],variant)
    require(set(cfg["clips"])==set(card["common"]["clips"]) and cfg["action"]["clip"]=="Push" and
            set(cfg["action"]["events"])>={"hit","clear"},"expected six inherited clips and Push")
    require(cfg["look"]["side"]==2048 and cfg["tool"]["type"]=="plate" and cfg["trigger"]["low"]<=.31,"look/tool/low")
    require(cfg["size"]["height"]==2.43 and cfg["size"]["length"]==4.12,"target size in metres")
    require(all(row[1:]==card["common"]["clips"][k][1:] and 12<=row[0]<=480 for k,row in cfg["clips"].items())
            and 144<=cfg["action"]["frames"]<=480,"clip states/duration")
    require(set(cfg["travel"])=={"Walk","TurnL","TurnR","Drive","Push"},"travel slots")
    card["variants"]={"kryazh":variant}
    write(s/"cards/m3.json",card)
    original=read(s.parent/"library/catalog/DI-0010.json")
    ref,=[f for v in original["versions"] if v["rev"]=="drawing01" for f in v["files"] if f["slot"]=="art"]
    locks={PIN:{"art":ref["sha256"]}}
    sources(locks)
    write(s/"sources.json",locks)
    f=s/"forge"
    parsed((design/"design.py").read_text("utf-8-sig"))
    for p in (design/"design.py",HOME/"guard.py",HOME/"extension.py"):
        shutil.copyfile(p,f/p.name)
    edit(f/"card.py",'expected={"wedge":','expected={"plate":("Push",{"wide_plate","twin_humps"}),"wedge":')
    edit(f/"forearm.py",'require(tool["type"]=="wedge",','require(tool["type"] in ("wedge","plate"),')
    edit(f/"plan.py","from .forearm import Forearm\nfrom .sculpt import create","from .extension import Actor as Forearm,create")
    edit(f/"pigment.py","    col*=tint[...,None]","    from .extension import finish\n    col,height,rough,ao=finish(chart,look,u,v,col,height,rough,ao)\n    col*=tint[...,None]")
    edit(f/"score.py",'    report["tool"]=check_shape(meta,p,labels)','    from .extension import measure,check_push\n    report["tool"]=measure(meta,p,labels)')
    edit(f/"score.py","points=tool(gate,meta,name,t,m,r,p,labels,low)","points=check_push(gate,meta,name,t,m,r,p,labels,low)")
    edit(f/"pipeline.py",'PLAN=["forge/"+x+', 'PLAN=["forge/design.py","forge/guard.py","forge/extension.py"]+["forge/"+x+')
    edit(s/"blender/crossings.py",'    if slot[0] in ("scoop"', '    if slot[0]=="hump":return "mantle"\n    if slot[0] in ("plate","scoop"')
    edit(f/"media.py",'TITLE={"Idle":','TITLE={"Push":"Теснение","Idle":')
    edit(s/"godot/stage.gd",'var labels = {"Idle":','var labels = {"Push":"Теснение","Idle":')
    edit(s/"godot/stage.gd","    camera.size=field",'''    if mode!="field" and mode!="far":
        field*=1.53
        aim.y*=1.47
    camera.size=field''')
    edit(s/"godot/stage.gd","camera.position=aim+dir.normalized()*14.","camera.position=aim+dir.normalized()*22.")
    edit(s/"gallery.html",'const note="Разбег. Наибольшее','const note=peak.clip+". Наибольшее')
    return s


def fault(output,root):
    lines=[]
    for s in output.splitlines():
        if re.search(r"(?:Error|Exception|FAILED|Assertion):",s):
            lines.append(s.partition(":")[2].strip())
        elif "<design>" in s:
            lines.append(s.strip())
    for name in ("report.json","crossings.json"):
        for p in (root/"cache/data").glob("*/"+name):
            d=read(p)
            if name=="report.json":
                errors=d.get("errors",[])
                worst={}
                for x in errors:
                    if x["test"] not in worst or x["value"]>worst[x["test"]]["value"]:
                        worst[x["test"]]=x
                lines+=["peak "+str(x) for x in worst.values()]
            else:
                if d.get("self_rest"):
                    lines+=["self_rest "+str(d["self_rest"][:8])]
                for k,v in d.get("clips",{}).items():
                    if v["crossings"]:
                        lines.append(k+" "+str({p:max(rows,key=lambda x:x[1]) for p,rows in v["crossings"].items()}))
    msg="\n".join(lines)
    msg=re.sub(r"[a-zA-Z]:[\\/][^\n]*","<local>",msg)
    msg=re.sub(r"\b[a-f0-9]{32,}\b","<hash>",msg)
    return msg[:2100]


def check(root,design):
    target=root/"final"
    try:
        s=factory(root,design)
    except (ValueError,SyntaxError,KeyError,TypeError,IndexError) as e:
        return False,type(e).__name__+" "+str(e)[:280]
    cmd=[sys.executable,"-I","-B","-X","utf8",s/"make.py","--one","kryazh","--work",root/"cache","--deliver",target]
    env={k:v for k,v in os.environ.items() if not re.search("KEY|TOKEN|PASSWORD|SECRET|SESSION|CODEX_THREAD",k,re.I)}
    with (root/"runner.log").open("xb") as log:
        proc=sp.run(cmd,stdout=log,stderr=sp.STDOUT,cwd=root,env=env,timeout=430,creationflags=cycle.HIDDEN)
    output=(root/"runner.log").read_text("utf8",errors="replace")
    if proc.returncode:
        reason=fault(output,root)
        require(reason and "Godot ·" not in reason and "film corrupt" not in reason and "encode.log" not in reason,
                "local runner failure, inspect terminal log")
        return False,reason
    require("PASS " in output and "verified standalone" in output,"missing completion")
    proof=read(target/"kryazh/proof.json")
    r=proof["checks"]
    require(not r["errors"] and r["samples"]==proof["collisions"]["samples"] and r["clips"]==7 and r["joins"]==29,
            "incomplete final proof")
    return True,dict(clips=r["clips"],poses=r["samples"],joins=r["joins"],receipt=sha(target/"release.json"))


def setup(job):
    worker=cycle.prepare(STAMP)
    write(job/"local.json",dict(worker=str(worker)))
    kit=worker/"kit"
    kit.mkdir()
    for f in KIT:
        shutil.copyfile(BASE/"forge"/f,kit/f)
    shutil.copyfile(BASE/"cards/m3.json",kit/"m3.json")
    (kit/"attributes.txt").write_text(" ".join(ATTR),encoding="utf8")
    shutil.copyfile(cycle.TOOLS/"direct.yml",job/"direct.yml")
    sp.run([sys.executable,"-I","-B","-X","utf8",cycle.TOOLS/"vision02/live/challenge.py",job,"ask"],
           stdout=sp.DEVNULL,check=True)
    shutil.copyfile(job/"trial/sample.png",kit/"sample.png")
    return worker


def dispatch(job):
    start=time.monotonic()
    worker=setup(job)
    cycle.ALLOWED=SLOT
    before=cycle.snapshot(worker)
    write(job/"before.json",before)
    prompt=(HOME/"task.txt").read_text("utf-8")
    question=("This is the delivery check for the Kryazh production task in this session. Use your image "
              "view or file read tool on kit/sample.png, inspect the picture visually. No OCR, no commands, "
              "no file changes, no other files. Return only JSON with code (top line as string) and shapes "
              "(left-to-right list of four [lowercase English color, lowercase English shape] pairs). "
              "If there is no image, say NO_IMAGE. The job itself follows automatically regardless.")
    sid,u=cycle.launch(job,worker,0,None,question,250,turn_limit=240,route="direct")
    usage=[u]
    answer=json.loads((job/"turn0.jsonl").read_text("utf8").splitlines()[-1]).get("text","")
    expected=read(job/"verifier/expected.json")
    try:
        got=json.loads(answer[answer.index("{"):answer.rindex("}")+1])
    except ValueError:
        got={}
    receipt={"code":got.get("code")==expected["code"],"shapes":got.get("shapes")==expected["shapes"],
             "no_image":"NO_IMAGE" in answer}
    write(job/"vision.json",receipt)
    for i in range(1,ATTEMPTS+1):
        left=LIMIT-(time.monotonic()-start)
        require(left>500,"time cap")
        sid,u=cycle.launch(job,worker,i,sid,prompt,left-440,turn_limit=1650,route="direct")
        usage.append(u)
        after=cycle.snapshot(worker)
        require({k:v for k,v in after.items() if k not in SLOT}==before,"worker directory scope")
        root=job/f"try{i}"
        design=root/"design"
        design.mkdir(parents=True)
        for f in SLOT:
            if f in after:
                shutil.copyfile(worker/f,design/f)
                require(sha(design/f)==after[f],"concurrent edit")
        if set(SLOT)<=after.keys():
            ok,detail=check(root,design)
        else:
            ok,detail=False,"missing "+str(set(SLOT)-after.keys())
        write(root/"outcome.json",dict(passed=ok,detail=detail))
        cost=sum(x["nano_usd"] for x in usage)
        if ok or i==ATTEMPTS or cost>.35*1e9 or u["partial"]:
            return dict(state="ready" if ok else "rejected",attempts=i,detail=detail,usage=usage,vision=receipt,
                        seconds=round(time.monotonic()-start,1),nano_usd=cost)
        prompt=("Same task and files. Automated acceptance did not pass. Fix the two files autonomously, no commands. "
                f"Return READY once saved. Remaining submissions: {ATTEMPTS-i}. Controller diagnostics follow.\n"+detail)
    raise RuntimeError("limit")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("key")
    parser.add_argument("--run",action="store_true")
    args=parser.parse_args()
    require(re.fullmatch("[a-z][a-z0-9-]{2,36}",args.key),"job key")
    job=ROOT/args.key
    if job.exists():
        print(read(job/"result.json") if (job/"result.json").exists() else "reserved")
        require(not args.run,"already allocated")
        return
    if not args.run:
        print("not submitted")
        return
    job.mkdir(parents=True)
    try:
        result=dispatch(job)
    except Exception as e:
        (job/"terminal.log").write_text(traceback.format_exc(),encoding="utf8")
        result=dict(state="stopped",reason=type(e).__name__+" "+str(e)[:180])
    write(job/"result.json",result)
    print(json.dumps({k:v for k,v in result.items() if k!="usage"},ensure_ascii=False))
    if result["state"]!="ready":
        raise SystemExit(1)


if __name__=="__main__":
    main()
