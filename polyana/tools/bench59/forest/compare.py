from pathlib import Path
import json,statistics as st,csv
root=Path(__file__).resolve().parent
def read(n):return json.loads((root/n).read_text())
win=read("windows.json")
allrows=[]
for tag in ("main","detail","repeat"):
    for k,r in read(tag+"/summary.json").items():
        v=win[k]
        g=v["gpu"]
        s=r["stats"]
        a=v["assets"]
        assert g["metric"]=="gpuwork_union" and g["gpu_frame_count"]>110
        allrows.append(dict(window=k,n=g["gpu_frame_count"],csv=s["GPUTime"][0],insights=g["gpu_time_ms"]["p50"],diff=round(abs(g["gpu_time_ms"]["p50"]-s["GPUTime"][0]),3),p95=g["gpu_time_ms"]["p95"],frame=s["FrameTime"][0],game=s["GameThreadTime"][0],shadow=s.get("GPU/ShadowDepths",["-"])[0],assets=a["total_matched"],over=g["over_budget_count"]))
with (root/"comparison.csv").open("w",newline="") as f:
    writer=csv.DictWriter(f,fieldnames=allrows[0].keys())
    writer.writeheader()
    writer.writerows(allrows)
print(" ".join(allrows[0]))
for r in allrows:print(*r.values())
print("median",st.median(r["diff"] for r in allrows),"total",sum(r["n"] for r in allrows))
print("checks",read("main/before.json")==read("after.json"),len(list(root.glob("*/*.png"))))
