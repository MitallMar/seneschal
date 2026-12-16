from pathlib import Path
import sys,re,json,csv,statistics as st,math
root=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def extract(tag):
    out=root/tag
    rows=read(out/"rows.json")
    assert len(rows)==2295 and len(set(tuple(r[3]) for r in rows))==1
    print(tag,rows[0][3])
    log=(root/"forest.log").read_text(encoding="utf-8-sig",errors="replace")
    matches=re.findall(r"BF_START_("+tag+r"\d\d) .*?BF_END_\1 .*?Capture Ended. Writing CSV to file : [^\n]+/(Profile\(\d+_\d+\).csv)",log,re.S)
    assert len(matches)==9,matches
    data={}
    for j,(key,name) in enumerate(matches):
        assert key==tag+str(j//3)+str(j%3)
        f=Path("C:/Polyana/Unreal/Forest59_1212/Saved/Profiling/CSV")/name
        if not (out/name).exists():(out/name).write_bytes(f.read_bytes())
        raw=list(csv.reader((out/name).read_text(encoding="utf-8-sig",errors="replace").splitlines()))
        assert raw[0]==raw[-2] and len(raw)==123
        cols={k:list(map(float,col)) for k,col in zip(raw[0],zip(*raw[1:-2])) if k.startswith("GPU/") or k in ("GPUTime","FrameTime","RenderThreadTime","GameThreadTime","RHIThreadTime","GPUMem/LocalUsedMB")}
        sect=rows[j*255+100:j*255+221]
        err=max(abs(x-y) for r,n in zip(sect,sect[1:]) for x,y in zip(r[4],n[2]))
        assert err<0.03 and all(abs(r[2][-1]-rows[100][2][-1])<.001 for r in sect),err
        cols["Tick"]=[1000*(b[1]-a[1]) for a,b in zip(sect,sect[1:])]
        values={k:[round(v,3) for v in (st.median(a),sorted(a)[113],max(a),st.mean(a))] for k,a in cols.items()}
        data[key]=dict(csv=name,stats=values,over33=sum(v>1000/30 for v in cols["FrameTime"]),err=err)
        print(key,*(values[k][:2] for k in ("FrameTime","GPUTime","Tick")),data[key]["over33"],sorted([(a[0],k[4:]) for k,a in values.items() if k.startswith("GPU/")],reverse=True)[:3])
    (out/"summary.json").write_text(json.dumps(data,indent=2))
if __name__=="__main__":extract(sys.argv[1])
