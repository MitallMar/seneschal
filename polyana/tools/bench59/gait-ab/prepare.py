import json, random, sys
from pathlib import Path
w=Path.cwd()
src=Path(sys.argv[1])
cases=[]
for name,variant in (("stable","V7"),("phase","V3")):
    for delta in range(0,34,3):
        case=name+str(delta) if delta or name=="stable" else "walk"
        rows=json.loads((src/case/"rows.json").read_text())
        assert len(rows)==330+delta
        frames=[]
        for i,r in enumerate(rows):
            seg="start" if i<44 else "slow" if i<135 else "ramp" if i<149 else "walk" if i<285+delta else "stop"
            frames.append([r["n"],r["t"],seg,*r["pos"][:2],r["joints"]["ball_l"][2],r["joints"]["ball_r"][2]])
        cases.append(dict(variant=variant,offset=delta,floor=499.9,frames=frames))
random.Random(391).shuffle(cases)
for i,r in enumerate(cases):r["id"]=f"m{43+i}"
for a in ("North","South"):
    out=w/a
    out.mkdir(exist_ok=True)
    (out/"data.json").write_text(json.dumps(cases,separators=(',',':')),encoding="utf-8")
    (out/"task.md").write_bytes((w/"task.md").read_bytes())
