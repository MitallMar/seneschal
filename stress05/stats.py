import json,sys,statistics as st,collections,pathlib
def read(folder):
    pairs={}
    for path in pathlib.Path(folder).glob("*.jsonl"):
        for l in path.read_text(encoding="utf8").splitlines():
            if not l.endswith("]"): continue
            r=json.loads(l)
            assert r[0] not in pairs
            pairs[r[0]]=r
    return pairs
def report(pairs):
    print("pairs",len(pairs))
    rej=collections.Counter()
    for i,starts,targets,rows,errs,n in pairs.values():
        rej.update(errs)
        assert rows[0]["cover"][0]==rows[1]["cover"][0]
        for r in rows:
            assert r["cover"]==sorted(r["cover"])
    print("reject",rej)
    for k in (0,1):
        a={i:v[3][k] for i,v in pairs.items()}
        count=lambda f:sum(bool(f(r)) for r in a.values())
        print(k,"timeout,unsafe,goal err,close,>0.5s,>2x,>10m",count(lambda r:r["timeout"]),count(lambda r:r["unsafe_ticks"]),count(lambda r:r["goal_error"]>.01),count(lambda r:r["minsep"]<.72),count(lambda r:r["close_s"]>.5),count(lambda r:r["ratio"]>2),count(lambda r:r["spread"]>10))
        for key in ["minsep","ratio","seconds","close_s","spread"]:
            vals=[r[key] for r in a.values()]
            i=(min if key=="minsep" else max)(a,key=lambda i:a[i][key])
            print(key,"median",round(st.median(vals),3),"worst",i,round(a[i][key],4))
    for j in [1,-1]:
        vals=[[ (r["cover"][j]-r["cover"][0])*(500/600)**2 for r in v[3]] for v in pairs.values()]
        x,y=zip(*vals)
        print(j,"avg m2",st.mean(x),st.mean(y),"gain%",100*(sum(y)/sum(x)-1),"split wins",sum(b>a for a,b in vals))
if __name__=="__main__":
    report(read(sys.argv[1]))
