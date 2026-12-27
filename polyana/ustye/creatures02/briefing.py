"""Fresh official Direct session for one authorised, closed-loop visual workshop."""
from pathlib import Path
import json
import shutil
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from runner import ROOT,BASE,HOME,KIT,ATTR,SLOT,cycle,read,sha,write,require
from art import images,ART,verify

JOB=ROOT/"kryazh-studio01"
CONTROL=ART/"Creatures02/Kryazh02"
REF="70b059f57c719bf6596d869544442de25855c2bc60042bccaed4d8a8909c56bd"
SKILLS=HOME.parents[1]/"codex-skills/packages"
DOCS=[x+"/SKILL.md" for x in ("dolya-art","character-experiment","character-visual-qa","creature-workshop")]+[
      "character-experiment/references/profile.md","character-experiment/references/compare.md",
      "character-visual-qa/references/surface.md"]


def session(n,worker,sid,prompt,timeout=1400):
    return cycle.launch(JOB,worker,n,sid,prompt,timeout,turn_limit=timeout,route="direct")


def events(n):
    return [json.loads(l) for l in (JOB/f"turn{n}.jsonl").read_text("utf8").splitlines() if l.strip()]


def reads(n,worker,tool):
    calls={}
    ok=set()
    for e in events(n):
        if e["type"]=="tool_call" and e["tool"]==tool:
            rel=str(e["input"].get("file_path",""))
            path=(worker/rel).resolve()
            if path.is_relative_to(worker):
                calls[e["callId"]]=path.relative_to(worker).as_posix()
        if e["type"]=="tool_result" and e["status"]=="completed" and e["callId"] in calls:
            ok.add(calls[e["callId"]])
    return ok


def setup():
    require(not JOB.exists(),"this job is already reserved")
    refs=images()
    verify(CONTROL,REF)
    for k in ("hero","profile","front","high"):
        refs[k]=CONTROL/"kryazh"/(k+".png")
    JOB.mkdir(parents=True)
    worker=cycle.prepare("Кряж · скиллы и самостоятельный просмотр")
    write(JOB/"local.json",dict(worker=str(worker),start=time.time()))
    shutil.copyfile(cycle.TOOLS/"direct.yml",JOB/"direct.yml")
    kit=worker/"kit"
    kit.mkdir()
    for f in KIT:
        shutil.copyfile(BASE/"forge"/f,kit/f)
    (kit/"attributes.txt").write_text(" ".join(ATTR),encoding="utf-8")
    shutil.copyfile(BASE/"cards/m3.json",kit/"m3.json")
    for f in SLOT:
        shutil.copyfile(HOME/"visual"/f,worker/f)
    for k,p in refs.items():
        dest=kit/(k+".png")
        shutil.copyfile(p,dest)
        require(sha(dest)==sha(p),"image copy")
    docs=["skills/"+x for x in DOCS]
    for f in DOCS:
        path=worker/"skills"/f
        path.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(SKILLS/f,path)
        require(sha(path)==sha(SKILLS/f),"skill copy")
    cycle.ALLOWED=SLOT
    baseline=cycle.snapshot(worker)
    write(JOB/"before.json",baseline)
    seen=set()
    usage=[]
    sid=None
    for i in range(2):
        prompt=("You are the commissioned creature artist for a new Kryazh visual workshop. FIRST read each of the "
        "following local project skill files IN FULL via the read tool, one per file, no commands. "
        "Do not edit any file, do not inspect pictures or source code yet. This is a read-only preparation turn. "
        "Use these local copies: "+", ".join(sorted(set(docs)-seen))+". "
        "The author explicitly commissions one autonomous art trial with your own renders, overriding the "
        "usual technical-only role in creature-workshop just for this job. The controller handles snapshots, "
        "rendering, actual Godot/Blender runs and source verification. No need to fetch other resources. "
        "After reading respond briefly in Russian with how you will apply each skill to the trial, including "
        "what visual evidence you will demand before declaring it finished. Images and task will follow automatically.")
        sid,u=session(i,worker,sid,prompt,450)
        usage.append(u)
        seen|=reads(i,worker,"read")
        require(cycle.snapshot(worker)==baseline,"early edit")
        if set(docs)<=seen:
            break
    write(JOB/"brief.json",dict(read=sorted(seen),usage=usage,sid=sid))
    require(set(docs)<=seen,"incomplete skill review")
    print("READ_OK",len(docs),len(usage))


def begin():
    intro=read(JOB/"brief.json")
    require(set(intro["read"])>=set("skills/"+f for f in DOCS),"missing skills")
    worker=Path(read(JOB/"local.json")["worker"])
    cycle.ALLOWED=SLOT
    require(cycle.snapshot(worker)==read(JOB/"before.json"),"unexpected edit")
    n=len(intro["usage"])
    contract=(HOME/"task.txt").read_text("utf8").split("Visual brief",1)[1]
    contract=contract[contract.index("kit/m3.json:"):]
    prompt=(HOME/"studio.txt").read_text("utf8")+contract
    sid,u=session(n,worker,intro["sid"],prompt,1800)
    write(JOB/"commission.json",dict(turn=n,sid=sid,usage=intro["usage"]+[u]))


if __name__=="__main__":
    require(sys.argv[1:] in (["--commission"],["--begin"]),"explicit launch required")
    (setup if sys.argv[1]=="--commission" else begin)()
