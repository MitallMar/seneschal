extends Node3D
const Battle = preload("res://battle.gd")
const T = preload("res://trial.gd")
const Cave = preload("res://cavern.gd")
const PanelUI = preload("res://interface.gd")
var b
var cave
var ui
var timer = 0.0
var action = ""
var help = false
var log_open = false
var slow = false
var mouse = Vector2(-1,-1)
var shot = 0
var sound = preload("res://sounds.gd").new()
var previous = {}
var serial = 0

func _ready():
	add_child(sound)
	cave = Cave.new()
	add_child(cave)
	ui = PanelUI.new()
	ui.game = self
	var layer = CanvasLayer.new()
	add_child(layer)
	layer.add_child(ui)
	ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	reset(0)

func reset(level):
	b = Battle.new(level,b.veteran,b.rule,b.alarm) if b else Battle.new(level)
	timer = 0.0
	action = ""
	help = false
	log_open = false
	previous = {"orders":0,"alerts":0,"ore":false,"result":"","paused":true}
	serial=0
	cave.populate(b)
	ui.queue_redraw()

func _process(dt):
	if not b.paused and not help and not log_open:
		timer += minf(dt,.24)*(.5 if slow else 1.0)
		while timer>=b.DT and not b.paused:
			timer-=b.DT
			b.tick()
		cave.refresh(b)
	cues()
	ui.queue_redraw()

func cues():
	if b.result!=previous.result:
		sound.cue("victory" if b.result=="Образец доставлен" else "stop")
	elif b.stats.alerts>previous.alerts:
		sound.cue("roof" if b.overhead>0 else "alarm")
	elif b.obtained!=previous.ore:
		sound.cue("light")
	elif b.stats.orders>previous.orders:
		sound.cue("plan" if b.paused else "go")
	elif b.paused!=previous.paused:
		sound.cue("pause" if b.paused else "resume")
	previous = {"orders":b.stats.orders,"alerts":b.stats.alerts,"ore":b.obtained,"result":b.result,"paused":b.paused}
	for f in b.fx:
		if f.id>serial:
			serial=f.id
			sound.cue(f.style)

func hit_unit(pos,enemies):
	var best = 31.0
	var answer = -1
	for u in (b.foes if enemies else b.team):
		if enemies and not u.seen:
			continue
		var d = Cave.screen(u.p,.66 if u.hp>0 else .2).distance_to(pos)
		if d<best:
			answer = u.id
			best = d
	return answer

func at_vein(p):
	return Cave.screen(T.VEIN,.6).distance_to(p)<47 or Rect2(Cave.screen(T.VEIN)-Vector2(70,115),Vector2(140,32)).has_point(p)

func at_exit(p):
	return Rect2(Cave.screen(T.HOME)-Vector2(70,158),Vector2(140,35)).has_point(p)

func click(p,append,right):
	var btn = ui.button_at(p)
	if help or log_open:
		help=false
		log_open=false
		return
	if btn!="":
		command(btn,append)
		return
	if b.result!="":
		return
	var e = hit_unit(p,true)
	var ally = hit_unit(p,false)
	if action in ["pin","storm"]:
		if e>=3 and b.order(action,Vector2.ZERO,e,append):
			action = ""
		else:
			b.log_line("Нужна видимая цель. ПКМ отменяет выбор.","hint")
	elif action=="aid":
		if ally>=0 and b.order("aid",Vector2.ZERO,ally,append):
			action = ""
		else:
			b.log_line("Укажите упавшего искателя.","hint")
	elif e>=3 and (right or ally<0 or Cave.screen(b.units[e].p,.7).distance_to(p)<Cave.screen(b.units[ally].p,.7).distance_to(p)):
		b.order("attack",Vector2.ZERO,e,append)
	elif ally>=0 and not right:
		if b.team[ally].hp==0:
			b.order("aid",Vector2.ZERO,ally,append)
		else:
			b.selected = ally
	elif at_vein(p) and not b.obtained:
		b.order("mine",Vector2.ZERO,-1,append)
	elif at_exit(p):
		b.order("back",Vector2.ZERO,-1,append)
	elif p.x>250 and p.y>=80 and p.y<645:
		b.order("go",Cave.point(p),-1,append)

