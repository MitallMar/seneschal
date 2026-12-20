"""Stage the selected second design and its views without replacing the blind test."""
from pathlib import Path
import sys,json,shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
from batch import items,out,Image,ImageChops
run=Path(sys.argv[1])
alternate={o["id"]:(o,d) for o,d in items(run/"rebuild02")}
for obj,d in items(run):
    key=obj["id"]
    if key not in alternate:continue
    alt,path=alternate[key]
    assert alt["criteria"]==obj["criteria"]
    start=out/path.name
    dest=out/d.name/"rebuild"
    dest.mkdir(exist_ok=True)
    for p in [start/"text/text_00001_.png",*(start/"turn").glob("*.png")]:
        if not (dest/p.name).exists(): shutil.copyfile(p,dest/p.name)
        assert p.read_bytes()==(dest/p.name).read_bytes()
    target=d/"rebuild"
    target.mkdir(exist_ok=True)
    for stage in ["text","turn"]:
        for p in (path/stage).glob('*.json'):
            if not (target/p.name).exists():shutil.copyfile(p,target/p.name)
            assert p.read_bytes()==(target/p.name).read_bytes()
    (d/"alternate.json").write_text(json.dumps(alt,ensure_ascii=False,indent=2),encoding="utf-8")
