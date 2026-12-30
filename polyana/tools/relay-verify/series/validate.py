from pathlib import Path
import json,sys,hashlib
from check import ROOT, NAMES, call, inventory
from snap import setup,stage
from oracle import verify

def check_stage(i,lang):
    src=ROOT/"lab"/lang
    hashes=inventory(lang,src)
    initial=inventory(lang,ROOT/"stages/00"/lang)
    for name in hashes:
        if Path(name).name not in ("manager.py","manager.blood","test_steps.py","steps_tests.blood"):
            assert hashes[name]==initial[name],name
    calls=[json.loads(line) for line in (ROOT/"log"/(lang+"-calls.jsonl")).read_text().splitlines()]
    saved=[r for r in calls if r["source"]==hashes]
    assert saved and saved[-1]["ok"] and saved[-1]["total"]==6+2*i, ("no passed check",lang,i)
    # Verify a no-edit repeat in the participant's actual cache; captured separately.
    warm,ow,ew=call(lang,src,"warm")
    assert warm["ok"],(ow[-600:],ew[-400:])
    dst=ROOT/"scratch"/"independent"/lang
    setup(src,dst,lang)
    cold,oc,ec=call(lang,dst,"full",ROOT/"cache"/"control"/lang)
    assert cold["ok"] and cold["total"]==6+2*i,(cold,oc[-400:],ec[-420:])
    run,o,e=call(lang,dst,"graph",ROOT/"cache"/"control"/lang)
    assert run["ok"],(o[-460:],e[-460:])
    stats=verify(i,o)
    path=stage(i,lang)
    target=ROOT/"log"/f"{i:02}";target.mkdir(exist_ok=True)
    (target/(lang+".edges")).write_text(o,encoding="utf-8",newline="\n")
    record=dict(implementation=saved[-1],warm=warm,full=cold,run=run,graph=stats)
    (target/(lang+".json")).write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
    print(i,lang,"OK cache",saved[-1]["executed"],saved[-1]["reused"],"repeat",warm["executed"],warm["reused"],"full",cold["executed"],"graph",stats["states"],stats["edges"],"ms",run["ms"],flush=True)

if __name__=="__main__":
    i=int(sys.argv[1])
    for lang in (["python","blood"] if i%2 else ["blood","python"]):
        check_stage(i,lang)
