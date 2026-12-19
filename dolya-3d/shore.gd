extends Node3D
const Field=preload("res://field.gd")
const S=Field.STEP
const N=Field.N
const MODELS=[preload("res://gate.glb"), preload("res://terraces.glb"),
    preload("res://comb.glb"), preload("res://crown.glb"), preload("res://talus.glb")]
var field:Field
var meshes:Array[Mesh]=[]
var outlines:Dictionary={}
var anchors:Dictionary={}
var reserved:Dictionary
var bins:Dictionary
var walls:Array[Dictionary]

func _init(f:Field):
	name="Shore"
	field=f
	for path in f.tracks:
		for p in path:
			reserved[Vector2i(p.x/S,p.z/S)]=true

func near_water(cell:Vector2i)->bool:
	for z in range(-11,12):
		for x in range(-11,12):
			if x*x+z*z<=121 and field.tile(cell.x+x,cell.y+z)==2: return true
	return false

# Winding is inherited from the real high-to-low boundary of Relief.
func wall(a:Vector3,b:Vector3,c:Vector3,d:Vector3,water:bool):
	if field.tunnels and not ((field.chambers or field.passages) and water): return
	var center:=(a+b)*.5
	var mid:=Vector2(center.x,center.z)
	var cell:=Vector2i(mid/S)
	var hall:=Rect2i(6,108,40,40).has_point(cell)
	if not hall and not water and not near_water(cell): return
	var edge:=Vector2(b.x-a.x,b.z-a.z).normalized()
	var key:=hash([field.seed_value,field.origin*2+Vector2i((mid*2/S).round())])
	walls.append({"key":key,"mid":mid,"edge":edge,"water":water,
		"base":minf(d.y,c.y),"height":center.y-(d.y+c.y)*.5})

func build(knots:PackedVector3Array):
	if walls.is_empty(): return
	for model in MODELS:
		var source:Node=model.instantiate()
		var mesh:Mesh=source.find_children("*","MeshInstance3D")[0].mesh
		source.free()
		meshes.append(mesh)
		var pts:=PackedVector2Array()
		var roots:=PackedVector2Array()
		for p in mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
			pts.append(Vector2(p.x,p.z))
			if p.y<0: roots.append(Vector2(p.x,p.z))
		outlines[mesh]=Geometry2D.convex_hull(pts)
		anchors[mesh]=roots
	walls.sort_custom(func(a,b): return a.key<b.key)
	for pass_id in 3:
		for item in walls:
			_place(item,knots,pass_id)

func _place(item:Dictionary,knots:PackedVector3Array,pass_id:int):
	var rng:=RandomNumberGenerator.new()
	rng.seed=item.key+pass_id*7919
	var edge:Vector2=item.edge
	var out:=Vector2(edge.y,-edge.x)
	var turn:=rng.randf_range(-.25,.25)+rng.randi_range(0,1)*PI
	if rng.randf()<.17: turn+=PI*.5
	var size:=rng.randf_range(.92,1.6) if item.water else rng.randf_range(.75,1.41)
	var scale_x:=size*rng.randf_range(1.05,1.94)
	var scale_z:=size*rng.randf_range(.78,1.38)
	var h:=clampf((item.height+2.8)*size*rng.randf_range(.87,1.65),6.8,20.0)
	var depth:=rng.randf_range(-.12,.42) if item.water else rng.randf_range(.11,.49)
	if not item.water: h*=1.15
	if pass_id==1:
		scale_x=rng.randf_range(.62,1.14)
		scale_z=rng.randf_range(.65,1.14)
		h=clampf(item.height*rng.randf_range(1.05,1.93),5,12)
		depth=rng.randf_range(.02,.62) if item.water else rng.randf_range(.11,.46)
	if pass_id==2:
		if rng.randf()>.55: return
		scale_x=rng.randf_range(.32,.68)
		scale_z=rng.randf_range(.38,.77)
		h=clampf(item.height*rng.randf_range(.54,1.46),2,7)
		depth=rng.randf_range(-.27,.21) if item.water else rng.randf_range(.11,.5)
	# Keep the two distinctive silhouettes rare. Low scree fits small gaps.
	var pool:=[0,1,1,2,3,4,4] if pass_id==0 else [0,1,1,4,4,4]
	var mesh:=meshes[pool[hash([item.key,pass_id])%pool.size()]]
	var footprint:PackedVector2Array=outlines[mesh]
	var rotation:=edge.angle()+turn
	var shape:=Transform2D(rotation,Vector2(scale_x,scale_z),0,Vector2.ZERO)
	var reach:=0.0
	for p in footprint: reach=maxf(reach,out.dot(shape*p))
	shape.origin=item.mid-out*reach*depth
	var hull:=shape*footprint
	for point in hull:
		if not Rect2(.01,.01,N*S-.02,N*S-.02).has_point(point): return
	# Check only footprints sharing a 20 m square. Keep the true outline for narrow bends.
	var bounds:=Rect2(hull[0],Vector2.ZERO)
	for p in hull: bounds=bounds.expand(p)
	var buckets:Array[Vector2i]=[]
	for z in range(int(bounds.position.y/20),int(bounds.end.y/20)+1):
		for x in range(int(bounds.position.x/20),int(bounds.end.x/20)+1):
			var key:=Vector2i(x,z)
			buckets.append(key)
			for other in bins.get(key,[]):
				if not Geometry2D.intersect_polygons(hull,other).is_empty(): return
	if _blocked(hull,bounds,knots) or not _supported(shape,knots,anchors[mesh]): return
	for key in buckets:
		if not bins.has(key): bins[key]=[]
		bins[key].append(hull)
	var rock:=MeshInstance3D.new()
	rock.mesh=mesh
	rock.name="Rock_%d_%d"%[item.key,pass_id]
	var pos:=Vector3(shape.origin.x,item.base-.27,shape.origin.y)
	rock.transform=Transform3D(Basis(Vector3.UP,-rotation).scaled_local(
		Vector3(scale_x,h/8.70,scale_z)),pos)
	add_child(rock)

