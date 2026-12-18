extends Node
## Invoked only by the debug binary with -- --verify. No file writes in release.
var game
var failures:=0
var checks:=0

func capture(file:String) -> void:
	for i in 12:await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img:=get_viewport().get_texture().get_image()
	print("Snapshot ",file," ",img.get_size()," ",img.save_png(file))

func run(g) -> void:
	game=g
	var args:=OS.get_cmdline_user_args()
	await get_tree().process_frame
	if args.size()>1 and args[1].ends_with(".png"):
		var mode:=args[2] if args.size()>2 else ""
		if mode=="near":
			g.zoom=7.95
			g.zoom_goal=g.zoom
			g.focus=g.avg()
			g.update_camera()
		if mode=="plan":
			g.pause_game()
			g.choose([0])
			g.order(Vector2(-9,-2.62),false)
			g.choose([1])
			g.order(Vector2(9.27,2.4),false)
			g.choose([2])
			g.order(Vector2(3.35,4.14),false)
			g.order(Vector2(-2.87,-4.16),true)
			g.choose(g.ALL)
		if mode=="help":g.toggle_help()
		if mode=="done":
			g.flags=[true,true]
			g.stage.open=1
			for i in 3:g.squad[i].reset(g.finish+Vector2((i-1)*1.6,abs(i-1)))
			g.won=true
		await capture(args[1])
		get_tree().quit()
		return
	await verify()
	get_tree().quit(1 if failures>0 else 0)

func expect(ok:bool,what:String) -> void:
	checks+=1
	if not ok:
		failures+=1
		if failures<=15:print("FAIL ",what)
	elif checks<30:print("PASS ",what)

func key(k:Key,shift:=false) -> void:
	var ev:=InputEventKey.new()
	ev.keycode=k
	ev.shift_pressed=shift
	ev.pressed=true
	get_viewport().push_input(ev,true)
	ev.pressed=false
	get_viewport().push_input(ev,true)

func mouse(p:Vector2,btn:=MOUSE_BUTTON_LEFT,shift:=false,release:=Vector2.INF) -> void:
	var ev:=InputEventMouseButton.new()
	ev.button_index=btn
	ev.position=p
	ev.shift_pressed=shift
	ev.pressed=true
	get_viewport().push_input(ev,true)
	ev.pressed=false
	if release!=Vector2.INF:ev.position=release
	get_viewport().push_input(ev,true)

func still() -> bool:
	for a in game.squad:
		if not a.route.is_empty():return false
	return true

var unsafe:=0
var first_problem:=""
var minimum_gap:=INF
var overlapping:=0
var crossed:=[0,0,0]
var bridge_steps:=0
var steps_tested:=0
func inspect() -> void:
	steps_tested+=1
	var party:Array=game.squad
	for a in party:
		if not game.trail.clear(a.pos,.204):
			if unsafe==0:first_problem="%s %s" % [a.name,a.pos]
			unsafe+=1
		if game.trail.bridge(a.pos) and a.pos.length()<2.4:
			bridge_steps+=1
			crossed[a.index]+=1
		for b in party:
			if a.index>=b.index:continue
			var gap:float=a.position.distance_to(b.position)
			minimum_gap=minf(minimum_gap,gap)
			if gap<.47:
				if overlapping<5 or gap<minimum_gap+.0001 and gap<.15 and overlapping<48:print("  CLOSE ",steps_tested, " ",a.index," @",a.pos," next ",a.route.slice(0,2)," / ",b.index," @",b.pos," next ",b.route.slice(0,2))
				overlapping+=1

func advance(n:int,until_stop:=false) -> void:
	for i in n:
		game._physics_process(1./60)
		inspect()
		if until_stop and still():break

