extends RefCounted

var ui
var tree: SceneTree
var failures := 0
var folder := "user://"

func check(value: bool,title: String) -> void:
	if not value:
		failures += 1
	print("OK " if value else "FAIL ",title)

func frames(n:=3) -> void:
	for i in n:
		await tree.process_frame

func mouse(at: Vector2,which: int,down: bool) -> void:
	var e := InputEventMouseButton.new()
	e.position = at
	e.global_position = at
	e.button_index = which
	e.pressed = down
	Input.parse_input_event(e)

func click(p: Vector2) -> void:
	mouse(p,MOUSE_BUTTON_LEFT,true)
	await frames(1)
	mouse(p,MOUSE_BUTTON_LEFT,false)
	await frames()

func tap(id: String) -> void:
	if not ui.hits.has(id):
		check(false,"no button "+id)
		return
	await click(ui.hits[id].get_center())

func press(key: Key) -> void:
	for state in [true,false]:
		var e := InputEventKey.new()
		e.keycode = key
		e.pressed = state
		Input.parse_input_event(e)
		await frames(2)

func capture(name: String) -> void:
	await RenderingServer.frame_post_draw
	check(tree.root.get_texture().get_image().save_png(folder.path_join(name+".png"))==OK,name)

func run(owner) -> void:
	ui = owner
	tree = ui.get_tree()
	if OS.has_feature("editor"):
		for arg in OS.get_cmdline_user_args():
			if arg.begins_with("--shots="):
				folder = arg.trim_prefix("--shots=")
	await frames(7)
	check(AudioServer.get_driver_name()=="Dummy","silent")
	check(ui.model != null and ui.model.info.seed==1847,"site")
	await capture("paths")
	await tap("p2")
	check(ui.option==2 and ui.chart.selected==2,"route selection")
	await tap("before")
	check(not ui.after and ui.model.lines.is_empty(),"closed")
	await capture("before")
	await press(KEY_SPACE)
	await tap("load")
	check(ui.heavy and not ui.reverse and ui.model.trip.profile=="cargo" and ui.model.trip.from=="A","cargo outward")
	await press(KEY_R)
	check(ui.reverse and ui.model.trip.from=="E" and ui.model.trip.profile=="cargo","cargo return")
	await press(KEY_G)
	check(not ui.heavy and ui.model.trip.profile=="light" and ui.model.trip.from=="E","light return")
	await tap("next")
	check(ui.model.trip.from=="F","leg")
	await tap("prev")
	await tap("cuts")
	await tap("other")
	check(not ui.chart.danger and not ui.chart.others,"overlays")
	await tap("cuts")
	await tap("other")
	var mid: Vector2 = ui.chart.get_global_rect().get_center()
	mouse(mid,MOUSE_BUTTON_WHEEL_UP,true)
	mouse(mid,MOUSE_BUTTON_WHEEL_UP,false)
	await frames()
	check(ui.chart.zoom>1,"wheel")
	mouse(mid,MOUSE_BUTTON_LEFT,true)
	await frames(1)
	var motion := InputEventMouseMotion.new()
	motion.position = mid+Vector2(50,40)
	motion.relative = Vector2(50,40)
	motion.button_mask = MOUSE_BUTTON_MASK_LEFT
	Input.parse_input_event(motion)
	await frames()
	mouse(motion.position,MOUSE_BUTTON_LEFT,false)
	await frames()
	check(ui.chart.offset.length()>30,"drag")
	await tap("fit")
	var p: Vector2 = ui.chart.position+ui.chart.screen(ui.model.pos(ui.model.info.sites[1].gate))
	await click(p)
	check(ui.inspected==1,"site pick")
	await tap("locate")
	check(ui.chart.zoom>1.0,"focus")
	await capture("detail")
	await tap("fit")
	check(ui.chart.zoom==1.0,"fit")
	await tap("layer")
	check(ui.model.info.seed==1901 and ui.model.trip.from=="first" and ui.heavy,"layer")
	await capture("layer")
	await tap("before")
	check(ui.model.lines.is_empty(),"bridge absent")
	await tap("load")
	check(ui.model.lines.size()>0,"light return before")
	await tap("site")
	await tap("help")
	check(ui.show_help,"help")
	await capture("help")
	await press(KEY_ESCAPE)
	ui.pressure.text = "101"
	await tap("generate")
	check(ui.job<0 and ui.message!="","invalid pressure")
	ui.pressure.text = "45"
	ui.seed_field.text = "1931"
	await tap("generate")
	var end := Time.get_ticks_msec()+30000
	while ui.job>=0 and Time.get_ticks_msec()<end:
		await frames(2)
	check(ui.model.info.seed==1931 and ui.model.info.pressure==45,"external process "+ui.output)
	await tap("reset")
	check(ui.model.info.seed==1847,"defaults")
	print("ROUTE05 failures=",failures)
	tree.quit(1 if failures>0 else 0)
