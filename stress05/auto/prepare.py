from pathlib import Path
src=Path("review/stress05/dolya-3d/tests")
s=(src/"probe.gd").read_text(encoding="utf8").replace("ticks < 20000","ticks < 120000").replace("var next_sample", """var jump:=0.
	var peak_tick:=0
	var hero:=0
	var previous=initial
	var next_sample""").replace("var visuals_ok", """for h in 3:
			var model_pos:Vector3=squad[h].model.position
			var actual=Vector2(model_pos.x,model_pos.z)
			assert(actual.distance_to(vis[h])<.001)
			var delta:float=previous[h].distance_to(actual)
			if delta>jump:
				jump=delta
				peak_tick=ticks
				hero=h
			previous[h]=actual
		var visuals_ok""").replace('"seconds":','"jump":jump,"tick":peak_tick,"hero":hero,"seconds":')
s=s.replace("var previous=initial","var previous=initial.duplicate()")
t=(src/"stress.gd").read_text(encoding="utf8").replace("r.cover=explore(r.samples)","r.cover=[]")
for name in ["control","review"]:
 p=Path(name)/"dolya-3d/tests"
 (p/"probe.gd").write_text(s,encoding="utf8")
 (p/"stress.gd").write_text(t,encoding="utf8")
 (Path(name)/"bench.py").write_bytes(Path("review/stress05/bench.py").read_bytes())
