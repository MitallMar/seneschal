extends RefCounted
# Three samples across a terrain tile. The middle one is the original route centre.
const N:=600
const PITCH:=500.0/N
const HALF:=Vector2(.5,.5)
const CLEARANCE:=.72
var map:=AStarGrid2D.new()
var blocked:=PackedByteArray()
var seen:=PackedByteArray()
var explored:=0
var terrain
var texture:ImageTexture
var dirty:=false

static func cell(p:Vector2)->Vector2i:
	return Vector2i((p/PITCH).floor())

static func point(c:Vector2i)->Vector2:
	return (Vector2(c)+HALF)*PITCH

func setup(world):
	terrain=world
	blocked.resize(N*N)
	seen.resize(N*N)
	map.region=Rect2i(0,0,N,N)
	map.cell_size=Vector2.ONE*PITCH
	map.offset=HALF*PITCH
	map.diagonal_mode=AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	map.default_compute_heuristic=AStarGrid2D.HEURISTIC_OCTILE
	map.default_estimate_heuristic=AStarGrid2D.HEURISTIC_OCTILE
	map.update()
	map.fill_solid_region(map.region,true)
	for z in N:
		for x in N:
			if world.field.tile(x/3,z/3)!=1 or x==0 or z==0 or x==N-1 or z==N-1:
				blocked[z*N+x]=1
	# Expand actual displaced edges, including water and drop-offs.
	for z in 200:
		for x in 200:
			if world.field.tile(x,z)!=1: continue
			var k:=z*201+x
			if world.field.tile(x+1,z)!=1: _edge(k+1,k+202)
			if world.field.tile(x-1,z)!=1: _edge(k,k+201)
			if world.field.tile(x,z+1)!=1: _edge(k+201,k+202)
			if world.field.tile(x,z-1)!=1: _edge(k,k+1)
	for rock in world.shore.get_children():
		var hull:=PackedVector2Array()
		var t:Transform3D=rock.transform
		for v in world.shore.outlines[rock.mesh]:
			var p:=t*Vector3(v.x,0,v.y)
			hull.append(Vector2(p.x,p.z))
		var rect:=Rect2(hull[0],Vector2.ZERO)
		for p in hull: rect=rect.expand(p)
		for j in hull.size(): _exclude(hull[j-1],hull[j])
		var box:=Rect2i(cell(rect.position),cell(rect.end)-cell(rect.position)+Vector2i.ONE).intersection(map.region)
		for y in range(box.position.y,box.end.y):
			for x in range(box.position.x,box.end.x):
				if Geometry2D.is_point_in_polygon(point(Vector2i(x,y)),hull): blocked[y*N+x]=1
	texture=ImageTexture.create_from_image(Image.create_from_data(N,N,false,Image.FORMAT_R8,seen))
	_build_picker(world)

func _edge(i:int,j:int):
	var a:Vector3=terrain.knots[i]
	var b:Vector3=terrain.knots[j]
	_exclude(Vector2(a.x,a.z),Vector2(b.x,b.z))

func _exclude(a:Vector2,b:Vector2):
	var lo:=(cell(a.min(b))-Vector2i.ONE).max(Vector2i.ZERO)
	var hi:=(cell(a.max(b))+Vector2i.ONE).min(Vector2i(N-1,N-1))
	for y in range(lo.y,hi.y+1):
		for x in range(lo.x,hi.x+1):
			var p:=point(Vector2i(x,y))
			if p.distance_to(Geometry2D.get_closest_point_to_segment(p,a,b))<CLEARANCE:
				blocked[y*N+x]=1

# Only the static terrain participates in mouse picking. Match the wall vertex shader.
var relief_shape:ConcavePolygonShape3D
var rock_shapes:Array[CollisionShape3D]=[]
func _build_picker(world):
	var body:=StaticBody3D.new()
	world.add_child(body)
	relief_shape=ConcavePolygonShape3D.new()
	relief_shape.backface_collision=true
	var ground:=CollisionShape3D.new()
	ground.shape=relief_shape
	body.add_child(ground)
	if world.has_node("Lake"):
		var lake:=CollisionShape3D.new()
		lake.shape=world.get_node("Lake").mesh.create_trimesh_shape()
		body.add_child(lake)
	if not world.shore.meshes.is_empty():
		var shapes:Dictionary={}
		for rock in world.shore.get_children():
			var pick:=CollisionShape3D.new()
			if not shapes.has(rock.mesh): shapes[rock.mesh]=rock.mesh.create_trimesh_shape()
			pick.shape=shapes[rock.mesh]
			pick.transform=rock.transform
			body.add_child(pick)
			rock_shapes.append(pick)

