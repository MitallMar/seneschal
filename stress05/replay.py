import pathlib,subprocess,sys,concurrent.futures as cf
from stats import read
p=pathlib.Path("dolya-3d/tests")
s=(p/"extended.gd").read_text(encoding="utf8")
s=s.replace("var next_sample", """var overlap_frames:=0
	var longest:=0
	var streak:=0
	var nearest:=INF
	var track=[]
	var next_sample""").replace("var vis: Array", """var nodes=[]
		for unit in squad:
			var v3:Vector3=unit.model.position
			nodes.append(Vector2(v3.x,v3.z))
		var sep:float=minf(nodes[0].distance_to(nodes[1]),minf(nodes[1].distance_to(nodes[2]),nodes[2].distance_to(nodes[0])))
		nearest=minf(sep,nearest)
		if sep<.72:
			overlap_frames+=1
			streak+=1
			longest=maxi(longest,streak)
		else: streak=0
		if ticks%10==1: track.append([ticks,sep,nodes])
		var vis: Array""").replace('"seconds":','"track":track,"nearest":nearest,"longest":longest,"frames":overlap_frames,"seconds":')
s=s.replace("if not is_free:", """if not is_free:
					print("bad tick ",ticks," hero ",k," ",v," offset ",w.offset," model ",mp," cell ",m.trail.cell(v)," path ",w.orders)""")
(p/"verify.gd").write_text(s,encoding="utf8")
s=(p/"extra.gd").read_text(encoding="utf8").replace("extended.gd","verify.gd").replace("r.cover=explore(r.samples)","r.cover=[]")
(p/"replay.gd").write_text(s,encoding="utf8")
dest=pathlib.Path("replay").resolve()
dest.mkdir(exist_ok=True)
pairs=read("main")
ids={i for i,v in pairs.items() if any(r["timeout"] for r in v[3])}
for mode in [0,1]:
    for k in ["close_s","ratio","spread","minsep"]:
        ids.add((min if k=="minsep" else max)(pairs,key=lambda i:pairs[i][3][mode][k]))
ids.update([2606,3935,4831,702,1447])
def run(i):
    f=dest/f"{i}.jsonl"
    if f.exists() and f.stat().st_size: return
    with (dest/f"{i}.log").open("wb") as stream:
        subprocess.run([sys.argv[1],"--headless","--path",str(p.parent.resolve()),"--log-file",str(dest/f"{i}.godot.log"),"--script","res://tests/replay.gd","--",str(f),str(i),str(i+1)],stdout=stream,stderr=stream,check=True,timeout=90)
with cf.ThreadPoolExecutor(3) as pool: list(pool.map(run,sorted(ids)))
for i,v in sorted(read("replay").items()):
    assert v[1:3]==pairs[i][1:3]
    for k,r in enumerate(v[3]):
        assert abs(r["frames"]/60-r["close_s"])<1e-5 and abs(min(2.2,r["nearest"])-r["minsep"])<1e-4
        orig=pairs[i][3][k]
        if not orig["timeout"]: assert all(r[j]==orig[j] for j in ("minsep","close_s","seconds","ratio","goal_error"))
        assert not r["timeout"] and r["goal_error"]<.01 and r["unsafe_ticks"]==orig["unsafe_ticks"]
        print(i,k,*[round(r[key],3) for key in ["seconds","minsep","close_s","ratio"]],round(r["longest"]/60,3))
