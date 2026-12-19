extends SceneTree
var scene
var out:String
var failed:=0

func _initialize():
	run.call_deferred()

func check(ok:bool,label:String):
	if not ok:
		failed+=1
		print("FAIL ",label)

func snap(label:String):
	for i in 4: await process_frame
	await RenderingServer.frame_post_draw
	var img:=root.get_texture().get_image()
	check(img.save_png(out+"/"+label+".png")==OK,label)

func key(code:Key):
	for down in [true,false]:
		var e:=InputEventKey.new()
		e.physical_keycode=code
		e.keycode=code
		e.pressed=down
		Input.parse_input_event(e)
		await process_frame

func pair(label:String):
	var pose:Transform3D=scene.camera.transform
	var span:float=scene.camera.size
	await snap(label)
	await key(KEY_V)
	check(not scene.world.shore.visible and not scene.world.get_node("Lake").material_override.get_shader_parameter("show_shore"),"hide "+label)
	await snap(label+"_before")
	await key(KEY_V)
	check(scene.world.shore.visible and scene.camera.transform==pose and scene.camera.size==span,"restore "+label)

func run():
	out=OS.get_cmdline_user_args()[0]
	scene=load("res://cavern.tscn").instantiate()
	root.add_child(scene)
	scene.set_trial(false)
	for i in 6: await process_frame
	await key(KEY_F1)
	check(not scene.hud.visible,"no UI")
	await key(KEY_7)
	check(scene.selected==6,"hall view")
	await pair("hall")
	await key(KEY_2)
	await pair("lake")
	await key(KEY_5)
	check(scene.selected==4,"shore view")
	await pair("bank")
	await key(KEY_6)
	check(scene.selected==5,"trail view")
	await pair("trail")
	await key(KEY_R)
	check(scene.world.lines.visible,"route")
	scene.focus=Vector3(262.5,2,150)
	scene.tilt=85
	scene.angle=0
	scene.span=108
	scene._pose()
	await snap("route")
	await key(KEY_R)
	for params in [["east",420,5,134,-60,32,49],["reverse",267,5,161,-26,45,65],["detail",300,9,147,143,26,13]]:
		scene.focus=Vector3(params[1],params[2],params[3])
		scene.angle=params[4]
		scene.tilt=params[5]
		scene.span=params[6]
		scene._pose()
		await snap(params[0])
	# Isolate the same imported surface for a turntable contact sheet.
	scene.world.visible=false
	scene.focus=Vector3(0,4,0)
	scene.angle=0
	scene.tilt=17
	scene.span=17.4
	scene._pose()
	for i in 3:
		var rock:=MeshInstance3D.new()
		rock.mesh=scene.world.shore.meshes[i]
		rock.position.x=(i-1)*9
		rock.rotation_degrees.y=[-24,88,201][i]
		scene.add_child(rock)
	await snap("profiles")
	print("SHOTS failures=",failed)
	quit(int(failed>0))
