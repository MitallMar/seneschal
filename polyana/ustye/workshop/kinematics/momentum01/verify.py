"""Final guards and counterexamples for a specific Momentum01 issue."""
import argparse
from pathlib import Path
import sys
import subprocess
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import dump,TARGET,read,LABEL,USTYE,sha,verify as check_inputs
from contacts import Body,PairCheck,contacts
from deliver import METHODS,META
from solvers import check


def controls(root):
    # Replacing a clean interval by its original movement must be detected,
    # including a right-hand crossing entirely between keyframes.
    b=Body(root/"input"/"hound","hound")
    c=b.clip("run")
    pc=PairCheck(root,b,"R")
    signal=pc.counts(c.points("R"))
    assert not signal[::4].any() and np.flatnonzero(signal).tolist()==[65,66,67]
    pc.close()
    original=c.original.copy()
    # Displace one intermediate support by 1 cm. The support test must fail.
    ix=np.flatnonzero(c.hold["FL"])[1]
    bad=original.copy()
    bad[ix,b.index("PawFL"),0,3]+=.01
    counter=contacts(c,bad)["marker"]
    assert counter>8 and contacts(c,original)["marker"]<5
    # The known conflict in the early turn must remain independently visible.
    crab=Body(root/"input"/"crab","crab")
    early=crab.clip("K02_PivotL")
    checkpair=PairCheck(root,crab,"L")
    peak=checkpair.counts(early.points("L"))[20]
    checkpair.close()
    assert peak==158
    return dict(injected_drift_mm=counter,between_keys=signal[64:69],crab_pairs=int(peak))


def check_meta(folder,sp):
    def meta(key):
        return read(folder/key/sp/META[sp])
    src=meta("original")
    for key in ["momentum","scipy"]:
        new=meta(key)
        if sp=="hound":
            for name in TARGET[sp]:
                for tag,values in new["clips"][name]["paws"].items():
                    old=src["clips"][name]["paws"][tag]
                    assert len(old)==len(values)
                    for a,b in zip(values,old):
                        assert a[0]==b[0]
                    intervals=new["clips"][name]["contacts"][tag]
                    for i,j in intervals:
                        x,y=round(i*60),round(j*60)+1
                        assert values[x:y]==old[x:y]
                new["clips"][name]["paws"]=src["clips"][name]["paws"]
        assert src==new


def gate(root,folder,audit,blender):
    check_inputs(root)
    check()
    counts=controls(root)
    src=read(folder/"manifest.json")
    dense=read(root/"extra16.json")
    answer=dict(controls=counts,methods={},bodies={})
    for sp,limit,seams,tot,steps in (("hound",5.,457,6,6725),("crab",4.,116,48,2775)):
        check_meta(folder,sp)
        for key in METHODS:
            sums=src[key+"/"+sp]
            assert sha(folder/key/sp/(LABEL[sp]+".glb"))==sums["glb"]
            assert sha(folder/key/sp/META[sp])==sums["motion"]
            data=read(root/audit/sp/(key+".json"))
            assert not data["seams"]["fails"] and data["seams"]["count"]==seams
            assert data["sampling"]==steps
            assert max(data["maxima"]["marker"],data["maxima"]["sole"],-data["low"])<=limit
            assert data["maxima"].get("surface",0)<=limit and data["maxima"].get("table_mm",0)<.01
            assert all(v["unchanged"]==(key=="original" or k not in TARGET[sp])
                       for k,v in data["clips"].items())
            targets=data["targets"]
            assert set(targets)==set(TARGET[sp])
            ticks=events=0
            for name,v in targets.items():
                events+=sum(len(e["episodes"]) for e in v["sides"].values())
                ticks+=sum(e["ticks"] for e in v["sides"].values())
                assert v["new"]==0 and v["disconnected"]==0
                if key!="original":
                    assert v["positive"]==0
                    s=v["character"]
                    assert s["length_delta_mm"] < .002 and s["fixed_mm"]<.001 and s["fixed_deg"]<.001
                    assert all(e["ticks"]==0 for e in dense[sp][key][name]["tests"].values())
                assert dense[sp][key][name]["momentum"]["surface_mm"]<.05
            assert events==(tot if key=="original" else 0)
            a=read(root/blender/sp/key/"checked.json")
            assert a["clips"]==len(data["clips"])
            assert set(a["proof"])==set(targets)
            assert all(e["error_key"]<.05 for e in a["proof"].values())
            if key!="original":
                path=lambda item: folder/"figures"/sp/item/"contact.png"
                for suffix in ("contact.png","contact.png.frame.json"):
                    assert sha(path(key).parent/suffix)==sha(root/blender/sp/key/suffix)
                    assert sha(path("original").parent/suffix)==sha(root/blender/sp/"original"/suffix)
                call=[sys.executable,"-I","-B","-X","utf8",str(USTYE.parent/"tools/capture01/camera.py"),
                      str(path("original")),"--compare",str(path(key))]
                r=subprocess.run(call,capture_output=True,check=True)
                import json
                verdict=json.loads(r.stdout)
                assert verdict["same_pixel_map"] and not verdict["different"] and not verdict["unknown"]
            answer["methods"][sp+"/"+key]=dict(episodes=events,pair_ticks=ticks,support=data["support_windows"],
                 max_marker=round(data["maxima"]["marker"],6),max_sole=round(data["maxima"]["sole"],6),
                 seam_count=seams,samples=steps,glb=sums["glb"])
        a=read(root/audit/sp/"momentum.json")
        z=list(v["character"] for v in a["targets"].values())
        answer["bodies"][sp]=dict(peak_ab_mm=max(v["max_ab_mm"] for v in dense[sp]["momentum"].values()),
            peak_free_tip_mm=max(i["maximum"] for el in z for i in el["tips"].values()),
            peak_anchor_change_mm=max(i["support"] for el in z for i in el["tips"].values()),
            speed_change_pct=max(abs(100*el["movement_rms"]["velocity"][1]/
                                        el["movement_rms"]["velocity"][0]-100) for el in z))
    assert not any(e["ticks"] for v in dense["crab"]["approved"].values() for e in v["tests"].values())
    whole=read(root/"whole.json")
    answer["timing"]=dict(seconds=whole["seconds"],inner_ms=read(root/"timings.json")["range_median_ms"])
    answer["banded_exact"]=all(v["exact"] for v in whole["banded_vs_scipy"].values())
    assert all(v["max_component"]<1e-6 for v in whole["banded_vs_scipy"].values())
    movie=read(root/"movie-verified.json")
    assert movie["sha256"]==sha(folder/"Comparison.mp4")
    answer["movie"]=dict(frames=movie["count"],sha256=movie["sha256"])
    print("Geometric and asset checks passed",answer["bodies"],flush=True)
    return answer


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("folder",type=Path)
    cli.add_argument("--audit",default="audit02")
    cli.add_argument("--blender",default="blender04")
    args=cli.parse_args()
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    dump(args.work/"verified.json",gate(args.work,args.folder,args.audit,args.blender))