func command(k,append=false):
	if k=="mute":
		sound.toggle()
		return
	if k=="help":
		help = not help
		log_open=false
		return
	if k=="log":
		log_open = not log_open
		help=false
		return
	if k=="escape":
		action=""
		help=false
		log_open=false
		return
	if help or log_open:
		return
	if k.begins_with("level"):
		reset(k.right(1).to_int())
		return
	if k=="reset":
		reset(b.scenario)
		return
	if b.result!="":
		return
	match k:
		"pause":
			if not b.paused:
				b.stats.manual+=1
			b.paused=not b.paused
		"slow": slow=not slow
		"team","0","1","2":
			var id = -1 if k=="team" else k.to_int()
			if id>=0 and b.team[id].hp==0:
				b.order("aid",Vector2.ZERO,id,append)
			else:
				b.selected=id
			action=""
		"train":
			b.veteran=not b.veteran
			b.log_line("Опыт меняет реакцию. Характеристики те же.","hint")
		"alarm": b.alarm=(b.alarm+1)%3
		"rule": b.rule=(b.rule+1)%3
		"pin","storm","aid":
			if k=="aid" and b.team.all(b.active):
				b.log_line("Все на ногах. Повязка пока не нужна.","hint")
			elif k=="aid" and b.team.filter(func(u):return u.hp==0).size()==1:
				b.order("aid",Vector2.ZERO,b.team.filter(func(u):return u.hp==0)[0].id,append)
				action=""
			else:
				action = "" if action==k else k
		"back","shield","guard","stop","mine":
			b.order(k,Vector2.ZERO,-1,append and k!="stop")
			action=""

func _input(e):
	if e is InputEventMouse:
		mouse=e.position
	if e is InputEventMouseButton and e.pressed:
		if e.button_index==MOUSE_BUTTON_RIGHT and action!="":
			action=""
		elif e.button_index in [MOUSE_BUTTON_LEFT,MOUSE_BUTTON_RIGHT]:
			click(e.position,e.shift_pressed,e.button_index==MOUSE_BUTTON_RIGHT)
	if e is InputEventKey and e.pressed and not e.echo:
		var key = e.physical_keycode if e.physical_keycode else e.keycode
		var keys = {KEY_SPACE:"pause",KEY_TAB:"slow",KEY_0:"team",KEY_1:"0",KEY_2:"1",KEY_3:"2",KEY_Q:"shield",KEY_W:"pin",KEY_E:"storm",KEY_D:"guard",KEY_H:"aid",KEY_X:"stop",KEY_R:"back",KEY_ESCAPE:"escape",KEY_F1:"help",KEY_F2:"level0",KEY_F3:"level1",KEY_F4:"level2",KEY_F5:"reset",KEY_V:"train",KEY_T:"rule",KEY_P:"alarm",KEY_J:"log",KEY_M:"mute",KEY_G:"mine"}
		if key==KEY_F9:
			capture()
		elif keys.has(key) and not e.alt_pressed:
			command(keys[key],e.shift_pressed)

func capture():
	await RenderingServer.frame_post_draw
	shot+=1
	var dir = "user://"
	if not OS.has_feature("editor") and "--frames" in OS.get_cmdline_user_args():
		dir=OS.get_executable_path().get_base_dir()+"/"
	var f = dir+"combat-%dx%d-%02d.png"%[get_window().size.x,get_window().size.y,shot]
	var err = get_viewport().get_texture().get_image().save_png(f)
	print("Снимок ",err," ",f," ",b.clock," ",b.result," ",b.stats," ",b.units.map(func(u):return [u.hp,u.q.size()]))
