"""Make a shuffled copy of unmodified Godot crops. Keep the key separately."""
from pathlib import Path
import random,json,shutil,sys
def blind(src,dst,keyfile):
    matrix=json.loads((src/"matrix.json").read_text())
    rows=[r for r in matrix["frames"] if r["asset"]=="M2" and r["span"]>=16 and r["pose"]!="strike"]
    assert len(rows)==72
    random.Random(261274).shuffle(rows)
    dst.mkdir(parents=True,exist_ok=False)
    for i,r in enumerate(rows):
        name=f"{i+1:02d}.png"
        shutil.copyfile(src/(r["id"]+".png"),dst/name)
        r["blind"]=name
    keyfile.write_text(json.dumps(rows,indent=2))
if __name__=="__main__":
    blind(*(Path(x) for x in sys.argv[1:]))
