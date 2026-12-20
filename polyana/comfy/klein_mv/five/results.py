"""Read the reviewed decisions and produce direct comparisons and counts."""
from pathlib import Path
import sys,json,statistics,re,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from batch import items,out,Image,ImageChops

run=Path(sys.argv[1])
def read(path):return json.loads(path.read_text(encoding="utf-8-sig"))
def reports(mode):
    p=run/(mode+"-review.json")
    if not p.exists():return {}
    data=read(p)
    assert len(data)==5 and len({i["id"] for i in data})==5
    for i in data:
        assert re.fullmatch(r"[PX?]{4}",i["grade"]) and i["target"] in ("F","B","L","R","NONE","REBUILD")
    return {i["id"]:i for i in data}
control=read(run/"control.json")
modes={name:reports(name) for name in ("descriptions","visual")}
for name,rows in modes.items():
    if not rows:continue
    scores=dict(hit=0,miss=0,abstain_error=0,correct_pass=0,false_alarm=0,abstain_pass=0)
    for obj,d in items(run):
        idx=obj["id"]
        key=control[idx][0]
        grade=rows[idx]["grade"]
        print(name,idx,key,grade,rows[idx]["target"])
        for c,r in zip(key,grade,strict=True):
            scores[{"XX":"hit","XP":"miss","X?":"abstain_error","PP":"correct_pass","PX":"false_alarm","P?":"abstain_pass"}[c+r]]+=1
    print(name,scores)
    (run/(name+"-score.json")).write_text(json.dumps(scores,indent=2))
for k in ["text","turn","mesh","qa","fix/checked","alt/checked"]:
    vals=[read(d/(k+".json"))["seconds"] for obj,d in items(run) if (d/(k+".json")).exists()]
    print(k,len(vals),round(sum(vals),2))
observed=[read(f) for f in (run/"molmo").glob("*_*.json")]
print("molmo",len(observed),[round(sum(r[k] for r in observed),2) for k in ("seconds","prompt_tokens","generated")])
for obj,d in items(run):
    if (d/"qa.json").exists():
        info=read(d/"qa.json")
        print(obj['id'],[info[k] for k in ['triangles','boundary_edges','edges_over_two','collapsed_edges','images']])
