extends RefCounted
## Known part of the upper floor. Vector2 = metres east, south.
const BOUNDS = Rect2(2,2,476,276)
const HOME = Vector2(26,140)
const SITES = [Vector2(88,140),Vector2(222,140),Vector2(384,140)]
const NAMES = ["Сухая ниша","Развилка","Водопой"]
const WATER = [Vector2(116,48),Vector2(249,231),Vector2(392,42)]
const FEED = [Vector2(52,226),Vector2(212,39),Vector2(412,243)]
const ROCKS = [
	Rect2(12,82,60,21),Rect2(105,78,94,23),Rect2(243,81,116,22),Rect2(409,79,56,22),
	Rect2(14,183,57,20),Rect2(105,178,94,25),Rect2(247,181,111,21),Rect2(408,180,60,24),
	Rect2(144,120,31,40),Rect2(286,122,40,37),
	Rect2(48,28,30,22),Rect2(162,24,17,28),Rect2(307,29,25,26),
	Rect2(137,231,31,23),Rect2(304,226,32,28),Rect2(429,121,15,37)
]
const BODY = .55
var nodes = []
var dist = []
var via = []

func open(p:Vector2):
	if not BOUNDS.has_point(p):
		return false
	for r in ROCKS:
		if r.grow(BODY).has_point(p):
			return false
	return true

func clear(a:Vector2,b:Vector2,pad=0.0):
	var left = minf(a.x,b.x)-pad
	var right = maxf(a.x,b.x)+pad
	var top = minf(a.y,b.y)-pad
	var bottom = maxf(a.y,b.y)+pad
	var dx = b.x-a.x
	var dy = b.y-a.y
	for r in ROCKS:
		if right<r.position.x or left>r.end.x or bottom<r.position.y or top>r.end.y:
			continue
		if dx==0 or dy==0:
			return false
		var x1 = (r.position.x-pad-a.x)/dx
		var x2 = (r.end.x+pad-a.x)/dx
		var y1 = (r.position.y-pad-a.y)/dy
		var y2 = (r.end.y+pad-a.y)/dy
		if maxf(minf(x1,x2),minf(y1,y2))<=minf(maxf(x1,x2),maxf(y1,y2)):
			return false
	return true

func _init():
	for box in ROCKS:
		var r = box.grow(BODY+.2)
		nodes.append_array([r.position,r.end,Vector2(r.position.x,r.end.y),Vector2(r.end.x,r.position.y)])
	var size = nodes.size()
	for i in size:
		var d = PackedFloat64Array()
		var v = PackedInt32Array()
		for j in size:
			d.append(nodes[i].distance_to(nodes[j]) if clear(nodes[i],nodes[j],BODY) else INF)
			v.append(j)
		dist.append(d)
		via.append(v)
	for k in size:
		for i in size:
			if is_inf(dist[i][k]):continue
			for j in size:
				var through = dist[i][k]+dist[k][j]
				if through<dist[i][j]:
					dist[i][j]=through
					via[i][j]=via[i][k]

func route(a:Vector2,b:Vector2):
	if not open(a) or not open(b):
		return []
	if clear(a,b,BODY):
		return [b]
	var starts=[]
	var ends=[]
	for i in nodes.size():
		if clear(a,nodes[i],BODY):starts.append(i)
		if clear(nodes[i],b,BODY):ends.append(i)
	var best=INF
	var first=-1
	var last=-1
	for i in starts:
		var approach=a.distance_to(nodes[i])
		for j in ends:
			var length=approach+dist[i][j]+nodes[j].distance_to(b)
			if length<best:
				best=length
				first=i
				last=j
	if first<0:return []
	var path=[nodes[first]]
	while first!=last:
		first=via[first][last]
		path.append(nodes[first])
	path.append(b)
	return path

static func travel(u,metres):
	while metres>0 and not u.path.is_empty():
		var p = u.path[0]
		var d = u.p.distance_to(p)
		if d>metres:
			u.p=u.p.move_toward(p,metres)
			return
		u.p=p
		metres-=d
		u.path.pop_front()
