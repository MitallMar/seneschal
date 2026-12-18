from stats import *
base=pathlib.Path(sys.argv[1])
def clean(folder):
    pairs=read(folder/"main")
    replay=read(folder/"replay") if (folder/"replay").exists() else {}
    for i,v in pairs.items():
        for k,r in enumerate(v[3]):
            if r["timeout"] and i in replay:
                q=replay[i][3][k]
                assert replay[i][1:3]==v[1:3] and not q["timeout"]
                for key in r:
                    if key!="cover": r[key]=q[key]
    return pairs
for folder in ["main","fog"]:
    old,new=[clean(f) if folder=="main" else read(f/"fog") for f in [base,pathlib.Path(".")]]
    print(folder,len(new))
    assert set(new)==set(old)
    for i in new:
        assert old[i][1:3]==new[i][1:3] and old[i][4:]==new[i][4:]
        for k in range(2):
            r=new[i][3][k]
            assert r["cover"][0]==old[i][3][k]["cover"][0]
            assert not r["timeout"] and r["goal_error"]<.01
            assert r["distance"]==old[i][3][k]["distance"]
    for k in (0,1):
        for p in (old,new):
            a=[v[3][k] for v in p.values()]
            print(k,"close,>0.5s,unsafe,minsep,max close,ticks,mean m2",sum(r["minsep"]<.72 for r in a),sum(r["close_s"]>.5 for r in a),sum(r["unsafe_ticks"] for r in a),min(r["minsep"] for r in a),max(r["close_s"] for r in a),sum(round(60*r["seconds"]) for r in a),st.mean((r["cover"][1]-r["cover"][0])*25/36 for r in a))
        print("new failures",[i for i in new if new[i][3][k]["minsep"]<.72<=old[i][3][k]["minsep"]][:15])
