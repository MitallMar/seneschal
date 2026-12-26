"""Measure only the rendered subject. Preserve the original pixels."""
from pathlib import Path
import numpy as np
from PIL import Image
import json,sys,collections,csv

def rgb(p):
    with Image.open(p) as im:return np.asarray(im.convert("RGB"),dtype=np.int16)
def compare(src):
    model=json.loads((src/"matrix.json").read_text())
    frames={x["id"]:x for x in model["frames"]}
    groups=collections.defaultdict(list)
    table=[]
    for a,b in [("M2","M2r"),("H2","M2"),("M2","L2"),("H2","L2"),("H4","H2"),("M4","M2"),("M2","M1"),("L2","L1"),("H4","L1")]:
        for id,f in frames.items():
            if f["asset"]!=a:continue
            base=id.split("_",1)[1]
            other=b+"_"+base
            if other not in frames:continue
            g=frames[other]
            assert all(f[k]==g[k] for k in ("pose","tick","span","yaw","pitch","torch","silhouette","metre","crop"))
            aa=rgb(src/(id+".png"))
            bb=rgb(src/(other+".png"))
            row={"a":a,"b":b,"view":base,"span":f["span"],"tick":f["tick"]}
            if f["silhouette"]:
                ma=aa.mean(-1)<127
                mb=bb.mean(-1)<127
                assert ma.any() and mb.any()
                row.update(kind="mask",pixels=int((ma|mb).sum()),iou=float((ma&mb).sum()/(ma|mb).sum()),changed=int((ma^mb).sum()))
            else:
                if f["span"]>=16.:
                    mask_name=base.replace("day","shape").replace("fire","shape")
                    mask=rgb(src/("M2_"+mask_name+".png")).mean(-1)<128
                    assert mask.sum()>300
                else:
                    # Warm, saturated animal against the near-neutral studio floor.
                    mask=(aa[:,:,0]>aa[:,:,2]+12)|(bb[:,:,0]>bb[:,:,2]+12)
                    assert mask.sum()>20000
                error=np.abs(aa-bb)[mask].mean(-1)
                row.update(kind="rgb",pixels=int(mask.sum()),mae=float(error.mean()),p95=float(np.percentile(error,95)),gt12_pct=float(100*(error>12).mean()))
            key=(a,b,row['kind'],f["span"] if f["span"]>=16 else 0)
            groups[key].append(row)
            table.append(row)
    summary={}
    for (a,b,kind,size),rows in groups.items():
        fields=["iou","changed"] if kind=="mask" else ["mae","p95","gt12_pct"]
        stats={k:round(sum(r[k] for r in rows)/len(rows),5) for k in fields}
        data={"n":len(rows),**stats}
        if kind=="mask":
            data['min_iou']=min(r['iou'] for r in rows)
            data['max_changed']=max(r['changed'] for r in rows)
        label=f"{a}-{b}-{kind}-{int(size)}"
        summary[label]=data
        print(label,data)
    with (src/"pixels.csv").open("w",encoding="utf-8",newline="") as out:
        w=csv.DictWriter(out,fieldnames=["a","b","view","span","tick","kind","pixels","iou","changed","mae","p95","gt12_pct"])
        w.writeheader()
        w.writerows(table)
    (src/"comparison.json").write_text(json.dumps(summary,indent=2))
if __name__=="__main__":compare(Path(sys.argv[1]))
