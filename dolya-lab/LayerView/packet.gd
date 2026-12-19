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
var local := false
var comparable := true
var line: PackedVector2Array
var trace: PackedVector2Array
var breaks := PackedInt32Array()

func image(data: PackedByteArray) -> ImageTexture:
	return ImageTexture.create_from_image(Image.create_from_data(w,h,false,Image.FORMAT_R8,data))

func read_file(file: String,seed: int,depth: int) -> bool:
	var f := FileAccess.open(file,FileAccess.READ)
	if not f or f.get_buffer(4).get_string_from_ascii() != "LYR2":
		return false
	var length := f.get_32()
	if length < 1 or length > mini(f.get_length()-8,32000000):
		return false
	var parsed = JSON.parse_string(f.get_buffer(length).get_string_from_utf8())
	if not parsed is Dictionary or parsed.get("schema","") != "dolya.layers/2":
		return false
	info = parsed
	if info.seed != seed or info.depth != depth or info.frames.is_empty() or info.get("history",[]).size()!=info.frames.size():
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

# Keep the time for a selected constrained walk separate from the
# unconstrained best round trip. The latter is always used in the comparison.
func select(at: int,target: int,returning: bool,rank: int,near:=false) -> void:
	index = at
	goal = target
	back = returning
	var j := target+(5 if back else 0)
	trip = frame().trips[j]
	option = clampi(rank,0,trip.paths.size()-1)
	comparable = not (info.byTrip and goal>=3)
	local = near and index>0 and comparable and trip.band>0
	path = info.history[index].local[j] if local else trip.paths[option]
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

func pair_band(i: int) -> int:
	var legs: Array = frame().trips
	var a := int(legs[i].band)
	var b := int(legs[i+5].band)
	return 0 if a==0 or b==0 else maxi(a,b)

func retained() -> int:
	var count := 0
	for i in (3 if info.byTrip else 5):
		count += int(pair_band(i)==20)
	return count

func steps_pct() -> float:
	var first: Array = info.frames[0].trips
	var total: int = first[goal].paths[0].cells.size()+first[goal+5].paths[0].cells.size()-2
	var closed: int = int(frame().trips[goal].blocked+frame().trips[goal+5].blocked)
	return 100.0*(total-closed)/total
