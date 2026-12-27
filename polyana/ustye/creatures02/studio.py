"""Review the worker's own stills in one Harness session. The operator receives only the terminal result."""
from pathlib import Path
import sys
import time
import json
import re
import shutil
import traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
from briefing import JOB,CONTROL,session,events,reads,HOME,cycle,SLOT,require,sha,read,write
from runner import check
from meter_core import Meter,cost_nano
from meter import rate

MAX_BUILDS=8
MAX_CALLS=15
MAX_SECONDS=9300
NANO=750000000
STILLS=("hero","front","profile","high","plain_hero","action")
REFS={"kit/"+n+".png" for n in ("target","hero","front","profile","high","taran","scoop")}


def clipped(reason):
    # Only an explicit provider completion reason permits resuming a clipped message.
    text=json.dumps(reason,ensure_ascii=False).lower()
    return bool(re.search(r'max[-_ ]?(?:output[-_ ]?)?tokens|(?:output|generation)[-_ ](?:limit|truncated)|"length"',text))


def recover(n,sid):
    rows=events(n)
    last=rows[-1]
    require(last["type"]=="final" and last["sessionId"]==sid and clipped(last.get("reason",{})),
            "no confirmed length stop; do not resend")
    m=Meter()
    for e in rows:
        m.feed(e)
    u=m.finish()
    u["nano_usd"]=cost_nano(u,rate("DeepSeek",time.time()*1000))
    write(JOB/f"usage{n}.json",u)
    return u


def budget(usage):
    return sum(u["nano_usd"] for u in usage)


