"""Extract a survey fixture from Cavern14 and pack a self-contained offline viewer."""
import json
import math
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "dolya-3d" / "confluence.json"
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parents[1] / "out"
d = json.loads(SOURCE.read_bytes())
assert (d["config"]["Seed"], d["order"], d["width"], d["height"], d["step_m"]) == (3417, "east,south", 200, 200, 2.5)
tiles = [v for n, v in zip(*[iter(d["tiles"])] * 2) for _ in range(n)]
assert len(tiles) == 40000 and tiles.count(1) == 13638
# Cells (east,south), as used by confluence.py. X,Y are its x,y junctions.
D, X, Y = d["plan"]["air"][3][:2], [163, 106], [158, 132]
assert D == [154, 71] and [137., 145.] in d["plan"]["mouths"]["G"]
# Recorded waypoints on dry floor. Stop at distinct shore points within G.
traces = dict(
    home=[D,[155,81],[150,90],[150,99],[150,102],[153,104],[159,106],X],
    neck=[X,[165,111],[166,116],[165,119],[160,124],[158,129],Y],
    west=[Y,[154,128],[150,124],[146,122],[142,122],[139,123],[135,128],[134,132],
          [134,138],[135,142],[137,145],[141,148],[146,148],[151,146]],
    east=[Y,[163,128],[171,124],[176,123],[180,124],[186,126],[189,129],[190,133],
          [189,137],[185,142],[177,147],[171,150],[166,151],[163,148],[158,146],[151,146]]
)
for key, line in traces.items():
    length = 0
    misses = set()
    for (x,y),(u,v) in zip(line,line[1:]):
        length += math.hypot(u-x,v-y) * d["step_m"]
        for i in range(101):
            a,b = round(x+(u-x)*i/100),round(y+(v-y)*i/100)
            if tiles[200*b+a]!=1:
                misses.add((a,b))
    print(key, round(length,1), "m", sorted(misses))
    assert not misses
fixture = dict(rows=["".join(map(str,tiles[200*y+122:200*y+198])) for y in range(51,184)],
               origin=[122,51],step=d["step_m"],traces=traces)
def read(name):
    return (HERE / name).read_text(encoding="utf-8")
page = read("index.html").replace("/*style*/",read("chart.css"))
app = "\n".join(read(n+".js") for n in ("world","ledger","map","app"))
html = page.replace("/*code*/",app).replace("/*fixture*/",json.dumps(fixture,separators=(",",":")))
assert "/*fixture*/" not in html and "/*code*/" not in html
OUT.mkdir(exist_ok=True,parents=True)
target = OUT/"Atlas.html"
target.write_bytes(html.encode())
print("source",hashlib.sha256(SOURCE.read_bytes()).hexdigest())
print(target,hashlib.sha256(target.read_bytes()).hexdigest())
