from pathlib import Path
p=Path("dolya-3d/tests")
q=(p/"probe.gd").read_text(encoding="utf8").replace("ticks < 20000","ticks < 120000").replace("var vis: Array = _visuals(squad)", """var vis: Array = _visuals(squad)
		for index in 3:
			var world: Vector3 = squad[index].model.position
			assert(Vector2(world.x,world.z).distance_to(vis[index]) < .001)
		""".rstrip())
(p/"extended.gd").write_text(q,encoding="utf8")
s=(p/"stress.gd").read_text(encoding="utf8").replace("tests/probe.gd","tests/extended.gd")
s=s.replace("            var targets=[]","""            if args.size()>3 and args[3]=="fog":
                tr.map.fill_solid_region(tr.map.region,true)
                tr.seen.fill(0)
                tr.explored=0
                for pos in starts: tr.remember(scan(pos))
                if not tr.free_at(a): continue
            var targets=[]""").replace("            cache.clear()","""            if args.size()>3 and args[3]=="fog":
                tr.map.fill_solid_region(tr.map.region,true)
                tr.seen.fill(0)
                tr.remember(ids)
            cache.clear()""")
(p/"extra.gd").write_text(s,encoding="utf8")
