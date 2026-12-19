extends RefCounted

# Heights and material are a sketch. Only the directed masks certify a step.
var info: Dictionary
var w: int
var h: int
var zones: ImageTexture
var tiles := []
var relief := []
var masks := []
var index := 0
var goal := 0
var back := false
var option := 0
var trip: Dictionary
var path: Dictionary
var old: Dictionary
var line: PackedVector2Array
var trace: PackedVector2Array
var breaks := PackedInt32Array()

func image(data: PackedByteArray) -> ImageTexture:
	return ImageTexture.create_from_image(Image.create_from_data(w,h,false,Image.FORMAT_R8,data))

func read_file(file: String,seed: int,depth: int) -> bool:
	var f := FileAccess.open(file,FileAccess.READ)
	if not f or f.get_buffer(4).get_string_from_ascii() != "LYR1":
		return false
	var length := f.get_32()
	if length < 1 or length > mini(f.get_length()-8,32000000):
		return false
	var parsed = JSON.parse_string(f.get_buffer(length).get_string_from_utf8())
	if not parsed is Dictionary or parsed.get("schema","") != "dolya.layers/1":
		return false
	info = parsed
	if info.seed != seed or info.depth != depth or info.frames.is_empty():
		return false
	w = int(info.w)
	h = int(info.h)
	var n := w*h
	if w < 2 or h < 2 or n > 4000000 or f.get_length()-f.get_position() != n*(1+3*info.frames.size()):
		return false
	zones = image(f.get_buffer(n))
	for snap in info.frames:
		if snap.trips.size() != 10 or snap.marks.size() < 6:
			return false
		for t in snap.trips:
			if t.paths.is_empty() or not t.has("band"):
				return false
		tiles.append(image(f.get_buffer(n)))
		relief.append(image(f.get_buffer(n)))
		masks.append(f.get_buffer(n))
	return true

func frame() -> Dictionary:
	return info.frames[index]

func pos(i: int) -> Vector2:
	return Vector2(i%w+.5,i/w+.5)

func points(cells: Array) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in cells:
		pts.append(pos(int(i)))
	return pts

func select(at: int,target: int,returning: bool,rank: int) -> void:
	index = at
	goal = target
	back = returning
	var j := target+(5 if back else 0)
	trip = frame().trips[j]
	option = clampi(rank,0,trip.paths.size()-1)
	path = trip.paths[option]
	old = info.frames[0].trips[j].paths[0]
	line = points(path.cells)
	trace = points(old.cells)
	breaks.clear()
	if index == 0:
		return
	var steps := [1,w,-1,-w]
	var flags: PackedByteArray = masks[index]
	for k in range(1,old.cells.size()):
		var u := int(old.cells[k-1])
		var d := steps.find(int(old.cells[k])-u)
		if d >= 0 and not (flags[u] & (1 << (d+(4 if back else 0)))):
			breaks.append(k-1)

func shift(mark: int) -> float:
	return info.step*pos(frame().marks[mark].cell).distance_to(pos(info.frames[0].marks[mark].cell))

func round_trip(at: int) -> float:
	var legs: Array = info.frames[at].trips
	return legs[goal].paths[0].seconds+legs[goal+5].paths[0].seconds
