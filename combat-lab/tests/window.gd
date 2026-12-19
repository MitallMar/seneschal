extends SceneTree
var game
var out
var failures = 0

func _initialize():
	call_deferred("run")

func check(ok,label):
	if not ok:
		failures+=1
	print("OK " if ok else "FAIL ",label)

func key(k,shift=false):
	for down in [true,false]:
		var ev = InputEventKey.new()
		ev.pressed = down
		ev.keycode = k
		ev.physical_keycode = k
		ev.shift_pressed = shift
		Input.parse_input_event(ev)
	await process_frame
	await process_frame

func click(pos,shift=false):
	var v = root.get_final_transform()*pos
	for down in [true,false]:
		var ev = InputEventMouseButton.new()
		ev.pressed = down
		ev.position=v
		ev.button_index = MOUSE_BUTTON_LEFT
		ev.shift_pressed = shift
		Input.parse_input_event(ev)
	await process_frame
	await process_frame

func shot(name):
	await process_frame
	await RenderingServer.frame_post_draw
	var img = root.get_texture().get_image()
	check(img.save_png(out+"/"+name+".png")==OK,name+" "+str(img.get_size()))

func run():
	out=OS.get_cmdline_user_args()[0]
	game=load("res://hall.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	await shot("start")
	await key(KEY_F1)
	await shot("rules")
	await key(KEY_ESCAPE)
	await click(Vector2(100,299))
	check(game.b.selected==1,"card")
	await key(KEY_0)
	await click(Vector2(1286,347))
	check(game.b.team.all(func(u):return u.q.size()==1),"order")
	await key(KEY_SPACE)
	for i in 480:
		await process_frame
		if game.b.paused:break
	check(game.b.paused and game.b.contact,"contact")
	await shot("contact")
	await key(KEY_X)
	await key(KEY_Q)
	await key(KEY_E)
	await shot("spell")
	await click(Vector2(839,322))
	await key(KEY_SPACE)
	await create_timer(.27).timeout
	await shot("storm")
	await key(KEY_F4)
	await key(KEY_H)
	check(game.b.team[0].q.size()==1,"help")
	await key(KEY_SPACE)
	await create_timer(3.55).timeout
	check(game.b.team[1].hp>0,"rescued")
	await key(KEY_F2)
	check(game.b.scenario==0 and game.b.team[1].hp==89 and game.cave.bodies.size()==6,"reset")
	await click(Vector2(594,560))
	await click(Vector2(1119,560),true)
	await key(KEY_G,true)
	await click(Vector2(1119,560),true)
	await click(Vector2(594,560),true)
	await key(KEY_R,true)
	check(game.b.team.all(func(u):return u.q.size()==6),"queued by Shift, including return")
	await shot("route")
	await key(KEY_SPACE)
	await create_timer(.48).timeout
	await key(KEY_SPACE)
	var time=game.b.clock
	await create_timer(.2).timeout
	check(time>0 and time==game.b.clock and game.b.team.all(func(u):return u.q.size()==6),"manual pause freezes all orders")
	await key(KEY_SPACE)
	for i in 1450:
		await process_frame
		if game.b.result!="" or game.b.paused:break
	check(game.b.result=="Образец доставлен" and not game.b.contact,"no combat, complete extraction")
	await shot("quiet")
	await click(Vector2(508,510))
	check(game.b.paused and not game.b.obtained and game.b.clock==0,"retry button")
	# Leave the audio server enough frames to release the end-of-trip cue.
	await create_timer(2.4).timeout
	game.queue_free()
	await process_frame
	await process_frame
	print("FAILURES=",failures)
	quit(1 if failures>0 else 0)
