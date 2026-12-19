extends RefCounted
## One known hall. Same solid shapes for rays and visibility graph.
const ROCKS = [
	Rect2(11.9,10.55,8.5,3.55),
	Rect2(7.8,3.2,2.8,2.9),
	Rect2(22,3.1,2.8,2.9),
	Rect2(15.1,1.65,3.7,2.55),
	Rect2(24.4,11.4,1.65,1.75)
]
const BOUNDS = Rect2(.6,.65,30.8,16.7)
const PAD = .41
var corners = []
var links = []

func _init():
	for rock in ROCKS:
		var r = rock.grow(PAD+.04)
		corners.append_array([r.position,r.end,Vector2(r.position.x,r.end.y),Vector2(r.end.x,r.position.y)])
	for i in corners.size():
		var edges = {}
		for j in corners.size():
			if i != j and ray(corners[i],corners[j],PAD):
				edges[j] = corners[i].distance_to(corners[j])
		links.append(edges)

func walkable(p:Vector2):
	if not BOUNDS.has_point(p):
		return false
	for r in ROCKS:
		if r.grow(PAD).has_point(p):
			return false
	return true

func ray(a:Vector2,b:Vector2,pad=0.0):
	for r in ROCKS:
		var box:Rect2 = r.grow(pad)
		if (maxf(a.x,b.x)<box.position.x or minf(a.x,b.x)>box.end.x
			or maxf(a.y,b.y)<box.position.y or minf(a.y,b.y)>box.end.y):
			continue
		if box.has_point(a) or box.has_point(b):
			return false
		for i in 4:
			var c = [box.position,Vector2(box.end.x,box.position.y),box.end,Vector2(box.position.x,box.end.y)]
			if Geometry2D.segment_intersects_segment(a,b,c[i],c[(i+1)%4]) != null:
				return false
	return true

func path(a:Vector2,b:Vector2):
	if not walkable(b):
		return []
	if ray(a,b,PAD):
		return [b]
	var dist = []
	var prev = []
	var queue = {}
	var finish = -1
	var best = INF
	for i in corners.size():
		dist.append(a.distance_to(corners[i]) if ray(a,corners[i],PAD) else INF)
		prev.append(-1)
		queue[i] = true
	while not queue.is_empty():
		var n = -1
		var length = best
		for i in queue:
			if dist[i] < length:
				n = i
				length = dist[i]
		if n < 0:
			break
		queue.erase(n)
		var total = length + b.distance_to(corners[n])
		if total < best and ray(corners[n],b,PAD):
			best = total
			finish = n
		for j in links[n]:
			if dist[j] > length + links[n][j]:
				dist[j] = length + links[n][j]
				prev[j] = n
	if finish == -1:
		return []
	var route = [b]
	while finish >= 0:
		route.push_front(corners[finish])
		finish = prev[finish]
	return route
