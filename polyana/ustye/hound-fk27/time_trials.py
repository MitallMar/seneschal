"""Run from the lab root. Native binaries are already built in work/."""
import sys, os, time, ctypes, runpy, subprocess, hashlib, json
from pathlib import Path
src=Path(__file__).resolve().parent
runner=runpy.run_path("runner.py") if Path('runner.py').exists() else None
if os.name=="nt":
    if not ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(-1),1<<6):
        raise RuntimeError("CPU 6")
first={}
def run(k,n,trial):
    task=Path('work')/('fk_'+k+'.exe')
    outs=[Path('work')/(k+'_'+tag+'.bin') for tag in ['fk','ik']]
    old=[p.stat().st_mtime_ns if p.exists() else None for p in outs]
    t=time.perf_counter()
    if k in ['py','np']:
        s=subprocess.check_output([sys.executable,'-I','-B',str(src/'python_fk.py'),k,str(n)],text=True)
    elif runner:
        rc=runner['launch']([task.resolve(),str(n)],k+'_time')
        if rc: raise RuntimeError(rc)
        s=Path(k+'_time.txt').read_text()
    else:
        s=subprocess.check_output([str(task.resolve()),str(n)],text=True,cwd='work')
    wall=time.perf_counter()-t
    times={}
    for line in s.strip().splitlines():
        tag,c,ns=line.split()
        assert int(c)==n and int(ns)>0
        times[tag]=int(ns)/n/1e6
    assert set(times)=={'fk','ik'} and sum(times.values())*n/1000<=wall+.01
    for p,o in zip(outs,old):
        assert p.stat().st_mtime_ns!=o
        h=hashlib.sha256(p.read_bytes()).hexdigest()
        assert first.setdefault(str(p),h)==h
    row=dict(kind=k,trial=trial,n=n,seconds=wall,**times)
    print(trial,k,round(times['fk'],4),round(times['ik'],4),flush=True)
    with open('timings.jsonl','a') as f:print(json.dumps(row),file=f)
if __name__=='__main__':
    if Path("timings.jsonl").exists():raise RuntimeError("Archive existing measurements first")
    for t in range(8):
        ks=['np','cpp','py','rt']
        ks=ks[t%4:]+ks[:t%4]
        if t>=4:ks.reverse()
        for k in ks:run(k,dict(py=1,np=40,rt=150,cpp=150)[k],t)
