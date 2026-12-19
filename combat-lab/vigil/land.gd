extends RefCounted
## Cavern14, upper floor. The field, the profile of the dry surface and the
## triangulation come from dolya-3d at de498f11. All distances in metres.
const Field=preload("res://field.gd")
const N=Field.N
const S=Field.STEP
const STRIDE=N+1
const BODY=.45
const HOME=Vector2(76.25,428.75)
const SITES=[Vector2(86.25,406.25),Vector2(133.75,341.25),Vector2(178.75,321.25)]
const NAMES=["Сухая ниша","Развилка","У кладки"]
const POSTS=[
	[Vector2(93.75,381.25),Vector2(71.25,436.25),Vector2(93.75,361.25)],
	[Vector2(123.75,328.75),Vector2(153.75,356.25),Vector2(106.25,313.75)],
	[Vector2(178.75,338.75),Vector2(188.75,311.25),Vector2(151.25,313.75)]]
const HEADINGS=[
	[Vector2(.1,-1),Vector2(0,1),Vector2(0,-1)],
	[Vector2(-.76,-.66),Vector2(1,.05),Vector2(-.65,-.78)],
	[Vector2(.08,1.),Vector2(.48,-.89),Vector2(-1.,-.04)]]
const HIDES=[Vector2(78.75,423.75),Vector2(108.75,348.75),Vector2(156.25,306.25)]
const NEAR=[Vector2(91.25,366.25),Vector2(116.25,348.75)]
const LOW=[Vector2(81.25,463.75),Vector2(158.75,451.25),Vector2(168.75,373.75)]
var field:=Field.new()
var noise:=FastNoiseLite.new()
var knots:=PackedVector3Array()
var depths:=PackedInt32Array()
var grid=AStarGrid2D.new()
var walls=[]
var bins={}
var cache={}
var heights={}
var roads={}

func _init():
	if not field.read("res://confluence.json") or not field.confluence:
		push_error("Не удалось открыть слияния Cavern14.")
		return
	noise.seed=field.seed_value
	noise.frequency=.037
	noise.fractal_octaves=3
	_prepare()
	grid.region=Rect2i(0,0,N,N)
	grid.diagonal_mode=AStarGrid2D.DIAGONAL_MODE_NEVER
	grid.update()
	for y in N:
		for x in N:
			var kind=field.tile(x,y)
			if kind!=1:grid.set_point_solid(Vector2i(x,y))
			var k=y*STRIDE+x
			if x==0:boundary(k+STRIDE,k,kind,0)
			if y==0:boundary(k,k+1,kind,0)
			boundary(k+1,k+STRIDE+1,kind,field.tile(x+1,y) if x<N-1 else 0)
			boundary(k+STRIDE+1,k+STRIDE,kind,field.tile(x,y+1) if y<N-1 else 0)

func knot(i):
	var p=knots[i]
	return Vector2(p.x,p.z)

func boundary(i,j,t,u):
	if t==u or (t!=1 and u!=1 and t!=0 and u!=0):return
	var a=knot(i)
	var b=knot(j)
	var item=[a,b,t==0 or u==0,t==1 or u==1,i,j,t,u]
	var lo=((a.min(b)-Vector2.ONE)*.1).floor()
	var hi=((a.max(b)+Vector2.ONE)*.1).floor()
	for y in range(int(lo.y),int(hi.y)+1):
		for x in range(int(lo.x),int(hi.x)+1):
			var k=x+64*y
			if not bins.has(k):bins[k]=[]
			bins[k].append(item)
	walls.append(item)

func ray_2d(a,b,pad):
	var d=b-a
	var n=maxi(1,ceili(d.length()/6.))
	var seen={}
	# Buckets are 10 m wide. Scan every bucket touched by each short
	# segment's AABB, including oblique corners. Edges have a one metre rim.
	for i in n:
		var p=a+d*i/n
		var q=a+d*(i+1)/n
		var lo=(p.min(q)*.1).floor()
		var hi=(p.max(q)*.1).floor()
		for y in range(int(lo.y),int(hi.y)+1):
			for x in range(int(lo.x),int(hi.x)+1):
				var key=x+64*y
				if seen.has(key):continue
				seen[key]=1
				if not bins.has(key):continue
				for e in bins[key]:
					if pad<=0:
						if e[2] and Geometry2D.segment_intersects_segment(a,b,e[0],e[1])!=null:return false
					elif e[3]:
						var nearest=Geometry2D.get_closest_points_between_segments(a,b,e[0],e[1])
						if nearest[0].distance_squared_to(nearest[1])<pad*pad:return false
	return true

func clear(a:Vector2,b:Vector2,pad=0.0):
	if a==b:return true
	var key=[a,b,pad]
	if cache.has(key):return cache[key]
	var ok=ray_2d(a,b,pad)
	if ok and pad<=0 and a.distance_squared_to(b)>16:
		var start=height(a)+1.55
		var target=height(b)+.92
		var n=ceili(a.distance_to(b)/2.)
		for j in range(1,n):
			var f=float(j)/n
			if height(a.lerp(b,f))>lerpf(start,target,f):
				ok=false
				break
	if cache.size()>=4096:cache.clear()
	cache[key]=ok
	return ok

func cell(p:Vector2):
	return Vector2i((p/S).floor())

func mid(c):
	return (Vector2(c)+Vector2(.5,.5))*S

