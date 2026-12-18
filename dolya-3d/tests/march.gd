extends "res://tests/party.gd"

var party
var trail
var march
var samples:=0
var least:=INF
var eye_error:=0.
var steps:=0
var max_frame:=0.
var terrain_errors:=0
var collisions:=0


func click(at:Vector2,append:=false,button:=MOUSE_BUTTON_LEFT):
	for pressed in [true,false]:
		var e:=InputEventMouseButton.new()
		e.pressed=pressed
		e.shift_pressed=append
		e.position=root.get_final_transform()*at
		e.button_index=button
		Input.parse_input_event(e)
		await process_frame

func walk_to(p:Vector2,append:=false,button:=MOUSE_BUTTON_RIGHT):
	var floor_p:Vector3=trail.floor_at(p)
	check(floor_p.is_finite(),"on floor "+str(p))
	if not floor_p.is_finite(): return
	var at:Vector2=scene.camera.unproject_position(floor_p)
	check(root.get_visible_rect().has_point(at),"in viewport "+str(at))
	var seq:int=march.sequence
	await click(at,append,button)
	print("Click ",p," -> ",march.sequence," ",scene.warning.text)
	check(march.sequence==seq+1,"accepted "+str(p))

func verify():
	steps+=1
	for i in 3:
		var actor:Node3D=party.actors[i]
		var p:=actor.position
		var point:=Vector2(p.x,p.z)
		eye_error=maxf(eye_error,point.distance_to(party.sight.origins[i]))
		check(actor.transform==party.proxies[i].transform,"mask transform")
		if not p.is_finite() or not trail.free_at(point): terrain_errors+=1
		# Independent vertical probe against rendered triangle collision.
		if steps%4==0:
			var ray:=PhysicsRayQueryParameters3D.create(p+Vector3.UP*8.,p-Vector3.UP*2.)
			var hit:Dictionary=scene.get_world_3d().direct_space_state.intersect_ray(ray)
			if hit.is_empty() or p.distance_to(hit.position)>.02: terrain_errors+=1
			samples+=1
		for j in range(i):
			var gap:=p.distance_to(party.actors[j].position)
			least=minf(least,gap)
			if gap<.72: collisions+=1
	max_frame=maxf(max_frame,scene.get_process_delta_time())

func finish():
	var start:=Time.get_ticks_msec()
	while march.moving() and Time.get_ticks_msec()-start<30000:
		await process_frame
		verify()
	check(not march.moving(),"orders drained")
	for i in 12: await process_frame
	for i in 3:
		var p:Vector3=party.actors[i].position
		check(party.sight.origins[i].distance_to(Vector2(p.x,p.z))<.01,"final eye "+str(i))

