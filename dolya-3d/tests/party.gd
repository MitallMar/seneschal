extends SceneTree
var scene
var out:String
var failures:=0

func _initialize():
	run.call_deferred()

func check(ok:bool,label:String):
	if not ok:
		print("FAIL ",label)
		failures+=1

func snap(label:String):
	for i in 3: await process_frame
	await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_png(out+"/"+label+".png")==OK,label)

func key(code:Key):
	for down in [true,false]:
		var e:=InputEventKey.new()
		e.pressed=down
		e.keycode=code
		e.physical_keycode=code
		Input.parse_input_event(e)
		await process_frame

func drag(dx:float,dy:float):
	var e:=InputEventMouseMotion.new()
	e.button_mask=MOUSE_BUTTON_MASK_RIGHT
	e.relative=root.get_final_transform().basis_xform(Vector2(dx,dy))
	Input.parse_input_event(e)
	await process_frame

func zoom(button:MouseButton):
	for i in 18:
		var e:=InputEventMouseButton.new()
		e.position=root.get_visible_rect().size*.5
		e.button_index=button
		e.pressed=true
		Input.parse_input_event(e)
	await process_frame

func run():
	out=OS.get_cmdline_user_args()[0]
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	await snap("start")
	check(scene.trial and scene.party.actors.size()==3,"start")
	for actor in scene.party.actors:
		var pos:Vector3=actor.position
		var cell:=Vector2i(pos.x/2.5,pos.z/2.5)
		check(scene.world.shore.reserved.has(cell),"on route "+str(cell))
	await key(KEY_F1)
	await drag(0,600)
	await zoom(MOUSE_BUTTON_WHEEL_DOWN)
	check(scene.tilt==65 and scene.span==36,"upper limits")
	await drag(0,-600)
	await zoom(MOUSE_BUTTON_WHEEL_UP)
	check(scene.tilt==25 and scene.span==6,"lower limits")
	await key(KEY_F)
	var initial:Transform3D=scene.camera.transform
	for i in 72:
		await drag(-5/.3,0)
		await RenderingServer.frame_post_draw
		var mask:Image=scene.party.viewport.get_texture().get_image()
		check(mask.get_size()==root.size,"mask size")
		for actor in scene.party.actors:
			var pt:Vector2=scene.camera.unproject_position(actor.position+Vector3.UP)
			var px:=Vector2i(pt*Vector2(root.size)/root.get_visible_rect().size)
			check(mask.get_pixelv(px).b>.5,"torso %d %s"%[i,actor.name])
	print("Final angle ",scene.angle)
	check(scene.camera.position.distance_to(initial.origin)<.01,"full turn")
	await key(KEY_F)
	for a in [93,180,270]:
		scene.angle=a
		scene._pose()
		await snap(str(a))
		await key(KEY_C)
		check(not scene.party.screen.visible,"C off")
		await snap(str(a)+"_off")
		await key(KEY_C)
	await key(KEY_2)
	check(scene.party.chosen==1,"scout")
	await snap("scout")
	await key(KEY_3)
	check(scene.party.chosen==2,"mage")
	await key(KEY_TAB)
	check(not scene.trial and scene.selected==1 and not scene.party.visible,"lab")
	await key(KEY_TAB)
	check(scene.trial and scene.span==14 and scene.party.visible,"return")
	print("PARTY 72 angles failures=",failures)
	quit(int(failures>0))
