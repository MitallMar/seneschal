extends SceneTree
# Rebuild projections from the *imported* mesh and final transforms, independent
# of the placement footprints. A cell counts as lost even for a partial overlap.
var failed:=0
var world
var hulls:Array[PackedVector2Array]
var limits:Array[Rect2]
const S=2.5

func check(ok:bool,label:String):
	if not ok:
		failed+=1
		print("FAIL ",label)

func _initialize():
	run.call_deferred()

func quad(cell:Vector2i)->PackedVector2Array:
	var k:=cell.x+201*cell.y
	var poly:=PackedVector2Array()
	for i in [k,k+1,k+202,k+201]:
		var p:Vector3=world.knots[i]
		poly.append(Vector2(p.x,p.z))
	return poly

func blocked(cell:Vector2i)->bool:
	var p:=Vector2(cell)*S
	var area:=Rect2(p,Vector2(S,S)).grow(.61)
	for i in hulls.size():
		if not limits[i].intersects(area): continue
		var grid:=PackedVector2Array([p,p+Vector2(S,0),p+Vector2(S,S),p+Vector2(0,S)])
		for shape in [grid,quad(cell)]:
			if not Geometry2D.intersect_polygons(hulls[i],shape).is_empty(): return true
	return false

# Base vertices embedded in the solid part of Relief. Exclude lake and floor,
# leave 10 cm below even the lowest of the four displaced rock corners.
func anchored(p:Vector3)->bool:
	var cell:=Vector2i(p.x/S,p.z/S)
	for dx in range(-1,2):
		for dz in range(-1,2):
			var c:=cell+Vector2i(dx,dz)
			if not Rect2i(0,0,200,200).has_point(c) or world.field.tile(c.x,c.y)!=0: continue
			if not Geometry2D.is_point_in_polygon(Vector2(p.x,p.z),quad(c)): continue
			var k:=c.x+c.y*201
			for i in [k,k+1,k+202,k+201]:
				if world._point(i,0).y<p.y+.1: return false
			return true
	return false

func run():
	var scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	world=scene.world
	var rocks:Array=world.shore.get_children()
	check(rocks.size()>0,"empty")
	var signature:=[]
	var smallest:=INF
	var local_count:=0
	var counts:Dictionary={}
	var hall:=0
	for rock in rocks:
		var t:Transform3D=rock.transform
		var id:int=world.shore.meshes.find(rock.mesh)
		counts[id]=counts.get(id,0)+1
		if Rect2(6*S,108*S,40*S,40*S).has_point(Vector2(t.origin.x,t.origin.z)): hall+=1
		signature.append([id,t])
		check(id>=0 and rock.get_active_material(0)==load("res://slate.tres"),"shared material")
		var points:=PackedVector2Array()
		var base:=PackedVector2Array()
		for p in t*rock.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
			var xz:=Vector2(p.x,p.z)
			points.append(xz)
			if p.y<t.origin.y and anchored(p): base.append(xz)
		var anchors:=Geometry2D.convex_hull(base)
		var area:=0.0
		for i in range(1,anchors.size()-1):
			area+=absf((anchors[i]-anchors[0]).cross(anchors[i+1]-anchors[0]))*.5
		smallest=minf(area,smallest)
		check(area>.1,"support "+str(rock.name)+" "+str(area)+" "+str(t))
		var hull:=Geometry2D.convex_hull(points)
		var bounds:=Rect2(hull[0],Vector2.ZERO)
		for p in hull: bounds=bounds.expand(p)
		for i in hulls.size():
			if bounds.intersects(limits[i]):
				check(Geometry2D.intersect_polygons(hulls[i],hull).is_empty(),"overlap")
		limits.append(bounds)
		hulls.append(hull)
		if Rect2(85*S,40*S,40*S,40*S).has_point(Vector2(t.origin.x,t.origin.z)): local_count+=1
	print("Hall ",hall," models ",counts)
	check(hall>0 and counts.size()==5,"variety")
	print("Rocks ",rocks.size()," local ",local_count," min embedded hull m2 ",smallest," transforms ",hash(signature))
	var grid:=AStarGrid2D.new()
	grid.region=Rect2i(85,40,40,40)
	grid.diagonal_mode=AStarGrid2D.DIAGONAL_MODE_NEVER
	grid.update()
	var lost:=0
	var dry:=0
	for z in range(40,80):
		for x in range(85,125):
			var c:=Vector2i(x,z)
			var floor_cell:bool=world.field.tile(x,z)==1
			var taken:=floor_cell and blocked(c)
			if taken: lost+=1
			if floor_cell: dry+=1
			grid.set_point_solid(c,not floor_cell or taken)
	var local:Array[Vector2i]=[]
	for index in 2:
		var track:PackedVector3Array=world.field.tracks[index]
		for point in track:
			var c:=Vector2i(point.x/S,point.z/S)
			check(not blocked(c),"track "+str(index)+" "+str(c))
			if index==0 and grid.region.has_point(c): local.append(c)
		print("Protected track ",index," cells ",track.size())
	check(local.size()==40 and dry==243 and local_count>0,"shore sample")
	var path:=grid.get_id_path(local.front(),local.back())
	check(not path.is_empty(),"disconnected")
	print("Dry ",dry," partially or fully occupied ",lost," local A ",local.size()," path length in cells ",path.size())
	scene.load_map("res://layer.json")
	var repeat:=[]
	for rock in scene.world.shore.get_children(): repeat.append([scene.world.shore.meshes.find(rock.mesh),rock.transform])
	check(signature==repeat,"repeat load")
	print("CLEARANCE failures=",failed)
	quit(int(failed>0))
