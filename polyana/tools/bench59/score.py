import json,re,sys
from pathlib import Path
root=Path(__file__).resolve().parent/"runs"
def check(folder):
    if not re.fullmatch(r"[a-zA-Z]+-[0-9a-f]{8}",folder):raise ValueError(folder)
    p=root/folder
    log=(p/"ue.log").read_text(errors="replace")
    if folder.startswith("pcg-"):
        views=json.loads(re.findall("BENCH_VIEW (.*)",log)[-1])
        values=[[int(view[f"element_{i}"]["LabIndex"]) for i in range(view["totalElements"])] for view in views]
        assert values==[list(range(5)),list(reversed(range(5)))]
        print(values)
    elif folder.startswith("forest-"):
        evidence=json.loads(re.findall("BENCH_OK "+folder+r" \S+ (.*)",log)[-1])
        assert sorted(evidence)==list("ABCDEFGH")
        for key,(nanite,shape) in evidence.items():
            assert nanite==("PRESERVE_AREA" in shape)==(key in "ACDEH")
        a=[json.loads(i["content"][0]["text"]) for i in json.loads((p/"analysis.json").read_text())]
        names=[r["name"][-1] for r in a[2]["requests"] if "SM_tefocd1r_Var" in r["name"]]
        assert sorted(names)==sorted(evidence)
        assert sorted(x["message"].split()[1] for x in a[1]["messages"] if x["message"].startswith("BENCH_MESH "))==sorted(evidence)
        print(names)
    else:
        assert "BENCH_OK "+folder+" WindActive=False" in log
    print("PASS",folder)
for folder in sys.argv[1:]:check(folder)
