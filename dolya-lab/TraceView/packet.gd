extends RefCounted

# D3V1. Coordinates throughout the viewer are horizontal metres (X,Z).
const MARKS := {"mouth":"Вход", "first":"Спуск I", "second":"Спуск II",
	"third":"Спуск III", "camp":"Лагерь", "cache":"Тайник"}
const TYPES := {"Stream":"Поток", "Chasm":"Разлом", "Bluff":"Обрыв", "Ledge":"Уступ",
	"Roof":"Низкий свод", "Narrows":"Щель", "Steps":"Перепад"}
const FIX := {"Ford":"брод","Deck":"настил","Anchor":"верёвка","Clear":"поднят свод",
	"Widen":"расширена","Stairway":"ступени","Omit":"убрана"}
const PREP := {"Stream":"брод","Chasm":"настил","Bluff":"верёвка","Ledge":"верёвка",
	"Roof":"высокий свод","Narrows":"1,15 м","Steps":"ступени"}
const RAW := {"Stream":"глубокая вода","Chasm":"без настила","Bluff":"без опоры",
	"Ledge":"зацепы","Roof":"просвет до 1,4 м","Narrows":"1,0 м","Steps":"без ступеней"}

var info: Dictionary
var w: int
var h: int
var pitch: float
var relief: ImageTexture
var terrain: ImageTexture
var knots: PackedFloat32Array
var tiles: PackedByteArray
var states: Array
var legs: Array
var phase: Dictionary
var changed := {}
var beds := {}
var trip: Dictionary
var cuts: Array
var lines: Array
var sections: Array
var heights: Array
var after := true
var standard := true

func read_file(path: String) -> bool:
	var f := FileAccess.open(path,FileAccess.READ)
	if not f or f.get_buffer(4).get_string_from_ascii() != "D3V1":
		return false
	var n := f.get_32()
	if n < 1 or n > 32000000 or n > f.get_length()-8:
		return false
	var data = JSON.parse_string(f.get_buffer(n).get_string_from_utf8())
	if not data is Dictionary or data.get("summary",{}).get("schema") != "dolya.trace/1":
		return false
	info = data.summary
	if not info.accepted:
		return false
	w = int(info.w)
	h = int(info.h)
	pitch = info.step
	var count := (w+1)*(h+1)
	if w < 2 or h < 2 or w*h > 4000000 or f.get_length()-f.get_position() != count*12+2*w*h:
		return false
	var raw := f.get_buffer(count*12)
	knots = raw.to_float32_array()
	tiles = f.get_buffer(w*h)
	terrain = ImageTexture.create_from_image(Image.create_from_data(w,h,false,Image.FORMAT_R8,tiles))
	relief = ImageTexture.create_from_image(Image.create_from_data(w+1,h+1,false,Image.FORMAT_RGBF,raw))
	states = [data.original,data.final]
	legs = info.after.trips.slice(0,info.after.trips.size()/2)
	return not legs.is_empty()

func name_for(key: String) -> String:
	return MARKS.get(key,key)

func label(site: Dictionary) -> String:
	var remedy: String = PREP[site.type] if site.prepared else RAW[site.type]
	if after and site.edit != "Original":
		remedy = FIX[site.edit]
	return TYPES[site.type]+"  ·  "+remedy

func vertex(k: int) -> Vector3:
	if changed.has(k):
		return changed[k]
	return Vector3(knots[k*3],knots[k*3+1],knots[k*3+2])

func center(i: int) -> Vector3:
	var k := i+i/w
	var p := (vertex(k)+vertex(k+w+2))*0.5
	if beds.has(i):
		p.y += beds[i][2]
	return p

func pos(i: int) -> Vector2:
	var p := center(i)
	return Vector2(p.x,p.z)

func boundary(i: int) -> PackedVector2Array:
	var k := i+i/w
	var out := PackedVector2Array()
	for d in [0,1,w+2,w+1]:
		var v := vertex(k+d)
		out.append(Vector2(v.x,v.z))
	return out

func strip(first: int,axis: int,n: int) -> PackedVector2Array:
	var last := first+(n-1)*(w if axis == 0 else 1)
	var a := boundary(first)
	var b := boundary(last)
	if axis == 0:
		return PackedVector2Array([(a[0]+a[1])/2,(b[2]+b[3])/2])
	return PackedVector2Array([(a[0]+a[3])/2,(b[1]+b[2])/2])

func select(final: bool,leg: int,reverse: bool,heavy: bool) -> void:
	after = final
	phase = states[int(after)]
	standard = reverse == heavy
	var report: Dictionary = (info.after if after else info.before) if standard else phase.extra
	var index := leg + (legs.size() if heavy else 0)
	trip = report.trips[index]
	var list: Array = phase.cuts if standard else phase.extraCuts
	cuts = [] if list.is_empty() else list[index]
	changed.clear()
	beds.clear()
	for k in phase.knots:
		changed[int(k[0])] = Vector3(k[1],k[2],k[3])
	for b in phase.beds:
		beds[int(b[0])] = b
	sections.clear()
	for cut in cuts:
		sections.append(strip(int(cut[0]),int(cut[1]),int(cut[2])))
	lines.clear()
	heights.clear()
	for path in trip.paths:
		route(path.cells)

# Include both lips of each step. Horizontal axis of profile is 3D distance.
func route(cells: Array) -> void:
	var line := PackedVector2Array()
	var graph := PackedVector2Array()
	var distance := 0.0
	var last := center(int(cells[0]))
	var previous := -1
	for id in cells:
		var i := int(id)
		if previous != -1:
			var u := mini(previous,i)
			var k := u+u/w
			var east := absi(i-previous) == 1
			var mid := (vertex(k+(1 if east else w+1))+vertex(k+w+2))*0.5
			line.append(Vector2(mid.x,mid.z))
			for j in [previous,i]:
				var lip := mid
				if beds.has(j):
					lip.y += beds[j][2]
				distance += last.distance_to(lip)
				graph.append(Vector2(distance,lip.y))
				last = lip
		var p := center(i)
		distance += last.distance_to(p)
		line.append(Vector2(p.x,p.z))
		graph.append(Vector2(distance,p.y))
		last = p
		previous = i
	lines.append(line)
	heights.append(graph)
