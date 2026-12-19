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
	# Inject in window pixels, including the stretch used by smaller windows.
	e.position = tree.root.get_final_transform()*at
	e.global_position = e.position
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
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shots="):
			folder = arg.trim_prefix("--shots=").path_join("captures")
			if not folder.is_absolute_path() or DirAccess.make_dir_absolute(folder)!=OK:
				push_error("Choose a test folder with no captures subdirectory")
				tree.quit(1)
				return
	await frames(7)
	check(AudioServer.get_driver_name()=="Dummy","silent")
	check(ui.model!=null and ui.model.info.seed==1901 and ui.depth==6,"transition")
	if not ui.model:
		tree.quit(1)
		return
	check(ui.model.frame().epoch==180 and ui.slot==180 and ui.goal==1,"half year")
	check(ui.model.retained()==2 and ui.model.pair_band(ui.goal)==0,"two of five")
	check(absf(ui.model.steps_pct()-94.25)<.02 and ui.model.breaks.size()==ui.model.trip.blocked,"broken road, intact stretches")
	await capture("six")
	await tap("date1")
	check(ui.slot==30 and ui.model.retained()==5,"month")
	await tap("date0")
	check(ui.slot==0,"start")
	await press(KEY_SPACE)
	await press(KEY_SPACE)
	check(ui.slot==180,"two jumps")
	var e := InputEventKey.new()
	e.keycode = KEY_TAB
	e.pressed = true
	Input.parse_input_event(e)
	await frames()
	check(ui.chart.past and ui.model.index==2,"first map")
	await capture("first")
	var release := InputEventKey.new()
	release.keycode = KEY_TAB
	Input.parse_input_event(release)
	await frames()
	check(not ui.chart.past and ui.slot==180,"current map")
	await tap("change")
	await tap("fixed")
	check(ui.chart.anchors and ui.chart.changes,"overlays")
	await capture("rock")
	await tap("break")
	check(ui.chart.zoom>1,"break zoom")
	await capture("break")
	await tap("fit")
	await click(ui.chart.position+ui.chart.boxes[1].get_center())
	check(ui.goal==0,"map pick")
	await tap("local")
	check(ui.model.local and ui.model.trip.band==20 and ui.model.path.seconds>=ui.model.trip.paths[0].seconds,"constrained route")
	await press(KEY_R)
	check(ui.back and ui.model.local and ui.model.trip.profile=="cargo","cargo")
	await tap("door")
	check(ui.chart.zoom>1 and ui.model.shift(1)>0,"stair zoom")
	await capture("stair")
	await press(KEY_HOME)
	check(ui.chart.zoom==1,"home")
	await tap("date3")
	check(ui.slot==360 and ui.model.frame().epoch==360,"year")
	await tap("p1")
	check(ui.model.option==1 and not ui.model.local,"alternate")
	await tap("out")
	var mid: Vector2 = ui.chart.get_global_rect().get_center()
	mouse(mid,MOUSE_BUTTON_WHEEL_UP,true)
	mouse(mid,MOUSE_BUTTON_WHEEL_UP,false)
	await frames()
	check(ui.chart.zoom>1,"wheel")
	mouse(mid,MOUSE_BUTTON_LEFT,true)
	await frames(1)
	var motion := InputEventMouseMotion.new()
	var end := mid+Vector2(50,40)
	motion.position = tree.root.get_final_transform()*end
	motion.relative = tree.root.get_final_transform().basis_xform(Vector2(50,40))
	motion.button_mask = MOUSE_BUTTON_MASK_LEFT
	Input.parse_input_event(motion)
	await frames()
	mouse(end,MOUSE_BUTTON_LEFT,false)
	await frames()
	check(ui.chart.offset.length()>30,"drag")
	await tap("seed+")
	check(ui.seed_value==7 and ui.chart.zoom==1 and ui.slot==360,"other seed")
	await tap("floor9")
	await tap("date1")
	check(ui.model.trip.band==20 and absf(ui.model.path.seconds-297.66)<.02,"fastest to stair")
	await press(KEY_L)
	check(ui.model.local and absf(ui.model.path.seconds-340.55)<.02,"different nearby route")
	await capture("near")
	await press(KEY_R)
	check(ui.model.local and absf(ui.model.path.seconds-470.15)<.02,"different nearby return")
	await press(KEY_R)
	await tap("date3")
	await tap("seed+")
	check(ui.seed_value==3262,"third seed")
	await tap("seed+")
	check(ui.seed_value==1901,"wrap")
	for d in [1,2,3,4,5,7,8,9]:
		await tap("floor%d"%d)
		check(ui.model.info.depth==d and ui.slot==360 and ui.model.frame().epoch==(0 if d<=2 else 360),"same year on %d"%d)
		if d==1:
			await capture("upper")
	await tap("floor10")
	check(ui.slot==0 and ui.model.retained()==3,"separate clock")
	await tap("date2")
	check(ui.slot==6 and ui.model.frame().epoch==6,"seventh trip")
	await tap("date3")
	check(ui.slot==12 and ui.model.frame().epoch==12,"thirteenth trip")
	await capture("deep")
	await tap("later")
	await settle()
	check(ui.model.frame().epoch==13,"another trip")
	var stamp: String = ui.model.frame().stamp
	await tap("earlier")
	check(ui.model.frame().epoch==12,"previous")
	await tap("later")
	check(ui.job<0 and ui.model.frame().stamp==stamp,"cached")
	await press(KEY_0)
	check(ui.slot==0,"reset")
	await press(KEY_F2)
	check(ui.overview and ui.study.valid,"annual study")
	await capture("study")
	await tap("metric1")
	await tap("metric2")
	await tap("metric3")
	check(ui.study.metric==3,"steps")
	await capture("steps")
	if not ui.study.timeline.is_empty():
		await tap("metric4")
		check(ui.study.metric==4 and ui.hits.has("month_6_6"),"monthly table")
		await capture("months")
		await tap("month_6_6")
		check(not ui.overview and ui.depth==6 and ui.slot==180,"open month on the map")
		await tap("overview")
		await tap("metric0")
	await tap("age_10_3")
	check(ui.depth==10 and ui.slot==12,"jump to trip")
	await tap("overview")
	await tap("age_6_1")
	check(not ui.overview and ui.depth==6 and ui.slot==30,"jump from study")
	await press(KEY_PAGEDOWN)
	await settle()
	check(ui.depth==6 and ui.slot==31 and ui.model.frame().day==31,"single day")
	await press(KEY_PAGEUP)
	check(ui.slot==30 and ui.model.index==1,"return from generated day")
	await tap("floor10")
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
	print("LAYER02 failures=",failures)
	tree.quit(1 if failures>0 else 0)
