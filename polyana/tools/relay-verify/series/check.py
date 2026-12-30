"""Common launcher, metadata capture only. Language tools decide what to cache."""
from pathlib import Path
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys, time

ROOT=Path(__file__).resolve().parent
TOOLS=Path(os.environ.get("RELAY_TOOLS") or ROOT.parent/"RelayVerify-20261230/tools")
PYTHON=Path(os.environ.get("RELAY_PYTHON") or ROOT/"testenv/Scripts/python.exe")
BLOOD=Path(os.environ.get("RELAY_BLOOD") or TOOLS/"bin/blood.exe")
NAMES={"python":["manager.py","test_steps.py","driver.py","verify.py","test_core.py"],
       "blood":["workspace.blood","app/manager.blood","app/steps_tests.blood","app/main.blood","app/driver.blood","app/core_tests.blood","app/package.blood"]}

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds")

def inventory(lang, work):
    return {f:hashlib.sha256((work/f).read_bytes()).hexdigest() for f in NAMES[lang]}

def call(lang, work, mode="warm", cache=None):
    before=inventory(lang,work)
    repo=work.resolve()
    cache=(cache or ROOT/"cache"/"work"/lang).resolve()
    env=dict(os.environ)
    env.pop("BLOOD_NO_VERDICT_CACHE",None)
    env.pop("BLOOD_DB",None)
    env.pop("BLOOD_TEST_VM",None)
    env.pop("PYTEST_ADDOPTS",None)
    env.pop("PYTHONPATH",None)
    env.pop("PYTHONHOME",None)
    (cache/"tmp").mkdir(exist_ok=True,parents=True)
    env.update(TEMP=str(cache/"tmp"),TMP=str(cache/"tmp"),PYTHONUTF8="1",PYTHONIOENCODING="utf-8")
    if lang=="blood":
        env.update(BLOOD_CACHE_DIR=str(cache/"store"))
        if (TOOLS/"llvm/bin/clang.exe").exists():
            env["BLOOD_CC"]=str(TOOLS/"llvm/bin/clang.exe")
            env["PATH"]=str(TOOLS/"llvm/bin")+os.pathsep+env["PATH"]
        if mode=="full":env["BLOOD_NO_VERDICT_CACHE"]="1"
        cmd=[str(BLOOD)]+(["run","app.main"] if mode=="graph" else ["test","app","--json"])
        test_text=(repo/"app/steps_tests.blood").read_text(encoding="utf-8-sig")
        count=6+len(re.findall(r'(?m)^test\s+"',test_text))
    else:
        cmd=[str(PYTHON)]
        if mode=="graph":
            cmd+=["driver.py"]
        else:
            cmd+=["-m","pytest","--color=no","-v","--tb=short"]
            cmd+=["--testmon"] if mode=="warm" else ["-p","no:testmon"]
        test_text=(repo/"test_steps.py").read_text(encoding="utf-8-sig")
        count=6+len(re.findall(r'(?m)^def test_',test_text))
    created=now()
    t=time.perf_counter_ns()
    proc=subprocess.run(cmd,cwd=repo,env=env,capture_output=True,timeout=150)
    ms=(time.perf_counter_ns()-t)/1e6
    out=proc.stdout.decode("utf-8","replace").replace("\r\n","\n")
    err=proc.stderr.decode("utf-8","replace").replace("\r\n","\n")
    r=dict(lang=lang,start=created,ms=round(ms,3),source=before,exit=proc.returncode,mode=mode,total=count)
    ok=not proc.returncode and not err.strip()
    if mode=="graph":
        r.update(ok=ok and out.startswith("OPS ") and "\nGRAPH " in out,bytes=len(proc.stdout))
        return r,out,err
    if lang=="blood":
        try:
            d=json.loads(out)
            tests=d.get("choices",[])
            status=d.get("ok",False)
            r.update(executed=d.get("executed",0),reused=d.get("cached",0),passed=d.get("passed",0),
                     selected=d.get("picked",0),cached_names=[a["name"] for a in tests if a.get("cached")],
                     run_names=[a["name"] for a in tests if not a.get("cached")],
                     tiers={a["name"]:a.get("tier","") for a in tests},
                     failed_names=[a["name"] for a in tests if (a.get("observation") or {}).get("stop") not in ("Complete",None)])
            ok=ok and status and d["picked"]==count==d["passed"] and d["executed"]+d["cached"]==count and d["refused"]==d["skipped"]==0
            if not ok:
                lines=[str(a.get("why",a)) for a in d.get("refusals",[])]
                lines+=[str(x.get("name"))+" "+str((x.get("observation") or {}).get("detail") or x.get("refusal")) for x in tests if (x.get("observation") or {}).get("stop") not in ("Complete",None)]
                out="\n".join(lines) or out[-1200:]
        except (ValueError,TypeError,KeyError):
            ok=False
    else:
        ran=re.findall(r"(?m)^(test_\S+?::\S+)\s+(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b",out)
        run=[name for name,_ in ran]
        passed=sum(s=="PASSED" for a,s in ran)
        selected=re.search(r"collected (\d+) items?",out)
        r.update(executed=len(run),reused=count-len(run) if mode=="warm" else 0,
                 passed=passed,run_names=run,failed_names=[n for n,s in ran if s!="PASSED"])
        ok=ok and (mode!="warm" or "testmon:" in out) and len(run)<=count and len(run)==passed
        ok=bool(ok and (selected or "no tests ran" in out) and (mode!="full" or passed==count))
    if mode=="full":ok=bool(ok and r.get("reused")==0 and r.get("executed")==count)
    r["ok"]=bool(ok and before==inventory(lang,work))
    return r,out,err

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("language",choices=list(NAMES))
    args=parser.parse_args()
    lang=args.language
    work=ROOT/"lab"/lang
    r,out,err=call(lang,work)
    log=ROOT/"log"/(lang+"-calls.jsonl")
    log.parent.mkdir(exist_ok=True)
    with log.open("a",encoding="utf-8") as f:f.write(json.dumps(r)+"\n")
    if not r["ok"]:
        print(out[-2600:],err[-1200:])
        sys.exit(1)
    print("OK",lang,"total",r["total"],"executed",r["executed"],"reused",r["reused"],"ms",r["ms"])
    if lang=="python" and r["reused"]:
        print("pytest-testmon selected",r["executed"],"of",r["total"],"tests; separate full run by coordinator.")
if __name__=="__main__":main()
