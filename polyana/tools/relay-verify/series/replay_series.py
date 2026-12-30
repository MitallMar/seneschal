"""Replay the captured edits, not the Codex turns. Run in a new directory."""
from pathlib import Path
import argparse, os, sys, shutil, json, hashlib, subprocess
HERE=Path(__file__).resolve().parent

def materialize(out,verify):
    assert not out.exists() and not out.is_relative_to(HERE/"stages"), "choose a new path"
    out.mkdir(parents=True)
    for folder in ["log","scratch","cache","lab"]:
        (out/folder).mkdir()
    for name in ["check.py","oracle.py","snap.py","challenge.py","validate.py","replay_series.py"]:
        shutil.copyfile(HERE/name,out/name)
    source=HERE/"stages"
    for i in range(11):
        path=out/"stages"/f"{i:02}"
        if i:shutil.copytree(out/"stages"/"00",path)
        shutil.copytree(source/path.name,path,dirs_exist_ok=True)
    for f,sha in json.loads((HERE/"verify-files.json").read_text()).items():
        target=out/"lab/blood/verify"/f
        assert target.resolve().is_relative_to(out/"lab/blood/verify")
        assert hashlib.sha256((verify/f).read_bytes()).hexdigest()==sha,f
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(verify/f,target)
    shutil.copyfile(HERE/"results.json",out/"results.json")

def work(faults):
    sys.path.insert(0,str(HERE))
    from snap import setup
    from validate import check_stage
    from check import call,ROOT
    from challenge import grade
    assert ROOT==HERE
    results=json.loads((HERE/"results.json").read_text())
    for i in range(11):
        for lang in (["python","blood"] if i%2 else ["blood","python"]):
            current=HERE/"lab"/lang
            setup(HERE/"stages"/f"{i:02}"/lang,current,lang)
            for _ in range(2 if i==0 else 1):
                subprocess.run([sys.executable,"-I","-B","-X","utf8",str(HERE/"check.py"),lang],check=True)
            check_stage(i,lang)
            log=HERE/"log"/f"{i:02}"
            if i:
                ref=results[lang][i-1]
                observed=json.loads((log/(lang+".json")).read_text())
                assert ref["graph"]==observed["graph"]
                if faults:
                    grade(i,lang)
                    scored=json.loads((log/(lang+"-faults.json")).read_text())
                    assert [it["detected"] for it in ref["faults"]]==[it["detected"] for it in scored]
                    assert all(it["same_failures"] for it in scored)
    print("ALL SERIES CHECKS PASSED")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run",type=Path)
    p.add_argument("--verify",type=Path)
    p.add_argument("--faults",action="store_true")
    p.add_argument("--internal",action="store_true",help=argparse.SUPPRESS)
    opt=p.parse_args()
    if opt.internal:work(opt.faults)
    else:
        if not opt.run or not opt.verify:p.error("pass --run and --verify")
        out=opt.run.resolve()
        materialize(out,opt.verify.resolve(strict=True))
        subprocess.run([sys.executable,"-I","-B","-X","utf8",str(out/"replay_series.py"),"--internal"]+
                       (["--faults"] if opt.faults else []),cwd=out,check=True)
