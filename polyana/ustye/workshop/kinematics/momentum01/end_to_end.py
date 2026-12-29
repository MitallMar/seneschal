"""Warm, balanced timing of the correction, including contact search and skin checks.

The output of each pass is compared with the delivered keys. The full-body gates,
file export, rendering and engine imports are validated separately and not timed.
"""
import argparse
import sys
import time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import dump,TARGET,verify,LABEL,Asset
from rigdata import Body
from repair import Correction
from shoulder import finish
from solvers import check


def process(work,c,method):
    t0=time.perf_counter()
    c.scapula={}
    edits={}
    extra={}
    numeric=0.
    for side in "LR":
        obj=Correction(work,c,side,mode="axial")
        values,steps=obj.run(method)
        obj.close()
        if steps and steps[-1]["remains"]:
            raise ValueError(f"{c.name}/{side}: residual crossing")
        numeric+=sum(s["time"] for s in steps)
        edits[side]=values
        if c.body.dog:
            extra[side],audit=finish(work,c,side,values)
            assert audit["status"]!="unresolved"
    c.scapula=extra
    q=c.apply(edits)[0].astype("<f4")
    elapsed=time.perf_counter()-t0
    return q,elapsed,numeric


def compare(work,folder,count):
    verify(work)
    check()
    cases=[]
    for sp,names in TARGET.items():
        b=Body(work/"input"/sp,sp)
        saved={key:Asset(folder/key/sp/(LABEL[sp]+".glb")) for key in ["scipy","momentum"]}
        for name in names:
            keys={m:obj.keys(name,b.rate)[0].astype("<f4") for m,obj in saved.items()}
            cases.append((b.clip(name),keys))
    # One full warm-up, then rotate the first/last positions as a Latin square.
    methods=["scipy","momentum","banded"]
    report={k:[] for k in methods}
    equality={}
    for i in range(-1,count):
        for j in range(3):
            key=methods[(i+j)%3]
            per_clip={}
            for clip,ref in cases:
                q,total,core=process(work,clip,key)
                other=ref[key if key in ref else "scipy"]
                eq=bool(np.array_equal(q,other))
                diff=float(abs(q-other).max())
                assert diff<1e-6
                if key=="banded":
                    equality[clip.name]=dict(exact=eq,max_component=diff,
                        changed_components=int(np.count_nonzero(q!=other)))
                per_clip[clip.name]=dict(elapsed=total,solver=core,equal=eq,max_component=diff)
            if i>=0:
                report[key].append(per_clip)
            print(i,key,round(sum(v["elapsed"] for v in per_clip.values()),4),flush=True)
    stats={}
    for key,rows in report.items():
        stats[key]={}
        for sp,names in {**TARGET,"both":[c.name for c,_ in cases]}.items():
            times=np.array([sum(r[n]["elapsed"] for n in names) for r in rows])
            stats[key][sp]=np.round([times.min(),np.median(times),times.max()],5)
        print(key,stats[key],flush=True)
    verify(work)
    return dict(times=report,seconds=stats,banded_vs_scipy=equality)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("folder",type=Path)
    cli.add_argument("--reps",type=int,default=3)
    a=cli.parse_args()
    dump(a.work/"whole.json",compare(a.work,a.folder,a.reps))
