"""Offline release readback. Standard library only, no editor or rendering required."""
import argparse
import os
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from forge.io_core import ART, read, require, sha, sources, write
from forge.store import inventory


def verify(root, expected=None, check_sources=True):
    started=time.perf_counter()
    root=root.resolve()
    file=root/"release.json"
    digest=sha(file)
    require(expected is None or digest.lower()==expected.lower(), "receipt hash differs")
    stamp=read(file)
    files=inventory(root)
    missing=[f for f,v in stamp["files"].items() if files.get(f)!=v]
    require(not missing,f"{len(missing)} changed or missing {missing[:5]}")
    if check_sources:
        sources(stamp["sources"])
    cfg=read(root/"stage/config.json")
    require(set(cfg["models"])==set(stamp["summary"]),"roster mismatch")
    summaries={}
    for name,row in stamp["summary"].items():
        folder=root/name
        proof=read(folder/"proof.json")
        m=read(root/"stage"/(name+".json"))
        route=read(folder/"route.json")
        r=proof["checks"]
        require(files["stage/"+name+".glb"]==row["glb"]==proof["body"],"model digest")
        require(r["errors"]==[] and r["samples"]==row["poses"]==proof["collisions"]["samples"]
                and len(m["joins"])==r["joins"]==row["joins"] and set(m["clips"])==set(route["clips"])
                and len(m["clips"])==r["clips"],"proof coverage")
        require(all(len(c["root"])==len(route["clips"][k]["root"]) and
                    all(x==y[1:] and abs(y[0]-i/route["root_rate"])<1e-8
                        for i,(x,y) in enumerate(zip(c["root"],route["clips"][k]["root"])))
                    for k,c in m["clips"].items()),"motion table")
        require(proof["views"]["movie"]["sha256"]==files[name+"/movie.mp4"],"film hash")
        require(all(x["value"]<=x["limit"] for x in r["worst"].values()),"gate failure")
        if row["reused_motion"]:
            finish=read(folder/"finish.json")
            require(proof["reused"] and proof["reused"]["before"]!=proof["reused"]["after"] and
                    finish["before"]["protected"]==finish["after"]["protected"] and
                    finish["before"]["appearance"]!=finish["after"]["appearance"] and
                    finish["finish"]==row["glb"] and
                    any(b["glb"]==finish["base"] and b["proof"]==row["proof"] for b in stamp["summary"].values()),
                    "material proof")
        peak=r["worst"]["pad_mm"]
        hz=m["spec"]["rate"]["measure"]
        pair=peak["pair"]
        require(peak["sample"] in pair, "peak witness")
        takes=read(folder/"takes.json")
        frames=["worst_pad_mm.png","other_pad_mm.png"]
        observed=[round(x["time"]*hz) for x in takes if x["file"] in frames and x["clip"]==peak["clip"]]
        require(sorted(observed)==sorted(pair) and observed[0]==peak["sample"],"witness pair")
        for f in [*frames,"hero.png","field.png","far.png"]:
            require(name+"/"+f in stamp["files"],"missing still "+f)
        summaries[name]=dict(model=row["glb"],clip=peak["clip"],samples=observed,hz=hz,
                             mm=peak["value"],frames=frames,reused=row["reused_motion"])
    return dict(receipt=digest,files=len(stamp["files"]),sources="checked" if check_sources else "not checked",
                variants=summaries,seconds=round(time.perf_counter()-started,3))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",nargs="?",type=Path,default=ART/"Creatures01/v02")
    parser.add_argument("--expect",help="SHA-256 of trusted release.json")
    parser.add_argument("--standalone",action="store_true",help="Omit external donor files and mark them unchecked")
    parser.add_argument("--json",action="store_true")
    args=parser.parse_args()
    result=verify(args.folder,args.expect,not args.standalone)
    if args.json:
        import json
        print(json.dumps(result,ensure_ascii=False))
        return
    print(f"Checked {result['files']} release files in {result['seconds']} s. External sources {result['sources']}.")
    for k,item in result["variants"].items():
        print(f"{k} {item['clip']} {item['mm']:.4f} mm, samples {item['samples']} at {item['hz']} Hz",
              "same motion" if item["reused"] else "original proof")
        print(args.folder/k," · ",*item["frames"],"hero.png")


if __name__=="__main__":
    main()
