"""Seeded journeys in the real Cavern14 project. Stock Godot, no input scripts."""
import argparse
import concurrent.futures
import itertools
import json
import pathlib
import subprocess
import statistics

p=argparse.ArgumentParser()
p.add_argument("engine")
p.add_argument("out",type=pathlib.Path)
p.add_argument("label")
p.add_argument("--seeds",type=int,default=16)
p.add_argument("--jobs",type=int,choices=(1,2,3),default=3)
p.add_argument("--modes",default="live,transit,equal,fixed,none")
p.add_argument("--sites",default="0,1,2")
p.add_argument("--read",action="store_true")
a=p.parse_args()
folder=(a.out/a.label).resolve()
cases=[]
for mode in a.modes.split(","):
    plans=[0,1,2,3] if mode in ["live","transit","equal","none","fixed"] else ([3] if mode=="stand_ground" else [2])
    for site,plan,index in itertools.product(a.sites.split(","),plans,range(a.seeds)):
        cases.append(f"{3417+113*index}/{site}/{plan}/{mode}")


def run(worker):
    sub=cases[worker::a.jobs]
    trace=folder/f"worker-{worker}.log"
    result=subprocess.run([a.engine,"--audio-driver","Dummy","--headless","--path",".",
        "--quit-after","2","--script","res://tests/run.gd","--log-file",str(trace),
        "--",str(folder),*sub],capture_output=True,encoding="utf-8",errors="replace")
    print("job",worker,"exit",result.returncode,"trips",len(sub),result.stderr[-180:],flush=True)
    if "ERROR:" in trace.read_text(encoding="utf-8") or result.returncode not in (0,1):
        raise RuntimeError(trace)


if not a.read:
    folder.mkdir(parents=True,exist_ok=False)
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        list(pool.map(run,range(a.jobs)))
rows=[]
for spec in cases:
    path=folder/("trip-"+spec.replace("/","-")+".json")
    trip=json.loads(path.read_text(encoding="utf-8"))["summary"]
    assert spec==trip["case"]
    assert trip["dug"]>=trip["delivered"]>=0 and min(trip["hp"])>=0
    assert trip["battles"]<=trip["meet"] and trip["skirmishes"]<=trip["battles"]
    assert trip["battles"]+trip["avoided"]==trip["meet"],spec
    if "records" in trip:
        assert sum(1 for row in trip["records"] if row[7]>=0)==trip["meet"],spec
        assert sum(1 for row in trip["records"] if row[8]>=0)==trip["battles"],spec
    if trip["mode"]=="none":
        assert trip["meet"]==0 and trip["lost"]==0 and trip["auto"]==4,spec
    if trip["mode"]=="transit":assert trip["battles"]==0 and trip["harm"]==0,spec
    rows.append(trip)
(folder/"all.jsonl").write_text("".join(json.dumps(i,ensure_ascii=False)+"\n" for i in rows),encoding="utf-8")
failed=[i["case"] for i in rows if i["expiry"] or i["stalled"]]
print("trips",len(rows),"p95 ms",round(statistics.quantiles([i["ms"] for i in rows],n=20)[18]),"timeouts",failed[:20])
assert not failed
if len(rows)>5:
    print("trips with losses",sum(i["lost"]>0 for i in rows),"worst automatic pauses",max(i["auto"] for i in rows))
for key in {(i["seed"],i["site"]) for i in rows if i["mode"]=="transit"}:
    group=[i for i in rows if i["mode"]=="transit" and (i["seed"],i["site"])==key]
    assert len({i["paths"] for i in group})==1 and group[0]["paths"]!=0,key
