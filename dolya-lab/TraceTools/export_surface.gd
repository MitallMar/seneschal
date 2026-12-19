extends SceneTree
# Run with --path pointing at dolya-3d. Reuse exactly the knots and triangle
# diagonal used to build the terrain. Do not export the route or portal hints.
const Field = preload("res://field.gd")
const Terrain = preload("res://terrain.gd")

func _init():
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		quit(2)
		return
	var f := Field.new()
	if not f.read("res://confluence.json") or not f.confluence:
		quit(3)
		return
	var terrain := Terrain.new()
	terrain.field = f
	terrain.noise.seed = f.seed_value
	terrain.noise.frequency = 0.037
	terrain.noise.fractal_octaves = 3
	terrain._prepare()
	var file := FileAccess.open(args[0], FileAccess.WRITE)
	if not file:
		terrain.free()
		quit(4)
		return
	file.store_buffer("D3S1".to_ascii_buffer())
	file.store_32(Field.N)
	file.store_32(Field.N)
	file.store_float(Field.STEP)
	file.store_buffer(f.tiles)
	for k in terrain.knots.size():
		var p := terrain._point(k, 1)
		file.store_float(p.x)
		file.store_float(p.y)
		file.store_float(p.z)
	print("D3S1 ", f.tiles.size(), " cells, ", terrain.knots.size(), " knots, ", file.get_position(), " bytes")
	file.close()
	terrain.free()
	quit()
