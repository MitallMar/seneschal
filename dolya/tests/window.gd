extends SceneTree
## Exercise the same physical mouse -> viewport -> camera conversion as the game.
## Run with a graphics-capable Godot, without --headless or the editor plugin.
var scene
var failures:=0
var checks:=0
var output:=""

func _initialize() -> void:
	call_deferred("exercise")

func expect(condition:bool,label:String) -> void:
	checks+=1
	if not condition:
		failures+=1
		print("FAIL ",root.size," ",label)

func wait(n:int=3) -> void:
	for i in n:await process_frame

func send_key(k:Key) -> void:
	for pressed in [true,false]:
		var ev:=InputEventKey.new()
		ev.keycode=k
		ev.physical_keycode=k
		ev.pressed=pressed
		Input.parse_input_event(ev)
		await wait(2)

func click(p:Vector2,button:=MOUSE_BUTTON_LEFT,shift:=false) -> void:
	var pixel:Vector2=root.get_final_transform()*p
	for down in [true,false]:
		var e:=InputEventMouseButton.new()
		e.button_index=button
		e.position=pixel
		e.global_position=pixel
		e.pressed=down
		e.shift_pressed=shift
		Input.parse_input_event(e)
		await wait(2)

func save(label:String) -> void:
	if output.is_empty():return
	await RenderingServer.frame_post_draw
	var img:=root.get_texture().get_image()
	var file:=output.path_join("%s_%s.png" % [root.size.x,label])
	expect(img.save_png(file)==OK,"save "+label)
	print("Shot ",file," ",img.get_size())

func exercise() -> void:
	if DisplayServer.get_name()=="headless":
		print("A visible rendering driver is required")
		quit(2)
		return
	var args:=OS.get_cmdline_user_args()
	if args.size():output=args[0]
	scene=load("res://hall.tscn").instantiate()
	root.add_child(scene)
	current_scene=scene
	scene.sound.quiet=true
	await wait(12)
	for dims in [Vector2i(1280,720),Vector2i(1024,768),Vector2i(1680,720),Vector2i(1600,900)]:
		root.size=dims
		await wait(8)
		await send_key(KEY_R)
		var view:=root.get_visible_rect()
		expect(root.size==dims,"window size")
		expect(scene.hud.size==view.size,"canvas follows screen")
		expect(scene.selection==[0,1,2],"initial selection")
		for r in [scene.hud.cards[0],scene.hud.cards[2],scene.hud.info,scene.hud.audio,scene.hud.party,scene.hud.pause]:
			expect(view.encloses(r),"HUD in frame")
		await click(scene.hud.info.get_center())
		expect(scene.help and scene.paused,"click F1")
		if dims.x==1024:await save("help")
		await send_key(KEY_ESCAPE)
		expect(not scene.help and not scene.paused,"close help")
		await click(scene.hud.pause.get_center())
		expect(scene.paused,"click pause")
		var before:int=scene.steps
		for i in 3:
			await click(scene.screen(scene.squad[i].pos,1.3))
			expect(scene.selection==[i],"click actor %s" % i)
		for i in 2:
			await click(scene.hud.cards[i].get_center())
			expect(scene.selection==[i],"click portrait %s" % i)
			var q:Vector2=scene.screen(scene.trail.point(scene.plan.beacons[i]),1.2)
			expect(view.has_point(q) and not scene.hud.covers(q),"beacon visible")
			await click(q,MOUSE_BUTTON_RIGHT if i==0 else MOUSE_BUTTON_LEFT)
			expect(scene.squad[i].goals.size()==1,"move to beacon")
		await send_key(KEY_3)
		await click(scene.screen(Vector2(3.57,4.4)),MOUSE_BUTTON_RIGHT)
		await click(scene.screen(Vector2(-3.1,-4.65)),MOUSE_BUTTON_RIGHT,true)
		expect(scene.squad[2].goals.size()==2,"queued Shift route")
		await click(scene.hud.party.get_center())
		expect(scene.selection==[0,1,2],"click all")
		expect(scene.steps==before,"no motion while planning")
		if dims.x!=1280:await save("orders")
		await send_key(KEY_SPACE)
		expect(not scene.paused and scene.steps>before,"resume")
		await send_key(KEY_R)
		expect(scene.squad[2].goals.is_empty() and not scene.won,"reset orders")
		await click(scene.hud.audio.get_center())
		expect(not scene.sound.quiet,"sound on")
		await click(scene.hud.audio.get_center())
		expect(scene.sound.quiet,"sound off")
		await click(scene.screen(scene.squad[0].pos,1.1),MOUSE_BUTTON_WHEEL_UP)
		await wait(8)
		expect(scene.zoom<scene.ZOOM,"zoom in")
		await send_key(KEY_HOME)
		expect(scene.zoom_goal==scene.ZOOM,"home")
		print("WINDOW ",root.size," checks=",checks," failures=",failures)
	print("WINDOW_RESULT checks=",checks," failures=",failures)
	quit(1 if failures>0 else 0)

