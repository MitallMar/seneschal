"""Exercise the actual GDScript simulation. No external packages or services."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import argparse
import json
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("godot")
parser.add_argument("out", type=Path)
parser.add_argument("label")
parser.add_argument("--jobs", type=int, default=3, choices=(1,2,3,4))
parser.add_argument("--seeds",type=int,default=3)
parser.add_argument("--variants",action="store_true")
parser.add_argument("--modes",default="live,transit,equal,fixed,none")
parser.add_argument("--sites",default="0,1,2")
parser.add_argument("--duration",choices=["day","work"], default="day")
args=parser.parse_args()
out=args.out.resolve()/args.label
out.mkdir(parents=True,exist_ok=False)
seeds=[3417+113*i for i in range(args.seeds)]
cases=[]
for mode in args.modes.split(","):
    plans=[0,1,2,3]
    if args.variants and mode not in ("live","transit","equal","none","fixed","light_load"):
        plans=[1,2,3] if mode in ("poor","blind","no_swap","vision","reverse") else [2]
    for site,plan,seed in product(args.sites.split(","),plans,seeds):
        cases.append(f"{mode}/{site}/{plan}/{seed}/{args.duration}")


def run(i):
    data=out/f"{i}.jsonl"
    log=out/f"{i}.log"
    result=subprocess.run([args.godot,"--audio-driver","Dummy","--headless","--path",".",
        "--script","res://tests/batch.gd","--log-file",str(log),"--",str(data),*cases[i::args.jobs]],
        capture_output=True,encoding="utf-8",errors="replace")
    print(i,result.returncode,result.stdout[-200:],result.stderr[:220],flush=True)
    if "ERROR:" in log.read_text(encoding="utf-8") or result.returncode not in (0,1):
        raise RuntimeError(log)
    return [json.loads(row) for row in data.read_text(encoding="utf-8").splitlines()]


with ThreadPoolExecutor(max_workers=args.jobs) as pool:
    rows=[row for block in pool.map(run,range(args.jobs)) for row in block]
assert len(cases)==len(rows)
rows.sort(key=lambda r:(r["mode"],r["site"],r["plan"],r["seed"]))
(out/"all.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
print("rows",len(rows),"stalled",sum(r["stalled"] for r in rows))
assert not any(r["stalled"] or r["expiry"] for r in rows)
