"""Two additional controls, same approved inputs but no side cameras."""
from pathlib import Path
import sys,time,json,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from batch import items,src,out,Image,ImageChops
run=Path(sys.argv[1])
test=run/"pair01"
test.mkdir(exist_ok=False)
orig={obj["id"]:(obj,d) for obj,d in items(run) if obj["id"] in ("prong","vessel")}
(test/"items.json").write_text(json.dumps([v[0] for v in orig.values()],ensure_ascii=False),encoding="utf-8")
for obj,d in items(test):
    initial=orig[obj["id"]][1]
    assert not (out/d.name).exists()
    start=time.time()
    cmd=[sys.executable,'-I','-B','-X','utf8']
    subprocess.run(cmd+[str(src/'pair.py'),str(initial/'mesh'),str(d/'mesh'),initial.name,d.name],check=True)
    with (d/'mesh.log').open('x') as log:
        subprocess.run(cmd+[str(src/'check.py'),str(d/'mesh'),'--run','03_MV_Pixal3D'],stdout=log,stderr=subprocess.STDOUT,check=True)
    for k in (1,3):
        a,b=[Image.open(out/name/'mesh'/f'{k}_00001.png').convert("RGB") for name in (initial.name,d.name)]
        assert ImageChops.difference(a,b).getbbox() is None
    (d/'mesh.json').write_text(json.dumps(dict(start=start,seconds=round(time.time()-start,2))))
    print(d.name,(d/'mesh.json').read_text(),flush=True)
