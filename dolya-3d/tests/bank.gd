extends SceneTree
var scene
var world
var failed:=0
var nav:int
var sight:int
var floor_hash:int

func _initialize():
	run.call_deferred()

func check(ok:bool,label:String):
	if not ok:
		failed+=1
		print("FAIL ",label)

func check_fragments(verts:PackedVector3Array):
	# A fragment is a closed pair of six-sided cones. Check its entire
	# projected convex hull against neighbouring non-rock cells.
	var outside:=0
	for k in range(0,verts.size(),36):
		var mid:=Vector2(verts[k].x,verts[k].z)
		var cell:=Vector2i(mid/2.5)
		var pts:=PackedVector2Array()
		for j in 36: pts.append(Vector2(verts[k+j].x,verts[k+j].z))
		var hull:=Geometry2D.convex_hull(pts)
		for y in range(cell.y-1,cell.y+2):
			for x in range(cell.x-1,cell.x+2):
				if x<0 or y<0 or x>=200 or y>=200 or world.field.tile(x,y)==0: continue
				var i:=y*201+x
				var quad:=PackedVector2Array()
				for index in [i,i+1,i+202,i+201]:
					var p:Vector3=world.knots[index]
					quad.append(Vector2(p.x,p.z))
				if Geometry2D.intersect_polygons(quad,hull).size(): outside+=1
	print("Debris ",verts.size()/36," non-solid intersections ",outside)
	check(outside==0 and verts.size()>0,"debris bounds")

func verify(id:int):
	scene.set_trial(false)
	scene.pick_style(id)
	var bank=world.bank
	var mesh:Mesh=world.get_node("Relief").mesh
	var trail=scene.party.sight.trail
	check(hash(trail.blocked)==nav and hash(world.barriers)==sight,"path or barriers")
	check(hash(mesh.surface_get_arrays(0)[0])==floor_hash,"ground changed")
	var floor_edges:=0
	var level:=0
	var depth:=0.
	var sharp:=0
	var worst:=0.
	for e in world.geology.edges:
		var a:int=bank.idx(e.x)
		var b:int=bank.idx(e.y)
		var m:=int((a+b)/2)
		var rise:float=absf(bank.upper[m].y-.5*(bank.upper[a].y+bank.upper[b].y))
		if rise>1.5: sharp+=1
		worst=maxf(worst,rise)
		if e.z==1:
			floor_edges+=1
			var foot:Vector3=world._point(e.x,1)
			var end:Vector3=world._point(e.y,1)
			if absf(bank.upper[m].y-.5*(foot.y+end.y))<.02: level+=1
			if bank.toe[a].distance_to(foot)>.0001 or bank.toe[b].distance_to(end)>.0001: failed+=1
	var inverted:=0
	for i in bank.active.size():
		if not bank.active[i]: continue
		if bank.upper[i].y<bank.under[i].y or bank.under[i].y<bank.toe[i].y: inverted+=1
		if bank.under[i].y-bank.toe[i].y>1.: depth=maxf(depth,bank.distance[i])
	print("Mode ",id," near level ",level,"/",floor_edges," recess depth ",depth," sharp ",sharp," worst ",worst," inversions ",inverted)
	check(not inverted,"sheet order")
	if id==4: check(level>0 and sharp==0,"ramp")
	if id==6: check(depth>=2.5,"recess")
	if id==5 or id==7: check_fragments(mesh.surface_get_arrays(2)[0])
	var surfaces:Array=[]
	for i in mesh.get_surface_count():
		var v:PackedVector3Array=mesh.surface_get_arrays(i)[0]
		var empty:=0
		for k in range(0,v.size(),3):
			if (v[k+1]-v[k]).cross(v[k+2]-v[k]).length_squared()<1e-14: empty+=1
		check(empty==0,"degenerate "+str(i)+" count "+str(empty))
		surfaces.append(v)
	scene.set_trial(true)
	for low in [true,false]:
		scene.set_rock_height(low)
		var picked:PackedVector3Array=trail.relief_shape.get_faces()
		var offset:=0
		var error:=0.
		for index in surfaces.size():
			var v:PackedVector3Array=surfaces[index]
			for k in range(0,v.size(),31):
				var p:=v[k]
				if index and p.y>.85:
					if low: p.y=.85+.4*(p.y-.85)
					else: p.y+=18.*smoothstep(.85,10.85,p.y)
				error=maxf(error,p.distance_to(picked[offset+k]))
			offset+=v.size()
		check(offset==picked.size() and error<.0001,"picker "+str(error))

func verify_zones():
	var bank=world.bank
	var edges:=[0,0,0]
	var conflict:=0
	var max_change:=0.
	for e in world.geology.edges:
		if e.z!=1: continue
		var i:int=bank.idx(e.x)
		var j:int=bank.idx(e.y)
		var a:Vector3=bank.points[i]
		var b:Vector3=bank.points[j]
		var v:float=bank.zones.at(Vector2(a.x,a.z))
		var w:float=bank.zones.at(Vector2(b.x,b.z))
		max_change=maxf(max_change,absf(w-v))
		edges[0 if v<-.55 else (2 if v>.55 else 1)]+=1
	for i in bank.active.size():
		if bank.scree[i]>.001 and bank.under[i].y>bank.toe[i].y+.001: conflict+=1
	print("Talus, neutral, cornice edges ",edges," max change ",max_change," conflicts ",conflict)
	check(conflict==0 and edges.min()>0 and max_change<.3,"zoning")

func verify_floor():
	# Check all six corners in the original order of each dry tile, not just
	# a centre height or a hash of the cached variant.
	var v:PackedVector3Array=world.bank.floor_mesh[0]
	var dry:=0
	var mismatch:=0
	var at:=0
	for z in 200:
		for x in 200:
			var t:int=world.field.tile(x,z)
			if t==0 or t==2: continue
			while at<v.size() and (v[at+2]-v[at]).cross(v[at+1]-v[at]).y<.00001:
				at+=3
			if t==1:
				var k:=z*201+x
				for corner in [k,k+1,k+202,k,k+202,k+201]:
					if at>=v.size() or v[at]!=world._point(corner,1): mismatch+=1
					at+=1
				dry+=1
			else:
				at+=6
	print("Original dry tiles ",dry," changed vertices ",mismatch)
	check(dry==(25620 if world.field.chambers else (27530 if world.field.tunnels else 10978)) and mismatch==0,"unchanged floor")

func run():
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	world=scene.world
	nav=hash(scene.party.sight.trail.blocked)
	sight=hash(world.barriers)
	floor_hash=hash(world.bank.floor_mesh[0])
	verify_floor()
	verify_zones()
	# Inspect the active parameters at generation time, independently of caching.
	for id in [7,4,5,6]: verify(id)
	print("BANK failures=",failed)
	quit(int(failed>0))