func tile(p:Vector2):
	var c=cell(p)
	for offset in [Vector2i.ZERO,Vector2i.UP,Vector2i.RIGHT,Vector2i.DOWN,Vector2i.LEFT,Vector2i(-1,-1),Vector2i(1,1),Vector2i(1,-1),Vector2i(-1,1)]:
		var q=c+offset
		if not grid.is_in_boundsv(q):continue
		var k=q.y*STRIDE+q.x
		var a=knot(k)
		var b=knot(k+1)
		var e=knot(k+STRIDE+1)
		var f=knot(k+STRIDE)
		if Geometry2D.point_is_inside_triangle(p,a,b,e) or Geometry2D.point_is_inside_triangle(p,a,e,f):return q
	return Vector2i(-1,-1)

func open(p:Vector2,pad=BODY):
	if p.x<1 or p.y<1 or p.x>=499 or p.y>=499:return false
	var c=tile(p)
	if c.x<0 or field.tile(c.x,c.y)!=1:return false
	var edges=bins.get(floori(p.x*.1)+64*floori(p.y*.1),[])
	for e in edges:
		if e[3] and p.distance_squared_to(Geometry2D.get_closest_point_to_segment(p,e[0],e[1]))<pad*pad:return false
	return true

func nearest(p:Vector2,max_radius=12.):
	if open(p):return p
	for r in range(1,ceili(max_radius*2)+1):
		for i in 16:
			var q=p+Vector2.from_angle(i*TAU/16)*(.5*r)
			if open(q):return q
	return Vector2.INF

func height(p:Vector2):
	if heights.has(p):return heights[p]
	var c=tile(p)
	if c.x<0:return -20.
	var k=c.y*STRIDE+c.x
	var kind=field.tile(c.x,c.y)
	# Walls are handled by boundary rays, leaving gaps over the water visible.
	var value=-2.
	if kind==1:
		var a=_point(k,1)
		var d=_point(k+STRIDE+1,1)
		for b in [_point(k+1,1),_point(k+STRIDE,1)]:
			var w=Geometry3D.get_triangle_barycentric_coords(
				Vector3(p.x,0,p.y),Vector3(a.x,0,a.z),Vector3(b.x,0,b.z),Vector3(d.x,0,d.z))
			if w.y>=-.00001:
				value=w.x*a.y+w.y*b.y+w.z*d.y
				break
	if heights.size()>32768:heights.clear()
	heights[p]=value
	return value

func point(p:Vector2,up=0.):
	return Vector3(p.x,height(p)+up,p.y)

func route(a:Vector2,b:Vector2):
	if not open(a) or not open(b):return []
	if clear(a,b,BODY):return [b]
	var key=[a,b]
	if roads.has(key):return roads[key].duplicate()
	var raw=grid.get_id_path(tile(a),tile(b))
	if raw.is_empty():return []
	var route_points=[]
	var last=a
	for i in raw.size():
		var v=mid(raw[i])
		if not clear(last,v,BODY):
			if i==0:return []
			var corner=mid(raw[i-1])
			if corner==last or not clear(last,corner,BODY) or not clear(corner,v,BODY):return []
			route_points.append(corner)
			last=corner
	if not clear(last,b,BODY):
		var via=mid(raw[-1])
		if not clear(last,via,BODY) or not clear(via,b,BODY):return []
		route_points.append(via)
	route_points.append(b)
	if roads.size()>1400:roads.clear()
	roads[key]=route_points.duplicate()
	return route_points

static func travel(u,metres):
	while metres>0 and not u.path.is_empty():
		var p=u.path[0]
		var d=u.p.distance_to(p)
		if d>metres:
			u.p=u.p.move_toward(p,metres)
			return
		u.p=p
		metres-=d
		u.path.pop_front()
func _prepare():
	for z in STRIDE:
		for x in STRIDE:
			var t:=field.tile(x,z)
			var edge:=t!=field.tile(x-1,z) or t!=field.tile(x,z-1) or t!=field.tile(x-1,z-1)
			var p:=Vector2(x,z)
			var q:=p+Vector2(field.origin)
			var j:=Vector2(noise.get_noise_2dv(q*17),noise.get_noise_2dv(-q*13))*0.28
			if edge:
				var dv:=Vector2.ZERO
				if field.tile(x,z)!=field.tile(x,z-1): dv.x+=1
				if field.tile(x,z)!=field.tile(x-1,z): dv.y+=1
				# Round corners using the two incident boundary directions.
				if field.tile(x-1,z)!=field.tile(x-1,z-1): dv.x-=1
				if field.tile(x,z-1)!=field.tile(x-1,z-1): dv.y-=1
				j+=dv*.205
			if field.offsets.has(z*STRIDE+x): j=field.offsets[z*STRIDE+x]
			j=j.clamp(Vector2(-.24,-.24),Vector2(.24,.24))
			if x==0 or x==N: j.x=0
			if z==0 or z==N: j.y=0
			var v:=(p+j)*S
			knots.append(Vector3(v.x,noise.get_noise_2dv(q),v.y))
			depths.append(0 if edge else 12)
	for k in depths.size():
		if k%STRIDE: depths[k]=mini(depths[k],depths[k-1]+1)
		if k>=STRIDE: depths[k]=mini(depths[k],depths[k-STRIDE]+1)
	for k in range(depths.size()-1,-1,-1):
		if k%STRIDE<N: depths[k]=mini(depths[k],depths[k+1]+1)
		if k+STRIDE<depths.size(): depths[k]=mini(depths[k],depths[k+STRIDE]+1)

func _point(k:int,t:int)->Vector3:
	var p:=knots[k]
	var h:=p.y
	var dist:=float(depths[k])
	match t:
		0: p.y=5.8+minf(dist,6)*1.2+4*h+noise.get_noise_2d(p.x*6,p.z*6)*1.5
		1: p.y=.45+h*minf(2.1,.38+.32*dist)
		2: p.y=-.28
		3: p.y=-12.0+2*h
		4: p.y=-26.0
		_: p.y=-29.0
	return p
