"""Report process wall intervals separately from submission and GPU measurements."""
import numpy as np
from pathlib import Path
import json,csv,sys

def write(path,rows):
    with path.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

def calc(root,prefix):
    summaries=[]
    runs=[]
    system=None
    for span in (16,32):
        for suffix in ("s","r"):
            folder=root/(prefix+str(span)+suffix)
            records=json.loads((folder/"bench.json").read_text())
            machine=records["system"]
            if system==None:system=machine
            assert machine==system and machine["size"]==[1920,1080] and machine["vsync"]==0
            samples=records["cases"]
            assert samples[0]["units"]==samples[-1]["units"]==0
            baseline=None
            for i,rec in enumerate(samples):
                n=rec["units"]
                fields=rec["fields"]
                x=np.fromfile(folder/rec["file"],dtype="<f8").reshape(rec["cycles"],rec["frames"],len(fields))
                assert np.isfinite(x).all() and rec["cycles"]>=3
                assert rec["positive"]>=.99*x.shape[0]*x.shape[1]
                assert np.all(x[:,:,1]==np.arange(rec["frames"])) and np.all(x[:,:,2]>0.)
                count,version,m,mode=rec["case"].split("-")
                assert int(count)==n and int(m)==span
                if n:
                    assert rec["materials"]==(6 if "m" in mode else 1)
                    assert rec["tex_width"]==1024*int(version[1])
                info=dict(case=rec["case"],order=i,n=n,model=version,span=span,mode=mode,tris=rec["triangles"])
                def reduce(sample):
                    row={}
                    for key in fields[2:]:
                        values=sample[:,fields.index(key)]
                        row[key]=round(float(np.median(values)),4)
                        if key.endswith("_ms"):
                            row[key+"_p95"]=round(float(np.percentile(values,95)),4)
                    return row
                for j,run in enumerate(x):
                    runs.append({**info,"trial":j+1,**reduce(run)})
                metrics=reduce(x.reshape(-1,len(fields)))
                if baseline is None:baseline=metrics
                if mode=="s":
                    # One skinned mesh and one two-triangle footprint per unit.
                    expected=rec["triangles"]+2*n
                    actual=metrics["primitives"]-baseline["primitives"]
                    if abs(actual-expected)>1:
                        raise ValueError(f"{info}: visible {actual} expected {expected}")
                if mode=="sn":assert metrics["shadow_calls"]==0
                summaries.append({**info,"frames":len(x)*len(x[0]),**metrics})
    write(root/(prefix+"-summary.csv"),summaries)
    write(root/(prefix+"-runs.csv"),runs)
    (root/(prefix+"-system.json")).write_text(json.dumps(system,ensure_ascii=False,indent=2),encoding="utf-8")
    print(system)
    for r in summaries:
        if r["span"]==16 and (r["mode"]=="s" and (r["model"]=="M2" or r["n"]==24) or r["mode"] in ("sm","sn","sf","sc","sb")):
            print(r["case"],*(r[k] for k in ("wall_ms","wall_ms_p95","animate_ms","viewport_cpu_ms","viewport_gpu_ms","calls","texture_mib")))
    print("REPORT",len(summaries),"cases",len(runs),"runs",sum(r["frames"] for r in summaries),"frames")

if __name__=="__main__":calc(Path(sys.argv[1]),sys.argv[2])
