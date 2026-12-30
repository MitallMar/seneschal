"""Extract only measurement counters for the two explicitly supplied trials, one turn per stage."""
import sys,json,re,os,datetime as dt
from collections import Counter
from pathlib import Path
KEYS=("input_tokens","cached_input_tokens","output_tokens","reasoning_output_tokens","total_tokens")
def read(tid):
    assert re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",tid)
    root=Path(os.environ.get("CODEX_HOME") or Path.home()/".codex")/"sessions"
    date=dt.datetime.fromtimestamp(int(tid.replace("-","")[:12],16)/1000,dt.timezone.utc)
    found=[f for k in (0,-1,1) for f in (root/(date+dt.timedelta(days=k)).strftime("%Y/%m/%d")).glob(f"rollout-*-{tid}.jsonl")]
    assert len(found)==1
    totals=Counter()
    turns=[]; active=None; cnt={}
    with found[0].open(encoding="utf-8") as file:
        for line in file:
            if not any(k in line for k in ('"event_msg"','"turn_context"')):continue
            r=json.loads(line);p=r['payload'];ts=r["timestamp"]
            if r["type"]=="turn_context":
                assert p['model']=="gpt-6.3-astra" and p['effort']=="high"
                continue
            if r["type"]!="event_msg": continue
            k=p["type"]
            if k=="task_started":
                assert active is None
                active=dict(start=ts,records=0,commands=0,cmd_errors=0,window=p.get("model_context_window"))
                cnt=Counter()
            if k=="turn_aborted": raise ValueError("aborted turn")
            if k=="item_completed" and p['item'].get('type')=='CommandExecution' and active:
                active["commands"]+=1
                if p['item'].get('exit_code'):active["cmd_errors"]+=1
            if k=="token_count" and p.get("info"):
                u=p["info"]
                total=Counter({name:u["total_token_usage"][name] for name in KEYS})
                if total==totals:continue
                last=Counter({name:u["last_token_usage"][name] for name in KEYS})
                assert active is not None
                assert last["input_tokens"]+last["output_tokens"]==last["total_tokens"]
                assert last["input_tokens"]>=last["cached_input_tokens"]>=0
                assert u["last_usage_includes_reasoning"] is True
                totals.update(last);cnt.update(last)
                assert totals==total,(totals,total)
                active["records"]+=1
                active["window"]=u["model_context_window"]
            if k=="task_complete":
                seconds=(dt.datetime.fromisoformat(ts)-dt.datetime.fromisoformat(active["start"])).total_seconds()
                assert abs(seconds*1000-p["duration_ms"])<1200,(seconds,p["duration_ms"])
                assert active["records"]>0
                active.update(end=ts,duration_ms=p["duration_ms"],**cnt)
                active["uncached_input_tokens"]=cnt["input_tokens"]-cnt["cached_input_tokens"]
                turns.append(active)
                active=None
    return turns

if __name__=="__main__":
    for lang,tid in zip(["python","blood"],sys.argv[1:]):
        runs=read(tid)
        print(lang,len(runs),dict((k,sum(r[k] for r in runs)) for k in (*KEYS,"uncached_input_tokens","duration_ms")))
        (Path(__file__).parent/"log"/(lang+"-meter.json")).write_text(json.dumps(runs,indent=2)+"\n")
