extends SceneTree
## Independent import probe. One engine cell = one value in the decoded row-major field.
## Run with --script res://check.gd -- <layer.json> [patch.json] [drift.json].

var failed := false

func expect(ok: bool, label: String) -> void:
	if not ok:
		failed = true
		push_error(label)

func decode(runs: Array, count: int) -> PackedByteArray:
	var content := PackedByteArray()
	content.resize(count)
	var cursor := 0
	for k in range(0, runs.size(), 2):
		var length := int(runs[k])
		var kind := int(runs[k + 1])
		if length <= 0 or cursor + length > count:
			expect(false, "Invalid run")
			return content
		for i in range(cursor, cursor + length):
			content[i] = kind
		cursor += length
	expect(cursor == count, "RLE length")
	return content

func read_layer(path: String) -> Dictionary:
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	expect(doc.schema == "dolya.layer/1" and doc.step_m == 2.5, "Schema or units")
	expect(doc.materials == ["Rock", "Floor", "Water", "Drop", "Rift"], "Materials")
	var size := int(doc.width) * int(doc.height)
	doc.tiles = decode(doc.tiles, size)
	doc.fixed_zones = decode(doc.fixed_zones, size)
	return doc

func routes(doc: Dictionary) -> void:
	var w := int(doc.width)
	var h := int(doc.height)
	var grid := AStarGrid2D.new()
	grid.region = Rect2i(0, 0, w, h)
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	grid.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	grid.update()
	var cells: PackedByteArray = doc.tiles
	var dry := 0
	for y in h:
		var x := 0
		while x < w:
			var start := x
			while x < w and cells[y*w+x] != 1:
				x += 1
			if x != start:
				grid.fill_solid_region(Rect2i(start, y, x-start, 1), true)
			while x < w and cells[y*w+x] == 1:
				x += 1
				dry += 1
	var mouth := Vector2i(int(doc.landmarks[0].x), int(doc.landmarks[0].y))
	for j in 3:
		var to := Vector2i(int(doc.landmarks[j+1].x), int(doc.landmarks[j+1].y))
		var path := grid.get_id_path(mouth, to)
		expect(not path.is_empty(), "Missing route")
		var metres := 0.0
		for k in range(1, path.size()):
			metres += Vector2(path[k]).distance_to(Vector2(path[k-1])) * doc.step_m
		var pair: Dictionary = doc.routes[j]
		expect(absf(metres - float(pair.shortest.metres)) < 0.05, "Independent distance")
		for name in ["a", "b"]:
			var prev := mouth
			var distance := 0.0
			for i in pair[name].cells:
				@warning_ignore("integer_division")
				var p := Vector2i(int(i)%w, int(i)/w)
				var d := p - prev
				if d.length_squared() > 2 or grid.is_point_solid(p) or grid.is_point_solid(Vector2i(prev.x, p.y)) or grid.is_point_solid(Vector2i(p.x, prev.y)):
					expect(false, "Route crosses an obstacle or cuts a corner")
					break
				distance += Vector2(d).length() * doc.step_m
				prev = p
			expect(prev == to and absf(distance-float(pair[name].metres)) < 0.05, "Path endpoint or length")
		print("GODOT ", doc.map_id, " ", pair.target, " ", snappedf(metres,0.01), " m; dry=", dry)
	grid.clear()

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		quit(2)
		return
	var base := read_layer(args[0])
	routes(base)
	if args.size() > 1:
		var patch := read_layer(args[1])
		var w := int(base.width)
		expect(not patch.full and patch.map_id == base.map_id and patch.width == 200 and patch.height == 200, "Patch")
		var x := int(patch.origin_cell[0])
		var y := int(patch.origin_cell[1])
		for j in 200:
			var i := x + w*(y+j)
			for key in ["tiles", "fixed_zones"]:
				expect(base[key].slice(i,i+200) == patch[key].slice(j*200,j*200+200), "Patch seam")
		print("PATCH cells=40000 origin=", patch.origin_cell)
	if args.size() > 2:
		var later := read_layer(args[2])
		expect(later.landmarks == base.landmarks and later.fixed_zones == base.fixed_zones, "Fixed disks")
		var changed := 0
		var fixed := 0
		for i in base.tiles.size():
			if base.tiles[i] != later.tiles[i]:
				changed += 1
				expect(base.fixed_zones[i] == 0, "Change in fixed disk")
			if base.fixed_zones[i] > 0:
				fixed += 1
		expect(changed > 0, "No drift")
		print("DRIFT changed=", changed, " fixed=", fixed)
		routes(later)
	print("RESULT passed=", not failed)
	quit(1 if failed else 0)
