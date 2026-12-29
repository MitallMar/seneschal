"""Paired warm tests, identical half-spaces. No GPU or engine in the timed scope."""
from pathlib import Path
import sys
import argparse
from time import perf_counter
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import dump,TARGET,verify
from rigdata import Body
from solvers import solve,objective,check,banded
from repair import Correction

KEYS=("scipy","momentum","banded")


def benchmark(root,reps):
    verify(root)
    check()
    prepared=[]
    out={}
    for sp,names in TARGET.items():
        b=Body(root/"input"/sp,sp)
        for name in names:
            c=b.clip(name)
            for s in "LR":
                t=Correction(root,c,s,mode="axial")
                if not len(t.t0):
                    t.close()
                    continue
                rows=t.planes(t.zero,t.src,t.t0,.0035/t.scale)
                assert rows
                prepared.append((t,name,s,rows))
    # Warm each API and verify the alternative before timing.
    detail={}
    def first(backend):
        sols={}
        for t,name,s,rows in prepared:
            if backend=="banded":
                q,_=banded(t.zero,rows,t.weights)
            else:
                q,diag=solve(backend,t.zero,rows,t.weights)
                assert diag["success"]
            sols[name+s]=q
        return sols
    ref=first("scipy")
    for key in KEYS:
        signals=first(key)
        detail[key]={}
        for t,name,s,rows in prepared:
            a,r=signals[name+s],ref[name+s]
            peak=float(abs(t.values(a)-t.values(r)).max())
            detail[key][name+s]=dict(cuts=len(rows),max_deg=peak,cost=objective(a,rows,t.weights))
            assert peak<.0002,(key,name,s,peak)
    def pair_round(backend):
        times=[]
        for t,name,s,rows in prepared:
            before=perf_counter()
            q=banded(t.zero,rows,t.weights)[0] if backend=="banded" else solve(backend,t.zero,rows,t.weights)[0]
            elapsed=perf_counter()-before
            times.append(elapsed)
            assert abs(q-ref[name+s]).max()<.0002
        return times
    cost={k:[] for k in KEYS}
    for i in range(reps):
        order=KEYS[i%3:]+KEYS[:i%3]
        if i%2:order=order[::-1]
        for k in order:
            cost[k].append(pair_round(k))
    summary={}
    for j,k in enumerate(KEYS):
        a=np.array(cost[k])*1000
        summary[k]={}
        for sp in ("hound","crab","total"):
            take=[i for i,(t,name,s,rows) in enumerate(prepared) if sp=="total" or t.clip.body.species==sp]
            vals=a[:,take].sum(1)
            summary[k][sp]=np.round([vals.min(),np.median(vals),vals.max()],4)
        print(k,summary[k],flush=True)
    for t,*_ in prepared:
        t.close()
    return dict(order=[name+s for t,name,s,r in prepared],repeats=reps,seconds=cost,
                linear_step=detail,range_median_ms=summary)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("--reps",type=int,default=6)
    cli.add_argument("--save",default="timings.json")
    args=cli.parse_args()
    dump(args.work/args.save,benchmark(args.work,args.reps))
