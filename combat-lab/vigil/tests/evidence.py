"""Check exported Windows runs against game-state journeys without drawing a scene."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

parser=argparse.ArgumentParser()
parser.add_argument("out",type=Path)
parser.add_argument("--play",default="play")
parser.add_argument("--main",default="field-final")
parser.add_argument("--factors",default="field-factors")
parser.add_argument("--runs",default="guard,six,quiet,controls,attack,care,scout,auto")
parser.add_argument("--lost-evacuation", action="store_true",
                    help="Verify the recorded defeat separately. The evacuation test itself remains failed.")
a=parser.parse_args()
out=a.out
root=out/a.play
exe=out/"Ustye02B.exe"
digest=sha256(exe.read_bytes()).hexdigest()
print("sha256",digest,"bytes",exe.stat().st_size)
evidence={"sha256":digest,"bytes":exe.stat().st_size,"runs":{}}

def parse(path):
    return json.loads(path.read_text(encoding="utf-8"))

def file_size(file):
    with file.open("rb") as f:
        header=f.read(24)
    assert header[:8]==b"\x89PNG\r\n\x1a\n" and header[12:16]==b"IHDR"
    return struct.unpack(">II",header[-8:])

def real_case(row):
    return (out/(a.factors if row["policy"] else a.main)/
            f"trip-{row['seed']}-{row['site']}-{row['plan']}-{'auto' if row['policy'] else 'live'}.json")

commands=a.runs.split(",")
if a.lost_evacuation:
    assert "evacuate" not in commands
    commands.append("evacuate")
for command in commands:
    args=command.split("=")
    run=args[0]
    directory=args[-1]
    d=root/directory
    text=(root/(directory+"-run.txt")).read_text(encoding="utf-8-sig")
    log=(d/"game.log").read_text(encoding="utf-8")
    defeat=run=="evacuate" and a.lost_evacuation
    assert "ERROR:" not in log and "WARNING:" not in log and "exit 0" in text,(run,text[-200:])
    if defeat:
        assert 'assert r["outcome"]=="Груз доставлен" and r["total"]["lost"]==0,r' in text
        assert "AssertionError:" in text and "OK evacuate" not in text
    else:
        assert "OK "+run in text,(run,text[-200:])
    frames=sorted(d.glob("*.png"))
    assert frames
    sizes={file_size(p) for p in frames}
    assert len(sizes)==1
    progress=[json.loads(line) for line in (d/"progress.jsonl").read_text(encoding="utf-8").splitlines()]
    assert progress[-1]["frames"]==len(frames)
    r=progress[-1]
    sample={"frames":len(frames),"size":list(sizes.pop()),"min_fps":min(i["fps"] for i in progress),
            "average_fps":r["fps"],"peak_ms":r["peak_ms"],"t":r["t"],"phase":r["phase"]}
    if run in ["scout","controls"]:
        assert not (d/"case.json").exists()
        assert r["phase"]!="end"
    else:
        actual=parse(d/"case.json")
        m=actual["metrics"]
        assert m==r["total"]
        if defeat:
            assert actual["result"]==r["outcome"]=="Некому возвращаться"
            assert r["phase"]=="end" and m["lost"]==6 and m["delivered"]==0
            assert len(actual["party"])==6 and all(p[1]==0 for p in actual["party"])
            sample.update({"failed_objective":actual["result"],"evacuation_passed":False})
        else:
            assert actual["result"]==r["outcome"]=="Груз доставлен"
            assert m["delivered"]==r["goods"]>0
        assert (d/"reasons.txt").stat().st_size>100
        assert r["t"]==actual["seconds"]
        sample.update({k:m[k] for k in ("meet","skirmishes","delivered","dug","dropped","commands","auto",
            "manual","wounds","lost","harm","aid","dressing","ambush","first_alarm","first_attack","rotations")})
        if run=="auto":
            assert m["breaks"]==3600 and m["slept"]==28800 and r["policy"]==1
        if run in ("guard","six","quiet","watch3530","six3530") or run=="auto" and real_case(r).exists():
            truth=parse(real_case(r))
            model=truth["summary"]
            differences=[k for k in m if m[k]!=model[k]]
            assert set(differences)<={"manual","commands"},(run,differences)
            assert m["commands"]-model["commands"]=={"guard":0,"six":1,"quiet":3,"auto":1,"watch3530":0,"six3530":1}[run],run
            assert model["seconds"]==r["t"] and model["result"]==actual["result"]
            assert model["hp"]==[p[1] for p in actual["party"]]
            assert model["positions"]==[p[2] for p in actual["party"]]
            assert truth["reasons"]==actual["decisions"] and truth["tracks"]==actual["roads"]
            assert m["breaks"]==3600 and m["slept"]==28800
            sample.update({"same_model":True,"differences":differences})
        if run=="manual":
            assert m["rotations"]==1 and m["first_alarm"]<2296
        if run=="guard":
            assert m["first_alarm"]==2266 and m["first_attack"]>2511
        if run=="six":
            assert m["first_alarm"]==2296 and m["first_attack"]<2310
        if run=="quiet":
            assert not m["meet"] and not m["battles"] and m["auto"]==4
        if run=="care":
            assert m["dressing"]>0 and m["dropped"]==12000
        if run=="evacuate":
            carrying=next(p for p in progress if max(p["carriers"])>=0)
            assert carrying["phase"]=="back" and carrying["t"]<r["t"]
            assert m["lost"]==(6 if defeat else 0)
            sample["carried_at"]=carrying["t"]
    evidence["runs"][run]=sample
    print(run,sample)
(root/"evidence.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding="utf-8")
