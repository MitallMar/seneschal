extends SceneTree
## Terrain-only connectivity. Tests the actual grid used by the game and a copy
## with the bridge disabled. A beacon is activated on approach, not at its centre.
const Map=preload("res://trails.gd")

func _initialize() -> void:
	var plan:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://art/plan.json"))
	var expected:=true
	var args:=OS.get_cmdline_user_args()
	if not args.is_empty() and args[0].ends_with(".json"):
		plan=JSON.parse_string(FileAccess.get_file_as_string(args[0]))
		expected=false
	var with_bridge:=analyze(plan)
	plan.width=0.0
	var without:=analyze(plan)
	with_bridge.added=with_bridge.free-without.free
	print("CONNECTIVITY ",JSON.stringify({"on":with_bridge,"off":without}))
	var ok:=true
	for item in [with_bridge,without]:
		for row in item.reach:
			if false in row:ok=false
	quit(0 if ok or not expected else 1)

func analyze(data:Dictionary) -> Dictionary:
	var nav:=Map.new()
	nav.build(data)
	var grid:=nav.grid
	var cells:Dictionary={}
	var sizes:Array=[]
	var can_reach:Array=[]
	var gate:=nav.nearest(nav.point(data.goal))
	var lamps:=[nav.point(data.beacons[0]),nav.point(data.beacons[1])]
	for x in range(nav.AREA.position.x,nav.AREA.end.x):
		for y in range(nav.AREA.position.y,nav.AREA.end.y):
			var start:=Vector2i(x,y)
			if start in cells or grid.is_point_solid(start):continue
			var id:=sizes.size()
			var count:=0
			var stack: Array[Vector2i]=[start]
			cells[start]=id
			var found:=[false,false,false]
			while not stack.is_empty():
				var p:Vector2i=stack.pop_back()
				count+=1
				if p==gate:found[2]=true
				for i in 2:
					if nav.world(p).distance_to(lamps[i])<2.2:found[i]=true
				# A legal diagonal always has a path around its corner, so the
				# cardinal graph has exactly the same connected components.
				for delta in [Vector2i.UP,Vector2i.RIGHT,Vector2i.DOWN,Vector2i.LEFT]:
					var q:Vector2i=p+delta
					if q in cells or not grid.is_in_boundsv(q) or grid.is_point_solid(q):continue
					cells[q]=id
					stack.append(q)
			sizes.append(count)
			can_reach.append(found)
	var reach: Array=[]
	for origin in data.spawn:
		var s:=nav.nearest(nav.point(origin))
		reach.append(can_reach[cells[s]])
	sizes.sort()
	sizes.reverse()
	return {"free":cells.size(),"sizes":sizes,"reach":reach,"added":0}

