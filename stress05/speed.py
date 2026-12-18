from pathlib import Path
p=Path("dolya-3d/tests")
s=(p/"probe.gd").read_text(encoding="utf8")
s=s.replace("var next_sample", """var jump:=0.
	var before=initial
	var next_sample""").replace("var visuals_ok", """for n in 3:
			jump=maxf(jump,before[n].distance_to(vis[n]))
		before=vis
		var visuals_ok""").replace('"seconds":','"jump":jump,"seconds":')
(p/"speed.gd").write_text(s,encoding="utf8")
(p/"hot.gd").write_text((p/"hot.gd").read_text(encoding="utf8").replace("tests/probe.gd","tests/speed.gd"),encoding="utf8")