func verify() -> void:
	var g=game
	g.set_physics_process(false)
	g.set_process(false)
	g.sound.quiet=true
	g.reset()
	var a=g.squad[0]
	var b=g.squad[1]
	var c=g.squad[2]
	expect(g.selection==[0,1,2],"all selected on launch")
	for actor in g.squad:
		var s:Vector2=g.screen(actor.pos,1.3)
		mouse(s)
		expect(g.selection==[actor.index],"click "+str(actor.name))
	mouse(g.hud.cards[1].get_center())
	expect(g.selection==[1],"portrait")
	key(KEY_3,true)
	expect(g.selection==[1,2],"shift-add")
	mouse(g.screen(Vector2(-9,2)),MOUSE_BUTTON_LEFT,false,g.screen(Vector2(-5.3,6.6)))
	expect(g.selection==[0,2],"drag selection, got "+str(g.selection))
	key(KEY_TAB)
	expect(g.selection==[0,1,2],"select everyone")
	key(KEY_SPACE)
	var t:float=g.stage.clock
	var state:Array=[a.pos,b.pos,c.pos,a.phase,b.phase,c.phase,g.steps,a.coat.position]
	key(KEY_1)
	mouse(g.screen(Vector2(-10.2,-2.9),1.6))
	key(KEY_2)
	mouse(g.screen(Vector2(10.65,2.15),1.6),MOUSE_BUTTON_RIGHT)
	key(KEY_3)
	mouse(g.screen(Vector2(3.57,4.55)),MOUSE_BUTTON_RIGHT)
	mouse(g.screen(Vector2(-2.78,-4.29)),MOUSE_BUTTON_RIGHT,true)
	expect(a.goals.size()==1 and b.goals.size()==1 and c.goals.size()==2,"individual orders and waypoint")
	advance(270)
	expect(g.paused and t==g.stage.clock and [a.pos,b.pos,c.pos,a.phase,b.phase,c.phase,g.steps,a.coat.position]==state,"frozen time, motion, idle, clock")
	key(KEY_F1)
	expect(g.help and g.paused,"F1 opens help")
	key(KEY_ESCAPE)
	expect(not g.help and g.paused,"return from help to pause")
	mouse(g.hud.pause.get_center())
	advance(720,true)
	expect(still() and a.commands_done==1 and b.commands_done==1 and c.commands_done==2,"three orders executed, including second waypoint")
	expect(g.flags==[true,true],"both lights active")
	expect(bridge_steps>0,"mage used bridge")
	mouse(g.hud.party.get_center())
	mouse(g.screen(g.finish))
	advance(660,true)
	advance(50)
	expect(g.won,"party reached exit")
	key(KEY_R)
	expect(not g.paused and not g.won and g.flags==[false,false] and still(),"restart")
	key(KEY_1)
	var before:Array=[b.pos,c.pos]
	mouse(g.screen(Vector2(1.0,6.0)),MOUSE_BUTTON_RIGHT)
	advance(14)
	expect(b.pos==before[0] and c.pos==before[1] and a.step_distance>0,"solo movement")
	key(KEY_SPACE)
	var pos:Vector2=a.pos
	advance(71)
	expect(a.pos==pos and not a.route.is_empty(),"pause mid-walk")
	key(KEY_X)
	key(KEY_SPACE)
	advance(33)
	expect(still() and a.pos==pos,"cancel on pause")
	g.reset()
	key(KEY_2)
	for i in 9:g.order(Vector2(-i*.5,6.0),true)
	expect(b.goals.size()==8,"queue bound")
	key(KEY_X)
	var last:Vector2=Vector2(3.139,4.14)
	expect(not g.order(Vector2(-26,12),false),"out-of-bounds click rejected")
	g.reset()
	var bridge_before:=crossed.duplicate()
	for dest in [Vector2(4,4.34),Vector2(-3.33,-4.74),Vector2(4.37,5.02)]:
		expect(g.order(dest,false),"group route %s" % dest)
		advance(520,true)
		expect(still(),"group reached %s" % dest)
	for i in 3:
		expect(crossed[i]-bridge_before[i]>108,"bridge samples for %s = %s" % [i,crossed[i]-bridge_before[i]])
	expect(unsafe==0,"basic routes avoid blocked terrain "+first_problem)
	print("FIXED steps=",steps_tested," overlap=",overlapping," closest=",minimum_gap," bridge=",bridge_steps," unsafe=",unsafe)
	var rng:=RandomNumberGenerator.new()
	rng.seed=1804
	var n:=64
	var args:=OS.get_cmdline_user_args()
	if args.has("--stress"):n=384
	for j in n:
		var raw:=Vector2(rng.randf_range(-15,15),rng.randf_range(-9,9))
		var dst:Vector2=g.trail.world(g.trail.nearest(raw))
		g.choose([j%3] if j%4==0 else g.ALL,false)
		expect(g.order(dst,false),"route rejected "+str(dst))
		advance(920,true)
		expect(still(),"unfinished route "+str(dst))
		if not still():
			if failures<4:
				for unit in g.squad:print("  stuck ",unit.index," at ",unit.pos," next ",unit.route.slice(0,2)," target ",unit.goals," held ",g.held[unit.index])
			g.stop_selected()
	expect(unsafe==0,"stress routes avoid blocked terrain "+first_problem)
	print("STRESS steps=",steps_tested," overlap=",overlapping," closest=",minimum_gap," bridge=",bridge_steps," unsafe=",unsafe)
	print("RESULT checks=",checks," failures=",failures)

