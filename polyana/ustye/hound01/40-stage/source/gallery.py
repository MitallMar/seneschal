from pathlib import Path
import json,csv,sys
def collect(folder,label):
    qa=folder/"50-trials"
    base=folder/"60-gallery"
    summary=qa/(label+"-summary.csv")
    cases=[]
    with summary.open(encoding="utf-8-sig") as file:
        for record in csv.DictReader(file):
            if record["mode"] not in ("s","r") or record["model"] not in ("H4","M2","M1","L1"):continue
            cases.append({k:(v if k in ("model","mode","case") else float(v)) for k,v in record.items()})
    quiz=[dict(blind=r["blind"],pose=r["pose"]) for r in json.loads((folder/"90-review"/"key.json").read_text())]
    assert len(quiz)==72 and len(cases)==72
    for q in quiz:assert (base/"study"/q["blind"]).is_file()
    (base/"data.js").write_text("const profile="+json.dumps(dict(benchmark=cases,quiz=quiz),separators=(',',':'))+";\n",encoding="utf-8")
    print("ready",len(cases),len(quiz))
if __name__=="__main__":collect(Path(sys.argv[1]),sys.argv[2])