func run():
	out=OS.get_cmdline_user_args()[0]
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	party=scene.party
	trail=party.sight.trail
	march=party.march
	await snap("arrival")
	var start_known:int=trail.explored
	var eye0:=hash(party.sight.rows)
	var start:Vector3=party.actors[0].position
	var pos:Vector2=march.squad[0].pos
	check(party.all and scene.follow and not march.paused,"initial state")
	check(not trail.known(Vector2(273.75,171.25)),"unseen bend")
	check(not march.issue(party.ids(),Vector2(273.75,171.25),false).is_empty(),"no route through unseen")
	check(not march.issue(party.ids(),Vector2(277,124),false).is_empty(),"water")
	await key(KEY_SPACE)
	scene.span=36.
	scene.angle=90.
	scene.tilt=63.
	scene._pose()
	await walk_to(Vector2(250,138))
	await walk_to(Vector2(246,128),true)
	check(march.paused and not march.squad[1].orders.is_empty(),"paused queue")
	await snap("plan")
	for i in 3: check(march.squad[i].orders.size()==2,"two orders")
	check(start==party.actors[0].position and trail.explored==start_known,"pause freezes world")
	check(not march.issue(party.ids(),Vector2(13,13),false).is_empty() and march.squad[0].orders.size()==2,"bad order is atomic")
	await key(KEY_SPACE)
	for i in 24:
		await process_frame
		verify()
	await snap("walk")
	await key(KEY_SPACE)
	var state:=hash([party.actors[0].position,march.elapsed,march.squad[0].orders])
	for i in 8: await process_frame
	check(march.paused and state==hash([party.actors[0].position,march.elapsed,march.squad[0].orders]),"pause in motion")
	await key(KEY_SPACE)
	await finish()
	print("Arrival ",party.actors[0].position," ",party.actors[1].position," ",party.actors[2].position)
	check(party.actors[0].position.distance_to(start)>12.,"walked")
	check(scene.focus.distance_to(start)>10.,"follow")
	check(trail.explored>start_known and hash(party.sight.rows)!=eye0,"revealed ground")
	await snap("formation")
	var scout:Vector3=party.actors[1].position
	await click(scene.camera.unproject_position(scout+Vector3.UP))
	check(not party.all and party.chosen==1,"mouse selects scout")
	var guard:Vector3=party.actors[0].position
	var mage:Vector3=party.actors[2].position
	await walk_to(Vector2(242,116),false,MOUSE_BUTTON_LEFT)
	await finish()
	check(scout.distance_to(party.actors[1].position)>9.,"scout walks")
	check(guard==party.actors[0].position and mage==party.actors[2].position,"only scout moved")
	await key(KEY_0)
	check(party.all,"reselect group")
	await key(KEY_SPACE)
	await walk_to(Vector2(241,113))
	await key(KEY_X)
	check(not march.moving(),"cancel group")
	await key(KEY_SPACE)
	await key(KEY_F)
	scene._pan(Vector2(3,0))
	check(not scene.follow,"free pan")
	await key(KEY_F)
	check(scene.follow,"resume follow")
	Engine.time_scale=3.
	# A long column down the bank, then turn around and return over remembered terrain.
	for goal in [Vector2(240,110),Vector2(238.75,96.25),Vector2(233.75,88.75),Vector2(226.25,81.25),Vector2(216.25,76.25)]:
		var why:String=march.issue(party.ids(),goal,false)
		print("Trail ",goal," ",why)
		check(why.is_empty(),"coast "+str(goal))
		await finish()
	check(trail.known(pos) and party.sight.origins[0].distance_to(pos)>60.,"persistent memory")
	await key(KEY_MINUS)
	await key(KEY_MINUS)
	await key(KEY_MINUS)
	scene.follow=false
	scene.angle=125
	scene.tilt=65
	scene.span=36
	var remembered:Vector3=trail.floor_at(Vector2(239.58,103.75))
	scene.focus=remembered
	scene._pose()
	for eye in party.sight.origins:
		check(eye.distance_to(Vector2(remembered.x,remembered.z))>30.,"outside current radius")
	check(trail.known(Vector2(remembered.x,remembered.z)),"old trail recorded")
	await snap("memory")
	var px:=Vector2i(scene.camera.unproject_position(remembered)*Vector2(root.size)/root.get_visible_rect().size)
	var old_color:=root.get_texture().get_image().get_pixelv(px)
	var blank:=ImageTexture.create_from_image(Image.create_empty(2,2,false,Image.FORMAT_R8))
	party.sight.fog.set_shader_parameter("memory_map",blank)
	await snap("unknown")
	var hidden_color:=root.get_texture().get_image().get_pixelv(px)
	party.sight.fog.set_shader_parameter("memory_map",trail.texture)
	print("Remembered ",old_color," unknown ",hidden_color)
	check(old_color.r>hidden_color.r+.055,"old trail distinguishable")
	Engine.time_scale=2.
	await key(KEY_TAB)
	await key(KEY_TAB)
	check(trail.known(pos) and not march.paused,"lab preserves memory")
	var error:String=march.issue(party.ids(),pos,false)
	check(error.is_empty(),"remembered route home")
	await finish()
	await snap("return")
	check(party.actors.any(func(a): return a.position.distance_to(start)<.5),"returned to camp")
	check(terrain_errors==0,"all feet grounded")
	check(collisions==0,"separation")
	check(eye_error<1.,"moving sight tracks feet")
	print("Frames ",steps," probes ",samples," terrain errors ",terrain_errors," collisions ",collisions," min gap ",least," eye lag ",eye_error," max dt ",max_frame," explored ",start_known," -> ",trail.explored)
	print("MARCH failures=",failures)
	quit(int(failures>0))