# The foot must penetrate solid rock even on a convex corner or tiny island.
func _supported(shape:Transform2D,knots:PackedVector3Array,roots:PackedVector2Array)->bool:
	var samples:=PackedVector2Array()
	for p in shape*roots:
		var cell:=Vector2i(p/S)
		if field.tile(cell.x,cell.y)!=0: continue
		var k:=cell.y*(N+1)+cell.x
		var face:=PackedVector2Array()
		for i in [k,k+1,k+N+2,k+N+1]:
			face.append(Vector2(knots[i].x,knots[i].z))
		if not Geometry2D.is_point_in_polygon(p,face): continue
		if samples.is_empty() or (samples.size()==1 and samples[0].distance_to(p)>.6):
			samples.append(p)
		elif samples.size()==2 and absf((samples[1]-samples[0]).cross(p-samples[0]))>.3:
			return true
	return false

func _blocked(hull:PackedVector2Array,bounds:Rect2,knots:PackedVector3Array)->bool:
	# Protect both nominal route cells and the displaced top quads.
	for z in range(maxi(0,int(bounds.position.y/S)-1),mini(N,int(bounds.end.y/S)+2)):
		for x in range(maxi(0,int(bounds.position.x/S)-1),mini(N,int(bounds.end.x/S)+2)):
			var cell:=Vector2i(x,z)
			var tile:=field.tile(x,z)
			if tile==0 or tile==2: continue
			var center:=(Vector2(cell)+Vector2(.5,.5))*S
			if tile==1 and not field.chambers and not field.passages and not reserved.has(cell):
				if Geometry2D.is_point_in_polygon(center,hull):
					if reserved.is_empty(): return true
					if field.tile(x-1,z)!=1 and field.tile(x+1,z)!=1: return true
					if field.tile(x,z-1)!=1 and field.tile(x,z+1)!=1: return true
				continue
			var k:=z*(N+1)+x
			var quad:=PackedVector2Array()
			for i in [k,k+1,k+N+2,k+N+1]:
				quad.append(Vector2(knots[i].x,knots[i].z))
			if Geometry2D.intersect_polygons(hull,quad).size(): return true
			var square:=PackedVector2Array()
			for v in [Vector2(-1,-1),Vector2(1,-1),Vector2(1,1),Vector2(-1,1)]:
				square.append(center+v*(S*.5+.05))
			if Geometry2D.intersect_polygons(hull,square).size(): return true
	return false

# Sample the water-plane cross section of each transformed mesh. The mask
# augments the existing shallows only while the matching geometry is visible.
func shallows(material:ShaderMaterial):
	if bins.is_empty(): return
	const RES=2000
	var mask:=Image.create_empty(RES,RES,false,Image.FORMAT_R8)
	var cache:Dictionary={}
	var waterline:=-.28
	for rock in get_children():
		var matrix:Transform3D=rock.transform
		if matrix.origin.y>waterline: continue
		if not cache.has(rock.mesh): cache[rock.mesh]=rock.mesh.get_faces()
		var faces:PackedVector3Array=cache[rock.mesh]
		var level:=(waterline-matrix.origin.y)/matrix.basis.y.y
		for i in range(0,faces.size(),3):
			if faces[i].y>level and faces[i+1].y>level and faces[i+2].y>level: continue
			var cuts:=PackedVector2Array()
			for j in 3:
				var a:=faces[i+j]
				var b:=faces[i+(j+1)%3]
				if (a.y>level)==(b.y>level): continue
				var p:=matrix*a.lerp(b,(level-a.y)/(b.y-a.y))
				cuts.append(Vector2(p.x,p.z)*(RES/(N*S)))
			if cuts.size()!=2: continue
			var steps:=maxi(1,ceili(cuts[0].distance_to(cuts[1])))
			for k in steps:
				var pt:=cuts[0].lerp(cuts[1],float(k)/steps)-Vector2(.5,.5)
				var px:=Vector2i(pt.round())
				for y in range(maxi(0,px.y-5),mini(RES,px.y+6)):
					for x in range(maxi(0,px.x-5),mini(RES,px.x+6)):
						var value:=1.0-pt.distance_to(Vector2(x,y))*.2
						if value>mask.get_pixel(x,y).r: mask.set_pixel(x,y,Color(value,0,0))
	mask.generate_mipmaps()
	material.set_shader_parameter("shore_mask",ImageTexture.create_from_image(mask))
	material.set_shader_parameter("extent",N*S)
	material.set_shader_parameter("show_shore",true)
	visibility_changed.connect(func(): material.set_shader_parameter("show_shore",visible))
