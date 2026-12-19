"""Summary of seeded pairs. Run from stage2. Output is local evidence."""
import argparse, csv, json, statistics as stats
from collections import defaultdict
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('folder', type=Path)
opts=p.parse_args()
rows=[json.loads(line) for line in (opts.folder/'all.jsonl').read_text(encoding="utf-8").splitlines()]
groups=defaultdict(list)
for item in rows:
    assert not item["stalled"], (item["seed"],item["site"],item["plan"])
    assert item["dug"] >= item["delivered"] >= 0
    assert min(item["hp"]) >= 0
    assert item["ambush"] <= item["battles"] <= item["meet"]
    groups[(item["mode"],item["site"],item["plan"])].append(item)
out=[]
for k,g in sorted(groups.items()):
    m={"mode":k[0],"site":k[1],"plan":k[2],"n":len(g)}
    for key in ["meet","ambush","battles","avoided","wounds","lost","harm","delay","dug","delivered",
                "seconds","commands","auto","false","scout_first","guards_first","night_attacks",
                "road_attacks","signals_lost","rotations","ms","downs","reports_on_road","field_pauses",
                "work_time","hand_time","post_time","marks","alerts","automatic_dodges","dropped","breaks","slept","spent_away"]:
        m[key]=round(stats.mean(i[key] for i in g),2)
    for field in ("leads","buffers"):
        values=[x for i in g for x in i[field]]
        m[field+"_n"]=len(values)
        m[field+"_median"]=stats.median(values) if values else None
        m[field+"_range"]=(min(values),max(values)) if values else None
    n=sum(i["meet"] for i in g)
    m["avoid_pct"]=round(100*sum(i["avoided"] for i in g)/n,1) if n else None
    m["peace"]=sum(i["battles"]==0 for i in g)
    m["quiet"]=sum(i["alerts"]==0 for i in g)
    m["failed"]=sum(i["delivered"]==0 for i in g)
    m["any_ambush"]=sum(i["ambush"]>0 for i in g)
    m["any_contact"]=sum(i["meet"]>0 for i in g)
    m["any_wound"]=sum(i["wounds"]>0 for i in g)
    m["any_loss"]=sum(i["lost"]>0 for i in g)
    m["any_drops"]=sum(i["dropped"]>0 for i in g)
    m["no_wounds_with_goods"]=sum(i["wounds"]==0 and i["delivered"]>0 for i in g)
    m["all_home"]=sum(i["result"]=="Груз доставлен" and i["lost"]==0 for i in g)
    m["median_delivery"]=stats.median(i["delivered"] for i in g)
    m["delivery_sd"]=round(stats.pstdev(i["delivered"] for i in g),2)
    m["deliver_min"]=min(i["delivered"] for i in g)
    m["deliver_max"]=max(i["delivered"] for i in g)
    m["hourly"]=round(sum(i["delivered"] for i in g)*3.6/sum(i["seconds"] for i in g),3)
    out.append(m)
with (opts.folder/'rollup.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f, fieldnames=out[0].keys())
    w.writeheader()
    w.writerows(out)
for key in sorted({(x["seed"],x["site"]) for x in rows if x["mode"]=="transit"}):
    checkpoints=[i for i in rows if (i["seed"],i["site"])==key and i["mode"]=="transit"]
    assert len({i["paths"] for i in checkpoints})==1 and checkpoints[0]["paths"]!=0,key
print("rows",len(rows),"groups",len(groups),"p95 ms",sorted(i["ms"] for i in rows)[int(.95*(len(rows)-1))])