func resize_picker(world,low:bool):
	var mesh:Mesh=world.get_node("Relief").mesh
	var faces:=PackedVector3Array()
	for surface in mesh.get_surface_count():
		var arrays:=mesh.surface_get_arrays(surface)
		var verts:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var colors:PackedColorArray=arrays[Mesh.ARRAY_COLOR]
		for i in verts.size():
			if world.style>=4 and surface>=1:
				var h:=maxf(0.,verts[i].y-.85)
				verts[i].y+=-.6*h if low else 18.*smoothstep(0.,10.,h)
			elif colors[i].a<.999:
				if low: verts[i].y=.55+(verts[i].y-.55)*.40
				else: verts[i].y+=18.*(1.-colors[i].a)
		faces.append_array(verts)
	relief_shape.set_faces(faces)
	for i in rock_shapes.size():
		rock_shapes[i].transform=world.shore.transform*world.shore.get_child(i).transform

func remember(ids:PackedInt32Array):
	for id in ids:
		if seen[id]: continue
		seen[id]=255
		explored+=1
		dirty=true
		if not blocked[id]: map.set_point_solid(Vector2i(id%N,id/N),false)

func refresh():
	if dirty:
		texture.update(Image.create_from_data(N,N,false,Image.FORMAT_R8,seen))
		dirty=false

func known(p:Vector2)->bool:
	var c:=cell(p)
	return map.region.has_point(c) and seen[c.y*N+c.x]!=0

func free_at(p:Vector2)->bool:
	var c:=cell(p)
	return map.region.has_point(c) and not map.is_point_solid(c)

func floor_at(p:Vector2)->Vector3:
	# Barycentric height on the actual triangle, including shifted cell boundaries.
	var x0:=floori(p.x/2.5)
	var y0:=floori(p.y/2.5)
	for y in range(maxi(0,y0-1),mini(200,y0+2)):
		for x in range(maxi(0,x0-1),mini(200,x0+2)):
			if terrain.field.tile(x,y)!=1: continue
			var k:=y*201+x
			var a:Vector3=terrain._point(k,1)
			var c:Vector3=terrain._point(k+202,1)
			for j in [1,201]:
				var b:Vector3=terrain._point(k+j,1)
				var w:=Geometry3D.get_triangle_barycentric_coords(Vector3(p.x,0,p.y),Vector3(a.x,0,a.z),Vector3(b.x,0,b.z),Vector3(c.x,0,c.z))
				if w.x>=-.00001 and w.y>=-.00001 and w.z>=-.00001:
					return Vector3(p.x,w.x*a.y+w.y*b.y+w.z*c.y,p.y)
	return Vector3.INF

# Supercover traversal. A corner cannot shortcut two diagonal cells.
func clear(a:Vector2,b:Vector2)->bool:
	var c:=cell(a)
	var end:=cell(b)
	var d:=b-a
	var step:=Vector2i(d.sign())
	var inc:=Vector2(PITCH/absf(d.x) if d.x else INF,PITCH/absf(d.y) if d.y else INF)
	var edge:=point(c)+Vector2(step)*PITCH*.5
	var cross:=Vector2((edge.x-a.x)/d.x if d.x else INF,(edge.y-a.y)/d.y if d.y else INF)
	# At the far edge of the map float32 rounding on a short segment
	# can split a single corner crossing into two axis crossings.
	const CORNER_EPS:=.0001
	while c!=end:
		if c.x==end.x or (c.y!=end.y and cross.y<cross.x-CORNER_EPS):
			c.y+=step.y
			cross.y+=inc.y
		elif c.y==end.y or cross.x<cross.y-CORNER_EPS:
			c.x+=step.x
			cross.x+=inc.x
		else:
			if map.is_point_solid(c+Vector2i(step.x,0)) or map.is_point_solid(c+Vector2i(0,step.y)): return false
			c+=step
			cross+=inc
		if map.is_point_solid(c): return false
	return true

func path(a:Vector2,b:Vector2)->PackedVector2Array:
	var line:=PackedVector2Array()
	if not free_at(a) or not free_at(b): return line
	if clear(a,b):
		line.append(b)
		return line
	var route:=map.get_point_path(cell(a),cell(b))
	var i:=0
	while i<route.size():
		var j:=route.size()-1
		while j>i and not clear(a,route[j]): j-=1
		a=route[j]
		line.append(a)
		i=j+1
	return line
