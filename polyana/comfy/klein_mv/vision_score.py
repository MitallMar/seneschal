"""Audit matched inputs, timing and batch verdicts without showing the key to a model."""
import json,re,statistics,sys
from pathlib import Path
out=Path(sys.argv[1])
def read(p):
    return json.loads(p.read_text(encoding="utf-8"))
def rows(name):
    return {f.stem: read(f) for f in (out/name).glob("*_?.json")}
q=rows("qwen_repeat")
assert len(q)==20
for key,r in q.items():
    group,k=key.split("_")
    assert read(out/group/(k+".json"))["answer"]["text"][0]==r["answer"]
for name in sys.argv[2:]:
    table=rows(name)
    assert table.keys()==q.keys()
    for key,r in table.items():
        assert all(r[k]==q[key][k] for k in ("png_sha256","prompt_sha256"))
    print(name, "GPU peak MiB", max(r["gpu_peak_mib"] for r in table.values()),
          "torch allocated/reserved",*(max(r.get(k,0) for r in table.values()) for k in ("peak_allocated_mib","peak_reserved_mib")))
    for mode in ("vision01","guided01","crop01",""):
        vals=[r["seconds"] for k,r in table.items() if k.startswith(mode)]
        print(mode or "all","sum",round(sum(vals),2),"median",statistics.median(vals))
    for k in "ABCDEGH":
        ans=table["guided01_"+k]["answer"]
        votes=set(re.findall(r"\b(?:PASS|FIX)\b",ans))
        print(k,sorted(votes),"expected", "PASS" if k=="A" else "FIX")
    for k in "ABCDE":
        print(k,table["vision01_"+k]["answer"].splitlines()[:2])
