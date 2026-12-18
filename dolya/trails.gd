extends RefCounted
## A small, deterministic walkability map shared by route previews and movement.
const STEP := .24
const MARGIN := .34
const AREA := Rect2i(-74,-55,149,111)
var grid:=AStarGrid2D.new()
var shore:=PackedVector2Array()
var pool:=PackedVector2Array()
var blocks:=PackedVector3Array()
var start: Vector2
var end: Vector2
var axis: Vector2
var length: float
var width: float

static func point(p: Array) -> Vector2:
	return Vector2(p[0],p[1])

func build(data: Dictionary) -> void:
	for p in data.outer: shore.append(point(p))
	for p in data.pool: pool.append(point(p))
	for b in data.obstacles: blocks.append(Vector3(b[0],b[1],b[2]))
	start=point(data.bridge[0])
	end=point(data.bridge[1])
	axis=start.direction_to(end)
	length=start.distance_to(end)
	width=data.width*.5
	grid.region=AREA
	grid.cell_size=Vector2.ONE*STEP
	grid.default_compute_heuristic=AStarGrid2D.HEURISTIC_OCTILE
	grid.default_estimate_heuristic=AStarGrid2D.HEURISTIC_OCTILE
	grid.diagonal_mode=AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.update()
	for y in range(AREA.position.y,AREA.end.y):
		for x in range(AREA.position.x,AREA.end.x):
			var id:=Vector2i(x,y)
			if not clear(world(id),MARGIN+.062):
				grid.set_point_solid(id)

func bridge(p: Vector2, edge:=.0) -> bool:
	var d:=p-start
	var u:=d.dot(axis)
	return u>=-.13 and u<=length+.13 and absf(d.cross(axis))<=width-edge

func height(p: Vector2) -> float:
	if bridge(p):
		var u:=clampf((p-start).dot(axis)/length,.0,1.0)
		return .083+.16*sin(PI*u)
	if p.distance_to(Vector2(1.34,-8.44))<1.53: return .074
	if absf(p.x-1.34)<2.5 and p.y< -8.67:
		return clampf((-.5*p.y-4.32),.0,.243)
	return .028

func near_edge(p: Vector2, poly: PackedVector2Array, r: float) -> bool:
	for i in poly.size():
		if p.distance_squared_to(Geometry2D.get_closest_point_to_segment(p,poly[i-1],poly[i]))<r*r:
			return true
	return false

# Half-open scanline avoids counting a vertex twice on horizontal edges.
func inside(p: Vector2, poly: PackedVector2Array) -> bool:
	var contained:=false
	for i in poly.size():
		var a:=poly[i-1]
		var b:=poly[i]
		if (a.y>p.y)!=(b.y>p.y) and p.x<a.x+(b.x-a.x)*(p.y-a.y)/(b.y-a.y):
			contained=not contained
	return contained

func clear(p: Vector2,r:=MARGIN) -> bool:
	if bridge(p,r):return true
	if not inside(p,shore):return false
	if inside(p,pool):return false
	for b in blocks:
		if p.distance_squared_to(Vector2(b.x,b.y))<(b.z+r)*(b.z+r):
			return false
	if p.y< -9.14 and absf(p.x-1.34)<2.5:return false
	return not (near_edge(p,shore,r) or near_edge(p,pool,r+.095))

func world(id: Vector2i) -> Vector2:
	return Vector2(id)*STEP

func nearest(p: Vector2, reserved: Array=[], separation:=1.29) -> Vector2i:
	var cell:=Vector2i((p/STEP).round())
	cell=cell.clamp(AREA.position,AREA.end-Vector2i.ONE)
	var best:=INF
	var found:=cell
	for rad in 36:
		if (rad-1)*STEP>best:break
		for i in range(-rad,rad+1):
			for j in range(-rad,rad+1):
				if maxi(absi(i),absi(j))!=rad:continue
				var k:=cell+Vector2i(i,j)
				if not AREA.has_point(k) or grid.is_point_solid(k):continue
				var q:=world(k)
				var d:=q.distance_to(p)
				if d>=best:continue
				var taken:=false
				for v in reserved:
					if q.distance_to(v)<separation:
						taken=true
						break
				if not taken:
					best=d
					found=k
	return found

func straight(a: Vector2,b: Vector2) -> bool:
	var n:=ceili(a.distance_to(b)/.121)
	for i in range(1,n):
		var p:=a.lerp(b,float(i)/n)
		var k:=Vector2i((p/STEP).round())
		if not AREA.has_point(k) or grid.is_point_solid(k):
			return false
	return true

func path(a: Vector2,b: Vector2) -> PackedVector2Array:
	var pts:=grid.get_point_path(nearest(a),nearest(b))
	var result:=PackedVector2Array()
	if pts.is_empty():return result
	var u:=0
	var last:=a
	while u<pts.size()-1:
		var v:=pts.size()-1
		while v>u+1 and not straight(last,pts[v]):v-=1
		last=pts[v]
		result.append(last)
		u=v
	if result.is_empty():result.append(pts[-1])
	return result

# Reserve companions' stopping places while planning the final approach.
# Restore the terrain before returning, including in the narrow bridge fallback.
func approach(a: Vector2,b: Vector2,occupied:Array) -> PackedVector2Array:
	var temporary:Array[Vector2i]=[]
	for p in occupied:
		if a.distance_to(p)<1.02 or b.distance_to(p)<1.02:continue
		if Geometry2D.get_closest_point_to_segment(p,start,end).distance_to(p)<1.42:continue
		var cell:=Vector2i((p/STEP).round())
		for j in range(-4,5):
			for i in range(-4,5):
				var u:=cell+Vector2i(i,j)
				if not AREA.has_point(u) or grid.is_point_solid(u):continue
				if world(u).distance_to(p)<.98:
					temporary.append(u)
					grid.set_point_solid(u)
	var result:=path(a,b)
	for k in temporary:grid.set_point_solid(k,false)
	if result.is_empty():return path(a,b)
	# If someone is stopping on the bridge, file behind them, not around the lake.
	if not temporary.is_empty() and not bridge(b) and result.size()>2:
		var direct:=path(a,b)
		if path_length(a,result)>path_length(a,direct)*1.15+1.6:
			return direct
	return result

func path_length(a:Vector2,points:PackedVector2Array) -> float:
	var dist:=0.0
	for p in points:
		dist+=p.distance_to(a)
		a=p
	return dist

func formation(center: Vector2,starts: Array,reserved: Array) -> Array:
	var targets: Array=[]
	var occupied:=reserved.duplicate()
	var goal:=world(nearest(center,occupied,1.09))
	targets.append(goal)
	occupied.append(goal)
	if starts.size()==1:return targets
	var direction: Vector2=(goal-starts[0]).normalized()
	if direction.is_zero_approx():direction=Vector2.UP
	var cross:=direction.orthogonal()
	if bridge(goal,-.34):
		direction=axis*signf(direction.dot(axis)+.001)
		cross=Vector2.ZERO
	for i in range(1,starts.size()):
		var side := 1.0 if i%2==1 else -1.0
		var candidate:=goal+cross*side*1.04-direction*(i*1.4 if cross==Vector2.ZERO else 1.12)
		var q:=world(nearest(candidate,occupied))
		targets.append(q)
		occupied.append(q)
	# Keep the rear guard on the closer side of the captain.
	if targets.size()==3:
		if starts[1].distance_to(targets[2])+starts[2].distance_to(targets[1]) < starts[1].distance_to(targets[1])+starts[2].distance_to(targets[2]):
			var swap: Vector2=targets[1]
			targets[1]=targets[2]
			targets[2]=swap
	return targets

