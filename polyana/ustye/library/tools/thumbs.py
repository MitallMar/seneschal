"""Plan a local render for human browsing. No source file is modified."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from registry import read_catalog,version,slot,Files,selected,write_json,require

def plan(art,cards,only=()):
    files=Files(art)
    jobs=[]
    for c,v in selected(cards,True):
        if only and c['id'] not in only and c['id']+'@'+v['rev'] not in only:continue
        f=slot(v)
        m=f.get("model")
        if not m or m["extensions"] or m["triangles"]>240000 or v["rights"]=="external":
            continue
        i=int(c["id"][3:])
        if c["id"]=="DI-0001" and v["rev"] not in ("v08","v09","v11") or c['kind']=="people" and v["rev"]=="models02" and i>=43:continue
        require(files.describe(f["path"])["sha256"]==f["sha256"],"Изменён "+f["path"])
        yaw,tilt=(206,11) if c['kind']=="people" else (218,26)
        if c['kind'] in ("land","prop"):yaw,tilt=150,26
        if i in (4,5,20,21,22,28):yaw,tilt=29,31
        if i==3:yaw,tilt=207,43
        if i==8:yaw,tilt=37,22
        if i==12:yaw,tilt=18,54
        if i==24:yaw,tilt=319,22
        if i==1:yaw,tilt=223,36
        if i==2:yaw,tilt=220,28
        action,sec={1:("strike",13/60),2:("run",0),3:("flankRight",34/60),4:("K01_Ambush",.9),8:("M3_Charge",.35),
                    12:("M4_Cover",.58),14:("M5_Wait",.33),17:("M6_Wait",.16),
                    20:("F02_Run",.18),21:("F04_Open",.4),22:("F05_Wait",0)}.get(i,("",0))
        if i==2 and v["rev"] in ("v08","v09"):yaw,tilt,action,sec=226,33,"alert",0.0
        if i==1 and v["rev"]=="v11":yaw,tilt,action,sec=109,16,"run",3/60
        jobs.append(dict(id=c["id"]+"@"+v["rev"],name=f["sha256"],sha256=f["sha256"],
           path=(art/f["path"]).resolve().as_posix(),yaw=yaw,tilt=tilt,triangles=m["triangles"],
           action=action,sec=sec,style="clay" if i==2 and v["rev"]=="v07" else "auto"))
    return jobs
if __name__=="__main__":
    art,catalog,out=map(Path,sys.argv[1:4])
    jobs=plan(art.resolve(),read_catalog(catalog),sys.argv[4:])
    write_json(out,jobs,new=True)
    print("planned",len(jobs))
