extends RefCounted

const N := 200
const STEP := 2.5
var tunnels:=false
var chambers:=false
# All passage maps carry the same encounter and rim data.
var passages:=false
var meanders:=false
var confluence:=false
var plan:Dictionary={}
var offsets:Dictionary={}

func network_id()->int:
	if confluence: return 5
	if meanders: return 4
	if passages: return 3
	if chambers: return 2
	return int(tunnels)

var tiles := PackedByteArray()
var origin: Vector2i
var seed_value: int
var tracks: Array[PackedVector3Array] = []
var counts := [0,0,0,0,0]

func read(path: String) -> bool:
	var file := FileAccess.open(path,FileAccess.READ)
	if file == null or file.get_length() > 32000000:
		return false
	var parser:=JSON.new()
	if parser.parse(file.get_as_text())!=OK: return false
	var d=parser.data
	if not d is Dictionary or d.get("schema") != "dolya.layer/1" or d.get("step_m") != STEP:
		return false
	if d.get("order")!="east,south" or d.get("materials")!=["Rock","Floor","Water","Drop","Rift"]:
		return false
	for key in ["width","height"]:
		if typeof(d.get(key)) not in [TYPE_FLOAT,TYPE_INT] or d[key] < N or d[key] > 5000 or d[key] != floor(d[key]):
			return false
	var w := int(d.width)
	var h := int(d.height)
	var base = d.get("origin_cell")
	if not base is Array or base.size()!=2 or not d.get("tiles") is Array or d.tiles.size()%2:
		return false
	if not d.get("config") is Dictionary or typeof(d.config.get("Seed"))!=TYPE_FLOAT:
		return false
	for v in base:
		if typeof(v) not in [TYPE_INT,TYPE_FLOAT] or v<0 or v>5000:
			return false
	seed_value = int(d.config.Seed)
	var start := Vector2i(int(base[0]),int(base[1]))
	var offset := Vector2i((w-N)/2,(h-N)/2)
	if d.get("map_id") == "4dbb4b8c95a71d69" and w==1440 and h==960:
		offset = Vector2i(808,224)
	origin = start + offset
	var all := PackedByteArray()
	all.resize(w*h)
	var cursor := 0
	for j in range(0,d.tiles.size(),2):
		var num = d.tiles[j]
		var mat = d.tiles[j+1]
		if typeof(num)!=TYPE_FLOAT or typeof(mat)!=TYPE_FLOAT or num<1 or num>all.size()-cursor or mat<0 or mat>4 or mat!=floor(mat) or num!=floor(num):
			return false
		for i in range(cursor,cursor+int(num)):
			all[i]=int(mat)
		cursor+=int(num)
	if cursor!=w*h:
		return false
	for y in N:
		var k := (offset.y+y)*w+offset.x
		tiles.append_array(all.slice(k,k+N))
	for t in tiles:
		counts[t]+=1
	chambers=path=="res://chambers.json" and d.get("map_id")=="chambers11" and w==N and h==N
	confluence=path=="res://confluence.json" and d.get("map_id")=="confluence14" and w==N and h==N
	meanders=confluence or (path=="res://meanders.json" and d.get("map_id")=="meanders13" and w==N and h==N)
	passages=meanders or (path=="res://passages.json" and d.get("map_id")=="passages12" and w==N and h==N)
	if passages:
		plan=d.plan
		for point in plan.offsets:
			offsets[int(point[0])]=Vector2(point[1],point[2])
	tunnels=passages or chambers or (path=="res://tunnels.json" and d.get("map_id")=="tunnels10" and w==N and h==N)
	if (tunnels or (d.get("map_id")=="4dbb4b8c95a71d69" and w==1440 and h==960)) and d.get("routes") is Array:
		for r in d.routes:
			if not r is Dictionary or r.get("target")!="third":
				continue
			for key in ["a","b"]:
				var line := PackedVector3Array()
				if not r.get(key) is Dictionary or not r[key].get("cells") is Array:
					return false
				if r[key].cells.size()>w*h: return false
				for value in r[key].cells:
					if typeof(value)!=TYPE_FLOAT or value<0 or value>=w*h:
						return false
					var k:=int(value)
					var cell:=Vector2i(k%w,k/w)-offset
					if Rect2i(0,0,N,N).has_point(cell):
						if all[k]!=1:
							return false
						line.append(Vector3(cell.x+0.5,0,cell.y+0.5)*STEP)
				tracks.append(line)
			break
	return true

func tile(x:int,z:int) -> int:
	return tiles[clampi(z,0,N-1)*N+clampi(x,0,N-1)]