def state(sid,worker,n,usage,start):
    baseline=read(JOB/"before.json")
    cycle.ALLOWED=SLOT
    protected={k:v for k,v in baseline.items() if k not in SLOT}
    base_hash={k:baseline[k] for k in SLOT}
    accepted={}
    seen=set()
    history=[]
    asked=[]
    attempts=0
    resume_count=0
    last=None
    def seal(mode,choice=None):
        data=dict(state=mode,attempts=attempts,chosen=choice,seconds=round(time.time()-start,1),
                  usage=usage,nano_usd=budget(usage),continuations=resume_count,history=history)
        if choice is not None:
            data["detail"]=accepted[choice]
            data["viewed"]=all(k in seen for k in photo_paths(choice))
        return data
    def photo_paths(k):
        return [f"views/{k}/{name}.png" for name in STILLS]
    def safe():
        snapshot=cycle.snapshot(worker)
        require({k:v for k,v in snapshot.items() if k not in SLOT}==protected,"protected kit or images changed")
        return {k:snapshot[k] for k in SLOT if k in snapshot}
    while True:
        digest=safe()
        rows=events(n)
        require(rows[-1]["sessionId"]==sid,"session changed")
        seen.update(reads(n,worker,"read_image"))
        text=rows[-1].get("text","").strip()
        match=re.search(r"(?:^|\n)\s*FINAL\s+([1-8])\s*[.!]?\s*$",text,re.I)
        missing=sorted(REFS-set(seen) | (set(asked)-seen))
        timed=clipped(rows[-1].get("reason",{}))
        if timed:
            if resume_count>=2:
                return seal("length stop")
            resume_count+=1
            prompt=("The previous provider response reached its output limit. Continue this SAME task from files "
                    "already saved. Read the affected file first. Use small separate edit operations, never reprint "
                    "the full solution and avoid long explanations. Follow RENDER or FINAL N as before.")
        elif missing:
            prompt=("Use read_image now on these required files before deciding: "+", ".join(missing)+
                    ". Then continue the same task. End with RENDER or FINAL N.")
        elif match and int(match.group(1)) in accepted and (digest==last or attempts>=MAX_BUILDS):
            choice=int(match.group(1))
            require(set(photo_paths(choice))<=seen,"unseen final")
            return seal("ready",choice)
        elif attempts>=MAX_BUILDS:
            if not accepted:
                return seal("no technical pass")
            prompt=("No further edits available. Choose the most successful inspected version from "+
                    str(list(accepted))+" and finish with FINAL N on a separate line.")
        elif digest==base_hash or digest==last or set(digest)!=set(SLOT):
            prompt=("Check that design.py and variant.json are saved in the current folder. There is no new complete "
                    "submission since the previous check. Complete your changes, then RENDER, or select an inspected "
                    "accepted candidate with FINAL N. Use short tool edits.")
        else:
            attempts+=1
            last=digest
            root=JOB/f"try{attempts}"
            design=root/"design"
            design.mkdir(parents=True)
            for name in SLOT:
                shutil.copyfile(worker/name,design/name)
                require(sha(design/name)==digest[name],"edit during transfer")
            ok,detail=check(root,design)
            write(root/"outcome.json",dict(passed=ok,detail=detail))
            history.append(dict(candidate=attempts,technical=ok,turn=n))
            if ok:
                accepted[attempts]=detail
                asked=photo_paths(attempts)
                for rel in asked:
                    target=worker/rel
                    target.parent.mkdir(parents=True,exist_ok=True)
                    src=root/"final/kryazh"/target.name
                    require(src.is_file() and src.stat().st_size<4000000 and not target.exists(),"still scope")
                    shutil.copyfile(src,target)
                    require(sha(src)==sha(target),"still transfer")
                    protected[rel]=sha(src)
                protected["views"]="dir"
                protected[f"views/{attempts}"]="dir"
                safe()
                prompt=(f"Candidate {attempts}: all technical checks passed. This does not decide the art. "
                        "Use read_image on EACH of these freshly rendered images, then compare against kit/target.png "
                        "and your earlier views before making your choice: "+", ".join(asked)+". "
                        "If it still needs artistic work, fix it yourself and end with RENDER. To finish without edits "
                        "select the best actually seen accepted version and end with FINAL N on a separate line. ")
            else:
                asked=[]
                prompt=("Candidate failed automatic checks. Use your own judgement to fix the two allowed files without "
                        "changing test thresholds. Read code as needed. End with RENDER or pick a prior approved candidate "
                        "with FINAL N. Numeric diagnostics:\n"+detail)
        if attempts>=MAX_BUILDS:
            if not accepted:
                return seal("no technical pass")
            prompt+="\nNo more builds. Inspect all remaining required pictures, do not edit. Select FINAL N."
        prompt+=f"\nAvailable accepted candidates {list(accepted)}. Remaining builds {MAX_BUILDS-attempts}. "
        prompt+=("Keep explanations brief. Use short file edits and save changes immediately. "
                 "Never interact outside the assigned files. Only the local controller may build or run code.")
        if n>=MAX_CALLS or budget(usage)>=NANO or usage[-1]["partial"]:
            return seal("call or cost cap")
        left=MAX_SECONDS-(time.time()-start)
        if left<520:
            return seal("time cap")
        n+=1
        require(not (JOB/f"turn{n}.jsonl").exists(),"turn already used")
        try:
            _,u=session(n,worker,sid,prompt,min(1800,left-455))
        except RuntimeError:
            u=recover(n,sid)
        usage.append(u)


def main():
    if (JOB/"result.json").exists():
        print(read(JOB/"result.json")["state"])
        return
    local=read(JOB/"local.json")
    briefing=read(JOB/"brief.json")
    worker=Path(local["worker"])
    sid=briefing["sid"]
    n=len(briefing["usage"])
    # Do not start a parallel call while the initial assignment is still writing its log.
    if not (JOB/"commission.json").is_file():
        raise RuntimeError("wait for briefing.py --begin to finish")
    block=read(JOB/"commission.json")
    require(block["sid"]==sid and block["turn"]==n,"wrong start")
    with (JOB/"review.lock").open("x") as f:
        f.write(str(n))
    try:
        result=state(sid,worker,n,block["usage"],local["start"])
    except Exception as exc:
        (JOB/"terminal.log").write_text(traceback.format_exc(),encoding="utf-8")
        result=dict(state="stopped",reason=type(exc).__name__+" "+str(exc)[:155])
    write(JOB/"result.json",result)
    print(json.dumps({k:v for k,v in result.items() if k not in ("usage","history")},ensure_ascii=False))
    if result["state"]!="ready":
        raise SystemExit(1)


if __name__=="__main__":
    main()
