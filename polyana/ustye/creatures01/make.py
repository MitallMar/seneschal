"""Run from any directory with the project's Python environment and -I -B -X utf8."""
import argparse
import os
from pathlib import Path
import sys
import time

START=time.perf_counter()
for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[k]="1"
sys.path.insert(0,str(Path(__file__).resolve().parent))
from forge.io_core import SRC, require
from forge.pipeline import Pipeline


def main():
    parser=argparse.ArgumentParser(description="Сборка и приёмка Лобачей")
    parser.add_argument("--card",type=Path,default=SRC/"cards/m3.json")
    parser.add_argument("--work",type=Path,default=Path("C:/Polyana/_work/Ustye/Creatures01/store"))
    parser.add_argument("--blender",type=Path,default=Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"))
    parser.add_argument("--godot",type=Path,default=Path("C:/Deepseek/_tools/godot-4.8"))
    parser.add_argument("--one", choices=["taran","scoop","scoop.clay"])
    parser.add_argument("--deliver",type=Path,help="New local review directory, or verify identical prior release")
    args=parser.parse_args()
    require(not (args.one and args.deliver),"release requires full family")
    pipe=Pipeline(args)
    if args.one:
        pipe.form(*args.one.split("."))
    else:
        pipe.form("taran")
        pipe.form("scoop")
        pipe.form("scoop","clay")
        pipe.stand()
    summary=pipe.summary()
    if args.deliver:
        from forge.delivery import release
        release(pipe,args.deliver.resolve())
    elapsed=time.perf_counter()-START
    events=pipe.store.events
    hits=sum(e["reason"]=="verified" for e in events)
    job=pipe.store.close(dict(results=summary,seconds=round(elapsed,3),hits=hits))
    print(f"PASS {job} {elapsed:.2f} s, checked cache {hits}/{len(events)}, built:",
          ",".join(e["step"] for e in events if e["reason"]!="verified") or "none")
    for item,x in summary.items():
        state="equal to base" if x["reused_motion"] else "measured"
        print(f"{item} {x['clips']} clips {x['poses']} poses {x['phases']} supports {x['joins']} joins "
              f"({state}) · {x['peak_mm']} mm {x['witness'][0]} @{x['witness'][1]} · {x['movie']} film frames")
    if pipe.group:
        print("family",pipe.group.value["movie"]["frames"],"frames")
    if args.deliver:
        print(args.deliver.resolve()/"index.html")


if __name__=="__main__":
    main()
