from pathlib import Path
from stats import read
import sys
a=read(Path(sys.argv[1])/"main")
p=Path("dolya-3d/tests")
s=(p/"stress.gd").read_text(encoding="utf8")
for mode in ("hot","detour"):
    ids=sorted(i for i,v in a.items() if any((r["minsep"]<.72 or r["unsafe_ticks"]) if mode=="hot" else r["ratio"]>2 for r in v[3]))
    t=s.replace("range(int(args[1]),int(args[2]))",repr(ids)).replace("r.cover=explore(r.samples)","r.cover=[]")
    if mode=="detour":
        t=t.replace("    var start=Time",'''    var grid=FileAccess.open(args[0]+".bin",FileAccess.WRITE)
    grid.store_buffer(tr.blocked)
    grid.close()
    var start=Time''').replace("                var r=probe.run(m,targets,split,1./60.)",'''                if split:
                    for idx in 3: assert(m.issue([idx],targets[idx],false)=="")
                else: assert(m.issue([0,1,2],targets[0],false)=="")
                var r={"samples":[],"legs":[]}
                for w in m.squad:
                    var o=w.orders[0]
                    var start_cell=Trail.cell(w.pos)
                    var end_cell=Trail.cell(o.goal)
                    r.legs.append([start_cell.x,start_cell.y,end_cell.x,end_cell.y,o.left,w.pos.distance_to(o.goal)])''')
    (p/(mode+".gd")).write_text(t,encoding="utf8")
