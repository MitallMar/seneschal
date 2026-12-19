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

func settle() -> void:
	var deadline := Time.get_ticks_msec()+60000
	while ui.job>=0 and Time.get_ticks_msec()<deadline:
		await frames(3)
	check(ui.job<0 and ui.message=="","generator finished "+ui.message)
	await frames()

func run(owner) -> void:
	ui = owner
	tree = ui.get_tree()
	if OS.has_feature("editor"):
		for arg in OS.get_cmdline_user_args():
			if arg.begins_with("--shots="):
				folder = arg.trim_prefix("--shots=")
	await frames(7)
	check(AudioServer.get_driver_name()=="Dummy","silent")
	check(ui.model!=null and ui.model.info.seed==1901 and ui.depth==1,"first")
	if not ui.model:
		tree.quit(1)
		return
	await capture("upper")
	await tap("advance")
	check(ui.slot==1 and ui.model.index==0,"stable")
	await tap("p1")
	check(ui.model.option==1,"alternate")
	await press(KEY_R)
	check(ui.back and ui.model.trip.profile=="cargo" and ui.model.trip.from=="first","cargo")
	await tap("out")
	await tap("floor2")
	await tap("advance")
	check(ui.depth==2 and ui.model.index==0,"outpost stable")
	await tap("floor4")
	await click(ui.chart.position+ui.chart.boxes[4].get_center())
	check(ui.goal==3,"map pick")
	await tap("advance")
	check(ui.slot==1 and ui.model.index==0,"before")
	await press(KEY_SPACE)
	check(ui.depth==4 and ui.model.index==1 and ui.chart.history,"after")
	check(ui.model.breaks.size()==ui.model.trip.blocked and ui.model.trip.band==0,"breaks")
	await capture("camp")
	var e := InputEventKey.new()
	e.keycode = KEY_TAB
	e.pressed = true
	Input.parse_input_event(e)
	await frames()
	check(ui.chart.past and ui.model.index==1,"first map")
	await capture("first")
	var release := InputEventKey.new()
	release.keycode = KEY_TAB
	Input.parse_input_event(release)
	await frames()
	check(not ui.chart.past and ui.slot==2,"current map")
	await tap("change")
	await tap("fixed")
	check(ui.chart.anchors and ui.chart.changes,"overlays")
	await capture("rock")
	await tap("break")
	check(ui.chart.zoom>1,"break zoom")
	await capture("break")
	await tap("fit")
	await tap("next")
	await tap("next")
	await tap("door")
	check(ui.goal==0 and ui.chart.zoom>1 and ui.model.shift(1)>0,"stair zoom")
	await capture("stair")
	await press(KEY_HOME)
	check(ui.chart.zoom==1,"home")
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
	await tap("seed+")
	check(ui.seed_value==7 and ui.chart.zoom==1,"other seed")
	await tap("seed+")
	check(ui.seed_value==3262,"third seed")
	await tap("seed+")
	check(ui.seed_value==1901,"wrap")
	for d in [3,5,6,7,8,9]:
		await tap("floor%d"%d)
		await tap("advance")
		await tap("advance")
		await tap("advance")
		check(ui.model.info.depth==d and ui.model.index==2,"two changes on %d"%d)
	await tap("floor10")
	var seen := {}
	for i in 4:
		if i>0:
			await tap("advance")
			await settle()
		seen[ui.model.frame().stamp] = true
		check(ui.model.frame().epoch==i,"epoch %d"%i)
	check(seen.size()==4,"four plans")
	await capture("deep")
	await tap("earlier")
	check(ui.model.frame().epoch==2,"previous")
	await tap("advance")
	check(ui.job<0 and seen.has(ui.model.frame().stamp) and ui.model.frame().epoch==3,"cached")
	await press(KEY_0)
	check(ui.slot==0,"reset")
	ui.seed_field.text = "test"
	await tap("seed")
	check(ui.job<0 and ui.message!="","invalid seed")
	ui.seed_field.text = "1993"
	await tap("seed")
	await settle()
	check(ui.model.info.seed==1993 and ui.depth==10,"custom seed")
	await tap("help")
	check(ui.guide,"help")
	await capture("guide")
	await press(KEY_ESCAPE)
	check(not ui.guide,"escape")
	print("LAYER01 failures=",failures)
	tree.quit(1 if failures>0 else 0)
