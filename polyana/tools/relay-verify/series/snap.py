from pathlib import Path
import sys, shutil, json, os
from check import ROOT, NAMES, call, inventory

def stage(i,lang):
    src=ROOT/"lab"/lang
    dest=ROOT/"stages"/f"{i:02}"/lang
    if dest.exists():
        if inventory(lang,dest)!=inventory(lang,src):
            raise ValueError("archive already exists with different sources")
        return dest
    for f in NAMES[lang]:
        (dest/f).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(src/f,dest/f)
    return dest

def setup(src,dst,lang):
    if lang=="blood" and not (dst/"verify").exists():
        shutil.copytree(ROOT/"lab/blood/verify",dst/"verify")
    dst.mkdir(parents=True,exist_ok=True)
    for f in NAMES[lang]:
        if (dst/f).exists() and (src/f).read_bytes()==(dst/f).read_bytes():continue
        (dst/f).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src/f,dst/f)

if __name__=="__main__":
    for lang in ["python","blood"]:
        src=stage(0,lang); d=ROOT/"scratch/invalidation"/lang
        setup(src,d,lang)
        p=d/("test_core.py" if lang=="python" else "app/core_tests.blood")
        original=p.read_bytes()
        def execute():
            r,o,e=call(lang,d,"warm",ROOT/"cache"/"calibration"/lang)
            print(lang,r['exit'],r.get("executed"),r.get("reused"),r.get('failed_names'),r['ok'])
            if not r['ok']:print(o[-340:],e[-160:])
            return r
        first=execute();second=execute()
        assert first['ok'] and second['ok'] and second['reused']>0
        p.write_bytes(original.replace(b'assert state.a==2',b'assert state.a==19') if lang=='python' else original.replace(b'assert x.a == 2',b'assert x.a == 19'))
        fail=execute()
        assert not fail['ok'] and len(fail.get("failed_names",[]))==1
        p.write_bytes(original)
        restored=execute()
        assert restored["ok"]
        with (ROOT/"log"/("calibration-"+lang+".json")).open('w',encoding='utf-8') as file:
            json.dump([first,second,fail,restored],file,indent=2)
        r,o,e=call(lang,d,"graph",ROOT/"cache"/"calibration"/lang)
        assert r['ok'],(o,e)
        old=ROOT.parent/"RelayVerify-20261230/results/relay.edges"
        expected={s.replace("EDGE fixed ","E ") for s in old.read_text().splitlines() if s.startswith('EDGE fixed ')}
        assert set(o.splitlines()[2:])==expected
        print(lang,"verified against 30 baseline edges")
