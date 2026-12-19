extends SceneTree
var scene
var failed:=0
var out:String

func _initialize():
	run.call_deferred()

func check(ok:bool,label:String):
	if not ok:
		failed+=1
		print("FAIL ",label)

func snap(label:String):
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var img:=root.get_texture().get_image()
	check(img.save_png(out+"/"+label+".png")==OK,label)

func click(b:Button):
	var p:=root.get_final_transform()*b.get_global_rect().get_center()
	for down in [true,false]:
		var e:=InputEventMouseButton.new()
		e.position=p
		e.button_index=MOUSE_BUTTON_LEFT
		e.pressed=down
		Input.parse_input_event(e)
		await process_frame

# Project the actual rendered top triangles back onto the cell centres.
func verify_mesh():
	var seen:=PackedByteArray()
	seen.resize(40000)
	var errors:=0
	var area:=0.0
	for name in ["Relief","Lake"]:
		if not scene.world.has_node(name): continue
		var mesh:Mesh=scene.world.get_node(name).mesh
		var points:PackedVector3Array=mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		for k in range(0,points.size(),3):
			var a:=points[k]
			var b:=points[k+1]
			var c:=points[k+2]
			var normal:=(c-a).cross(b-a)
			if abs(normal.y)<.00001: continue
			if normal.y<0: errors+=1
			area+=normal.y*.5
			var x:=int((a.x+b.x+c.x)/7.5)
			var z:=int((a.z+b.z+c.z)/7.5)
			var pt:=Vector2(x+.5,z+.5)*2.5
			var inside:=true
			for i in 3:
				var p:=points[k+i]
				var q:=points[k+(i+1)%3]
				if Vector2(q.x-p.x,q.z-p.z).cross(pt-Vector2(p.x,p.z))<-.00001:
					inside=false
			if not inside: continue
			var t:int=scene.world.field.tile(x,z)
			var height:=(a.y+b.y+c.y)/3
			var material:=2 if name=="Lake" else (4 if height< -20 else (3 if height< -5 else (0 if height>2.65 else 1)))
			if material!=t: errors+=1
			seen[x+z*200]=1
	print("Geometry "," centres ",seen.count(1)," errors ",errors," area ",area)
	check(seen.count(1)==40000 and errors==0 and abs(area-250000)<.25,"projected geometry")

func run():
	out=OS.get_cmdline_user_args()[0]
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	scene.set_trial(false)
	scene.pick_style(0) # The original projection assumes vertical sides.
	for i in 6: await process_frame
	verify_mesh()
	var f=scene.world.field
	check(f.counts==[21592,10978,4958,1679,793],"counts")
	check(f.origin==Vector2i(808,224),"origin")
	for n in 2:
		var line=f.tracks[n]
		var length:=0.0
		for i in line.size():
			var p:Vector3=line[i]
			check(f.tile(int(p.x/2.5),int(p.z/2.5))==1,"dry")
			if i: length+=p.distance_to(line[i-1])
		print("Track ",n," ",length)
		check(abs(length-[715.1955,386.0965][n])<.001,"length")
	await snap("lake")
	for i in [0,2,3,4,5,1]:
		await click(scene.shots[i])
		check(scene.selected==i,"button "+str(i))
		if i!=1: await snap("shot"+str(i))
	await click(scene.rock_btn)
	check(not scene.world.shore.visible,"rocks off")
	await click(scene.rock_btn)
	check(scene.world.shore.visible,"rocks on")
	await click(scene.route_btn)
	check(scene.world.lines.visible,"overlay")
	await snap("paths")
	var e:=InputEventMouseButton.new()
	e.position=Vector2(350,370)
	e.button_index=MOUSE_BUTTON_WHEEL_UP
	e.pressed=true
	Input.parse_input_event(e)
	await process_frame
	check(scene.span<197,"wheel")
	var old:Vector3=scene.focus
	var ang:float=scene.angle
	for mask in [MOUSE_BUTTON_MASK_LEFT,MOUSE_BUTTON_MASK_RIGHT]:
		var m:=InputEventMouseMotion.new()
		m.position=e.position
		m.relative=Vector2(60,40)
		m.button_mask=mask
		Input.parse_input_event(m)
		await process_frame
	check(scene.focus!=old and scene.angle!=ang,"drag")
	scene.load_map("res://cavern.tscn")
	check(scene.world.field==f,"invalid input")
	if OS.get_cmdline_user_args().size()>1:
		scene.load_map(OS.get_cmdline_user_args()[1]+"/patch.json")
		await process_frame
		verify_mesh()
		check(scene.world.field.counts==[22496,17011,0,0,493],"patch")
		check(not scene.route_btn.visible,"no routes")
		check(not scene.rock_btn.visible and scene.world.shore.get_child_count()==0,"no lake")
		check(scene.shots[0].visible and not scene.shots[4].visible,"patch controls")
		await snap("patch")
	print("CHECK failures=",failed)
	quit(int(failed>0))
