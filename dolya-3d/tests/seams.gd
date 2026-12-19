extends SceneTree
var failed:=0
var scene

func _initialize():
	run.call_deferred()

func verify(id:int):
	scene.set_trial(false)
	scene.pick_style(id)
	var world=scene.world
	var mesh:Mesh=world.get_node("Relief").mesh
	var base:PackedVector3Array=mesh.surface_get_arrays(0)[0]
	var walls:PackedVector3Array=mesh.surface_get_arrays(1)[0]
	var args:=OS.get_cmdline_user_args()
	if args.size() and id>0:
		var file:=FileAccess.open(args[0]+"/profile%d.bin"%id,FileAccess.WRITE)
		file.store_buffer(walls.to_byte_array())
		file.close()
	var tops:Dictionary={}
	var inverted:=0
	for k in range(0,base.size(),3):
		var a:=base[k]
		var b:=base[k+1]
		var c:=base[k+2]
		for v in [a,b,c]: tops[v]=true
		if (c-a).cross(b-a).y<-.00001:
			if inverted==0: print("flipped ",k," ",a,b,c)
			inverted+=1
	var seams:=0
	var outside:=0
	var empty:=0
	var stretch:=0.
	var nr:=13 if id else 5
	var ns:=4 if id else 1
	var at:=0
	var ends:Dictionary={}
	for edge in world.geology.edges:
		var i:int=edge.x
		var j:int=edge.y
		var u:int=edge.z
		var a:Vector3=world._point(i,u)
		var b:Vector3=world._point(j,u)
		var top_a:=walls[at+1]
		var top_b:=walls[at+6*nr*(ns-1)]
		if not tops.has(top_a) or not tops.has(top_b): seams+=1
		var border:=Vector2(b.x-a.x,b.z-a.z)
		var axis:=Vector2(-border.y,border.x).normalized()
		for n in ns:
			var p:=at+6*nr*n
			var x:=float(n)/ns
			var y:=float(n+1)/ns
			if not walls[p+1].is_equal_approx(top_a.lerp(top_b,x)) or not walls[p].is_equal_approx(top_a.lerp(top_b,y)): seams+=1
			var last:=p+6*(nr-1)
			if walls[last+2].distance_to(a.lerp(b,x))>.0001 or walls[last+5].distance_to(a.lerp(b,y))>.0001: seams+=1
		for e in [i,j]:
			var key:=Vector2i(e,u)
			var line:=PackedVector3Array()
			for k in nr:
				line.append(walls[at+6*k+2] if e==i else walls[at+6*(nr*(ns-1)+k)+5])
			if ends.has(key) and ends[key]!=line: seams+=1
			ends[key]=line
		for k in range(at,at+ns*nr*6,3):
			if (walls[k+2]-walls[k]).cross(walls[k+1]-walls[k]).length_squared()<1e-14: empty+=1
			for r in 3:
				var p:=walls[k+r]-a
				var depth:=axis.dot(Vector2(p.x,p.z))
				if depth<-.00015: outside+=1
				stretch=maxf(stretch,depth)
		at+=ns*nr*6
	print("Style ",id," tris ",walls.size()/3," seams ",seams," outside ",outside," flat ",empty," inversions ",inverted," depth ",stretch)
	if seams+outside+empty+inverted>0 or (id>0 and stretch<.5): failed+=1
	# Compare the picking surface to the two shader poses after returning from the lab.
	var shades:PackedColorArray=mesh.surface_get_arrays(1)[Mesh.ARRAY_COLOR]
	scene.set_trial(true)
	for low in [true,false]:
		scene.set_rock_height(low)
		var picked:PackedVector3Array=scene.party.sight.trail.relief_shape.get_faces()
		if picked.size()!=base.size()+walls.size():
			failed+=1
			continue
		var worst:=0.
		for k in range(0,walls.size(),37):
			var pt:=walls[k]
			if low and shades[k].a<.999: pt.y=.55+(pt.y-.55)*.40
			elif not low: pt.y+=18.*(1.-shades[k].a)
			worst=maxf(worst,picked[base.size()+k].distance_to(pt))
		print("Pick low ",low," max delta ",worst)
		if worst>.0001: failed+=1

func run():
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	for i in 4: verify(i)
	print("GEO failures=",failed)
	quit(int(failed>0))
