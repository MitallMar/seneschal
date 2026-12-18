from stats import *
p=read("main")
fog=read("fog")
replay=read("replay")
assert set(p)==set(range(5000)) and set(fog)==set(range(200))
for i,v in p.items():
    for k,r in enumerate(v[3]):
        if r["timeout"]:
            print("extended",i,k)
            q=replay[i][3][k]
            assert v[1:3]==replay[i][1:3] and q["seconds"]>r["seconds"]
            for key in r:
                if key!="cover": r[key]=q[key]
for data in [p,fog]:
    for k in (0,1):
        a=[v[3][k] for v in data.values()]
        print("mode",k,"<10cm",sum(r["minsep"]<.1 for r in a),"ticks",sum(round(r["seconds"]*60) for r in a),"max seconds",max(r["seconds"] for r in a))
    for j in [1]:
        vals=[[ (r["cover"][j]-r["cover"][0])*(500/600)**2 for r in v[3]] for v in data.values()]
        x,y=zip(*vals)
        print(j,"avg m2",st.mean(x),st.mean(y),"gain%",100*(sum(y)/sum(x)-1),"split wins",sum(b>a for a,b in vals))
    for i,v in data.items():
        for r in v[3]:
            assert not r["timeout"]  and r["goal_error"]<.01
    print("unsafe frames",sum(r["unsafe_ticks"] for v in data.values() for r in v[3]))
    for k in [0,1]:
        a={i:v[3][k] for i,v in data.items()}
        for key in ["minsep","ratio","seconds","close_s","spread"]:
            i=(min if key=="minsep" else max)(a,key=lambda i:a[i][key])
            print(k,key,i,round(a[i][key],4))
        print("close, long, ratio>2",sum(r["minsep"]<.72 for r in a.values()),sum(r["close_s"]>.5 for r in a.values()),sum(r["ratio"]>2 for r in a.values()))
