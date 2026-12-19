extends SceneTree
const World=preload("res://world.gd")
const L=preload("res://land.gd")
func _initialize():
	call_deferred("exercise")

func exercise():
	var l=L.new()
	var world=World.new()
	root.add_child(world)
	var t=Time.get_ticks_msec()
	world.setup(l)
	var people=[]
	for i in 6:people.append({"p":L.SITES[1],"hp":1,"lost":false})
	world.rock.update_eyes(people,true,0)
	world.decor.glimmer(L.SITES[1],true,0)
	var camera=world.view
	camera.centre=L.SITES[1]
	camera.sync()
	print("BUILD ",Time.get_ticks_msec()-t," ms, scree ",world.rock.chunks)
	var error=0.
	for p in L.SITES+L.POSTS[1]+[L.HOME]:
		error=maxf(error,p.distance_to(camera.ground(camera.screen(p))))
	print("RAY ERROR ",error)
	if DisplayServer.get_name()!="headless":
		for _i in 4:await RenderingServer.frame_post_draw
		var f=OS.get_cmdline_user_args()[0].path_join("terrain3d.png")
		print("frame ",root.get_texture().get_image().save_png(f))
	quit(1 if error>.06 else 0)
