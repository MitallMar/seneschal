extends Node3D
const Field=preload("res://field.gd")
const Terrain=preload("res://terrain.gd")
const Party=preload("res://party/party.gd")
var party:Party
var finds
var low_rock:=true

func set_rock_height(low:bool):
	low_rock=low
	var mat=world.get_node("Relief").material_override
	mat.set_shader_parameter("rise",18. if trial and not low else 0.)
	mat.set_shader_parameter("cutaway",trial and low)
	var scale_y:=.33 if trial and low else 1.
	world.shore.scale.y=scale_y
	if trial and party: party.sight.trail.resize_picker(world,trial and low)

var trial:=false
var styles:=HBoxContainer.new()
const STYLES=["Cavern08","Склоны","Осыпи","Карнизы","По зонам"]
const LAKE=["Обзор","Озеро","Обрыв","Разлом","Берег","Тропа","Зал","Мыс","Снизу"]
const HALLS=["Обзор","Старт","Узел","Тупик","Зал","Ход","Осыпь","Склон","Карниз"]
# X, Z, camera span, azimuth, elevation.
const VIEWS=[[234,224,142,18,57],[304,301,88,-32,56],[171,104,75,21,52],
	[421,101,77,-8,47],[229,212,87,26,54],[111,128,39,9,30],[259,171,47,-24,36],[438,84,41,12,24]]
const ROOMS=["Обзор","Мыс","Озеро","Обвал","Провал","Мост","Ход","Столбы","Берег"]
const ROOM_VIEWS=[[246,262,64,171,38],[245,240,146,-14,57],[128,126,69,12,39],
	[65,227,93,22,49],[397,337,103,-16,50],[228,291,78,32,49],[331,424,102,7,47],[224,233,50,157,31]]
const PATHS=["Обзор","Ход","Узел","Ниша","Залы","Лазурь","Янтарь","Аметист","Сверху"]
const PATH_VIEWS=[[171,97,77,12,53],[241,114,87,-6,57],[131,240,64,8,51],
	[369,57,148,18,55],[54,167,93,-27,46],[449,159,94,12,44],[339,454,94,-8,44],[301,211,79,24,44]]
const BRANCHES=["Обзор","Старт","Развилка","Ниша","Разлом","Лазурь","Янтарь","Аметист","Сверху"]
const BRANCH_VIEWS=[[61,412,124,-9,59],[250,339,124,10,57],[421,322,62,-8,47],
	[237,208,110,15,51],[65,129,103,-16,48],[425,60,98,8,47],[383,407,112,-10,49],[170,319,76,15,49]]
const JOINS=["Обзор","Два","Три","Один","Слияние","Лазурь","Янтарь","Аметист","Сверху"]
const JOIN_VIEWS=[[106,396,239,14,70],[202,296,235,12,72],[317,222,151,10,66],
	[404,299,223,10,71],[62,231,207,-12,67],[370,97,245,-12,71],[383,407,112,-10,49],[170,319,76,15,49]]
const MAPS=["res://layer.json","res://tunnels.json","res://chambers.json","res://passages.json","res://meanders.json","res://confluence.json"]
const LABELS=["Берег","Ходы","Залы","Туннели","Развилки","Слияния"]
var sites:=Button.new()
var sites_key:=Label.new()
var network:=Button.new()
var last_network:=5
var swap:=Button.new()
var zones:=Button.new()
var legend:=Label.new()
var parked:Dictionary={}

func _zones(on:bool):
	legend.visible=on
	world.get_node("Relief").material_override.set_shader_parameter("show_zones",on)

func _switch_map(compare:=false):
	if trial or not party: return
	zones.button_pressed=false
	party.sight.settle(party.actors)
	sites.button_pressed=false
	var current:=world.field.network_id()
	if current!=0: last_network=current
	var target:=0 if current else last_network
	if compare: target=posmod(last_network-2,MAPS.size()-1)+1
	parked[current]={world=world,party=party,finds=finds}
	_activate(false)
	if not parked.has(target):
		world=null
		party=null
		finds=null
		load_map(MAPS[target],true)
	else:
		var prev:Dictionary=parked[target]
		parked.erase(target)
		world=prev.world
		party=prev.party
		finds=prev.finds
		_activate(true)
		party.sight.fog.set_shader_parameter("soft_fog",soft_fog)
		finds.display.refresh()
		_map_ui(world.field)
		set_trial(false)

func _activate(on:bool):
	world.visible=on
	world.process_mode=Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED
	for body in world.find_children("*","StaticBody3D",true,false):
		body.collision_layer=1 if on else 0
	var ui=finds.display
	for button in [ui.cargo,ui.mode,ui.edge,ui.rock]: button.visible=on


func pick_style(id:int):
	if id!=7: zones.button_pressed=false
	world.change_style(id)
	for i in STYLES.size(): styles.get_child(i).set_pressed_no_signal(i+3==id)

var bar:=HBoxContainer.new()
var settings:=HBoxContainer.new()
var fog_button:=Button.new()
var veil_button:=Button.new()
var soft_fog:=true
var less:=Button.new()
var more:=Button.new()
var radius_label:=Label.new()
var lab_hint:String
var lab_info:String
var world:Terrain
var camera:=Camera3D.new()
var focus:=Vector3(250,0,250)
var angle:=0.0
var tilt:=56.0
var span:=205.0
var hud:=CanvasLayer.new()
var title:=Label.new()
var info:=Label.new()
var hint:=Label.new()
var rock_btn:=Button.new()
var route_btn:=Button.new()
var shots:Array[Button]=[]
var selected:=-1
var warning:=Label.new()
var orders:=preload("res://party/orders.gd").new()
var follow:=true
var pressed_at:=Vector2.INF
var dragged:=false
var notice:=0.
var paused_badge:=Label.new()
var controls:=HBoxContainer.new()
var buttons:Array[Button]=[]
const NAMES:=["Страж","Разведчик","Маг","Весь отряд"]

func _ready():
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("101c28")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("b8cee1")
	env.ambient_light_energy=.62
	env.ssao_enabled=true
	env.ssao_radius=3
	env.ssao_intensity=3
	camera.environment=env
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.far=2400
	add_child(camera)
	var sun:=DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-49,-39,0)
	sun.light_energy=1.08
	sun.light_color=Color("ffe8c9")
	sun.shadow_enabled=true
	sun.directional_shadow_max_distance=1800
	sun.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.shadow_opacity=.74
	add_child(sun)
	_ui()
	var args:=OS.get_cmdline_user_args()+OS.get_cmdline_args()
	var initial:=0
	if OS.has_feature("template") and not ("--lake" in args or "--rocks" in args or "--walls" in args or "--slopes" in args):
		initial=5
	if "--confluence" in args: initial=5
	if "--meanders" in args: initial=4
	if "--passages" in args: initial=3
	if "--chambers" in args: initial=2
	if "--tunnels" in args: initial=1
	load_map(MAPS[initial],initial!=0)
	get_window().files_dropped.connect(func(files): load_map(files[0]))
	get_window().size_changed.connect(func():
		if trial: party.sync(camera)
		elif selected==0: shot(0))
	for arg in OS.get_cmdline_args()+OS.get_cmdline_user_args():
		if arg in ["--walls","--slopes"]:
			set_trial(false)
			shot(7)
			rock_btn.button_pressed=false
		if arg=="--rocks":
			set_trial(false)
			shot(4)
		if arg.to_lower().ends_with(".json"): load_map(arg)

func load_map(path:String,lab:=false):
	var f:=Field.new()
	if not f.read(path):
		warning.text="Не удалось прочитать карту dolya.layer/1"
		return
	warning.text=""
	notice=0.
	if world:
		zones.button_pressed=false
		sites.button_pressed=false
		for item in parked.values():
			item.finds.display.detach()
			item.world.queue_free()
		parked.clear()
		if finds:
			finds.display.detach()
			finds=null
		remove_child(world)
		world.queue_free()
	party=null
	trial=false
	world=Terrain.new()
	add_child(world)
	world.build(f)
	_map_ui(f)
	if route_btn.visible and (f.tunnels or f.origin==Vector2i(808,224)):
		party=Party.new()
		world.add_child(party)
		party.setup(world,camera)
		party.sight.fog.set_shader_parameter("soft_fog",soft_fog)
		finds=preload("res://finds/prospect.gd").new()
		world.add_child(finds)
		finds.setup(self)
	set_trial(party!=null and not lab)

func _map_ui(f:Field):
	title.text="ДОЛЯ ИСКАТЕЛЯ"
	info.text="500 × 500 м   ·   %d   ·   суша %.1f%%" % [f.seed_value, f.counts[1]/400.0]
	route_btn.visible=world.lines!=null
	route_btn.set_pressed_no_signal(route_btn.visible and world.lines.visible)
	if f.tunnels: last_network=f.network_id()
	var labels:Array=[LAKE,HALLS,ROOMS,PATHS,BRANCHES,JOINS][f.network_id()]
	sites.visible=f.passages
	for i in shots.size():
		shots[i].visible=i==0 or route_btn.visible
		shots[i].text="%d   %s"%[i+1,labels[i]]
	rock_btn.visible=world.shore.get_child_count()>0
	rock_btn.set_pressed_no_signal(world.shore.visible)
	swap.text="M   "+LABELS[0 if f.tunnels else last_network]
	network.text="N   "+LABELS[posmod(last_network-2,MAPS.size()-1)+1]
	lab_info=info.text

func set_trial(on:bool):
	trial=on
	if on:
		zones.button_pressed=false
		sites.button_pressed=false
	swap.visible=party!=null
	network.visible=party!=null
	pressed_at=Vector2.INF
	controls.visible=on
	orders.visible=on
	paused_badge.visible=on and party.march.paused
	warning.text=""
	info.visible=on
	bar.visible=not on
	styles.visible=not on
	if not on: pick_style(world.style)
	settings.visible=on
	set_rock_height(low_rock)
	if finds:
		finds.visible=on
		finds.display.visible=on
		title.text="ПЕРВЫЕ НАХОДКИ" if on else "%s  ·  %.1f%%"%[LABELS[world.field.network_id()].to_upper(),world.field.counts[1]/400.]
	if party:
		party.visible=on
		party.viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
	if on:
		_free_view()
		route_btn.button_pressed=false
		rock_btn.button_pressed=true
		home_party()
		hint.text="ЛКМ   идти / осмотреть     Alt   находки     Shift   очередь     X   стоп     WASD   сдвиг     ПКМ   вращать     F   к отряду     Tab   лаборатория"
		orders.queue_redraw()
	else:
		info.text=lab_info
		hint.text=lab_hint if not party else "Tab   к отряду         "+lab_hint
		shot(1 if route_btn.visible and not world.field.tunnels else 0)

func home_party():
	follow=true
	focus=party.actors[party.chosen].position+Vector3.UP
	span=32 if world.field.tunnels else 14
	angle=170
	tilt=54 if world.field.tunnels else 49
	_pose()

func shot(i:int):
	selected=i
	match i:
		0:
			focus=Vector3(250,0,250)
			tilt=77
			focus.z=235
			angle=0
			span=655.0*maxf(1,1.0/get_window().size.aspect())
		1:
			focus=Vector3(304,0,201)
			tilt=41
			angle=18
			span=197
		2:
			focus=Vector3(137,0,363)
			tilt=48
			angle=-28
			span=156
		3:
			focus=Vector3(400,0,288)
			tilt=51
			angle=42
			span=97
		4:
			focus=Vector3(296,6,152)
			tilt=28
			angle=122
			span=36
		5:
			focus=Vector3(250,4,154)
			tilt=36
			angle=62
			span=50
		6:
			focus=Vector3(70,4,280)
			tilt=32
			angle=-12
			span=36
		7:
			focus=Vector3(129,1,417)
			tilt=29
			angle=119
			span=83
		8:
			focus=Vector3(76,3.8,280)
			tilt=13
			angle=-8
			span=24
	if world.field.tunnels and i>0:
		var frame:Array=[VIEWS,ROOM_VIEWS,PATH_VIEWS,BRANCH_VIEWS,JOIN_VIEWS][world.field.network_id()-1][i-1]
		if world.field.passages: sites.button_pressed=i==8 or (i==3 and not world.field.confluence)
		focus=Vector3(frame[0],2,frame[1])
		span=frame[2]
		angle=frame[3]
		tilt=frame[4]
	for j in shots.size(): shots[j].button_pressed=j==i
	_pose()

func _pose():
	if trial:
		var sight=party.sight
		var offset:Vector2=Vector2(focus.x,focus.z)-sight.anchor
		var point:Vector2=sight.anchor+offset.limit_length(sight.limit())
		focus.x=point.x
		focus.z=point.y
		veil_button.text="T   "+("Дымка" if soft_fog else "Классика")
		fog_button.set_pressed_no_signal(sight.visible)
		fog_button.text="G   Туман "+("вкл" if sight.visible else "выкл")
		radius_label.text="%d м"%sight.radius
		less.disabled=sight.radius==sight.MIN_RADIUS
		more.disabled=sight.radius==sight.MAX_RADIUS
	var yaw:=deg_to_rad(angle)
	var pitch:=deg_to_rad(tilt)
	focus.x=clampf(focus.x,0,500)
	focus.z=clampf(focus.z,0,500)
	camera.position=focus+Vector3(sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch))*1000
	camera.look_at(focus)
	camera.size=span
	if trial:
		party.sync(camera)
		var name_text:String=NAMES[3 if party.all else party.chosen]
		info.text="%s   ·   %s   ·   C  контуры %s"%[name_text,"Слежение" if follow else "Обзор","вкл" if party.enabled else "выкл"]
		for i in 4: buttons[i].set_pressed_no_signal(i==(3 if party.all else party.chosen))
		buttons[4].text="Пробел   Продолжить" if party.march.paused else "Пробел   Пауза"
		paused_badge.visible=party.march.paused
		orders.queue_redraw()

func _pan(v:Vector2):
	if not v.is_zero_approx(): follow=false
	var delta:=Vector3(v.x,0,v.y/sin(deg_to_rad(tilt))).rotated(Vector3.UP,deg_to_rad(angle))
	if trial:
		var offset:=Vector2(focus.x,focus.z)-party.sight.anchor
		var outward:=Vector3(offset.x,0,offset.y).normalized()
		var left:=party.sight.limit()-offset.length()
		# Slow only the outward component. Returning and moving sideways stay responsive.
		delta-=outward*maxf(0,delta.dot(outward))*(1.-clampf(left/9.,0.,1.))
	focus+=delta
	_pose()

func _free_view():
	if selected>=0: shots[selected].button_pressed=false
	selected=-1

func _choose(i:int):
	warning.text=""
	party.select(i)
	follow=true
	_center()
	_pose()

func _center():
	var a:Vector2=party.sight.anchor
	focus=Vector3(a.x,party.actors[party.chosen].position.y+1.,a.y)

func _switch_veil():
	soft_fog=not soft_fog
	party.sight.fog.set_shader_parameter("soft_fog",soft_fog)
	party.sight.visible=true
	_pose()

func _pause():
	party.march.paused=not party.march.paused
	if party.march.paused: party.sight.settle(party.actors)
	_pose()

func _order_at(at:Vector2,append:bool,can_select:bool):
	if can_select:
		var nearest:=-1
		var distance:=maxf(12.,.68*get_viewport().get_visible_rect().size.y/span)
		for i in 3:
			var p:=party.actors[i].position
			var foot:=camera.unproject_position(p)
			var head:=camera.unproject_position(p+Vector3.UP*1.8)
			var d:=at.distance_to(Geometry2D.get_closest_point_to_segment(at,foot,head))
			if d<distance:
				distance=d
				nearest=i
		if nearest!=-1:
			_choose(nearest)
			return
		if finds.display.pick(at): return
	var origin:=camera.project_ray_origin(at)
	var ray:=PhysicsRayQueryParameters3D.create(origin,origin+camera.project_ray_normal(at)*2000.)
	ray.hit_back_faces=true
	var hit:=get_world_3d().direct_space_state.intersect_ray(ray)
	warning.text="Выберите разведанное место на тропе"
	if not hit.is_empty():
		var p:Vector3=hit.position
		var target:=Vector2(p.x,p.z)
		if party.sight.trail.known(target) and absf(p.y-party.sight.trail.floor_at(target).y)<.04:
			if not finds.job.is_empty() and finds.job.actor in party.ids() and append:
				warning.text="Сначала завершите работу или отмените её"
			else:
				warning.text=party.march.issue(party.ids(),target,append)
				if warning.text.is_empty() and not finds.job.is_empty() and finds.job.actor in party.ids():
					finds.cancel(false)
	notice=1.6
	orders.queue_redraw()

func _process(delta):
	if notice>0.:
		notice-=delta
		if notice<=0.: warning.text=""
	if trial:
		var march=party.march
		if not march.paused:
			var dt:=minf(float(delta),.1)
			while dt>.00001:
				march.advance(minf(dt,1./60.))
				dt-=1./60.
			party.refresh()
			party.sight.advance(party.actors,march.moving())
			party.sight.fog.set_shader_parameter("drift_time",march.elapsed)
			finds.advance(minf(delta,.1))
			if follow: _center()
			_pose()
	var move:=Vector2(
		int(Input.is_physical_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT))-int(Input.is_physical_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT)),
		int(Input.is_physical_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN))-int(Input.is_physical_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP)))
	var spin:=int(Input.is_physical_key_pressed(KEY_E))-int(Input.is_physical_key_pressed(KEY_Q))
	if spin or move:
		_free_view()
		angle+=spin*delta*72
		_pan(move.normalized()*span*delta*.7)

func _unhandled_input(e):
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode==KEY_ESCAPE:
			if trial and finds.display.panel.visible:
				finds.display.toggle(finds.display.tab)
				return
			get_tree().quit()
		if e.keycode==KEY_F11:
			get_window().mode=Window.MODE_WINDOWED if get_window().mode==Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
		if e.keycode==KEY_F1: hud.visible=not hud.visible
		if e.keycode==KEY_TAB and party:
			set_trial(not trial)
			return
		if trial:
			if e.physical_keycode==KEY_F or e.keycode==KEY_HOME: home_party()
			if e.keycode==KEY_SPACE: _pause()
			if e.physical_keycode==KEY_I: finds.display.toggle("bag")
			if e.physical_keycode==KEY_R: finds.display.toggle("policy")
			if e.physical_keycode==KEY_V: finds.display.change_outline()
			if e.physical_keycode==KEY_H: finds.display.change_rock()
			if e.physical_keycode==KEY_X:
				if not finds.job.is_empty() and finds.job.actor in party.ids(): finds.cancel()
				party.march.stop(party.ids())
				warning.text=""
			if e.keycode==KEY_0: _choose(-1)
			if e.physical_keycode==KEY_B:
				follow=false
				focus=party.actors[0].position+Vector3(11,1,-10)
				angle=122
				tilt=34
				span=36
			if e.physical_keycode==KEY_T: _switch_veil()
			if e.physical_keycode==KEY_G: party.sight.visible=not party.sight.visible
			if e.keycode in [KEY_EQUAL,KEY_PLUS,KEY_KP_ADD]: party.sight.set_radius(party.sight.radius+10)
			if e.keycode in [KEY_MINUS,KEY_KP_SUBTRACT]: party.sight.set_radius(party.sight.radius-10)
			if e.physical_keycode==KEY_C: party.enabled=not party.enabled
			if e.keycode>=KEY_1 and e.keycode<=KEY_3: _choose(e.keycode-KEY_1)
			_pose()
			return
		if e.physical_keycode==KEY_M: _switch_map()
		if e.physical_keycode==KEY_N: _switch_map(true)
		if e.physical_keycode==KEY_L and sites.visible: sites.button_pressed=not sites.button_pressed
		if e.physical_keycode==KEY_Z: zones.button_pressed=not zones.button_pressed
		if e.keycode>=KEY_F2 and e.keycode<=KEY_F6: pick_style(3+e.keycode-KEY_F2)
		if e.keycode==KEY_HOME: shot(0)
		if e.keycode>=KEY_1 and e.keycode<=KEY_9 and shots[e.keycode-KEY_1].visible: shot(e.keycode-KEY_1)
		if e.physical_keycode==KEY_V and rock_btn.visible: rock_btn.button_pressed=not rock_btn.button_pressed
		if e.physical_keycode==KEY_R and route_btn.visible: route_btn.button_pressed=not route_btn.button_pressed
	if trial and e is InputEventMouseButton and e.button_index in [MOUSE_BUTTON_LEFT,MOUSE_BUTTON_RIGHT]:
		if e.pressed:
			pressed_at=e.position
			dragged=false
		else:
			if not dragged and pressed_at.distance_to(e.position)<6.:
				_order_at(e.position,e.shift_pressed,e.button_index==MOUSE_BUTTON_LEFT and not e.shift_pressed)
			pressed_at=Vector2.INF
		return
	if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
		_free_view()
		var old:=span
		span=clampf(span*pow(1.16,-1 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1),6 if trial else 24,36 if trial else 900)
		var screen:=get_viewport().get_visible_rect().size
		if trial and follow: _pose()
		else: _pan((e.position-screen*.5)*(old-span)/screen.y)
	if e is InputEventMouseMotion:
		if trial and pressed_at!=Vector2.INF:
			if pressed_at.distance_to(e.position)<6. and not dragged: return
			dragged=true
		if e.button_mask & MOUSE_BUTTON_MASK_RIGHT:
			_free_view()
			angle-=e.relative.x*.3
			tilt=clampf(tilt+e.relative.y*.24,25 if trial else 12,65 if trial else 89)
			_pose()
		elif e.button_mask & (MOUSE_BUTTON_MASK_LEFT|MOUSE_BUTTON_MASK_MIDDLE):
			_free_view()
			_pan(-e.relative*span/get_viewport().get_visible_rect().size.y)

func _box(col:Color)->StyleBoxFlat:
	var s:=StyleBoxFlat.new()
	s.bg_color=col
	s.set_corner_radius_all(7)
	s.content_margin_left=10
	s.content_margin_right=10
	s.content_margin_top=9
	s.content_margin_bottom=9
	return s

func _ui():
	add_child(hud)
	orders.scene=self
	orders.mouse_filter=Control.MOUSE_FILTER_IGNORE
	hud.add_child(orders)
	orders.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	controls.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	controls.grow_vertical=Control.GROW_DIRECTION_BEGIN
	controls.offset_left=18
	controls.offset_bottom=-63
	hud.add_child(controls)
	for i in 5:
		var b:=Button.new()
		b.focus_mode=Control.FOCUS_NONE
		b.toggle_mode=i<4
		b.add_theme_stylebox_override("normal",_box(Color("10202bf2")))
		b.add_theme_stylebox_override("hover",_box(Color("355567")))
		b.add_theme_stylebox_override("pressed",_box(Color("efd095")))
		b.add_theme_color_override("font_pressed_color",Color("172732"))
		b.add_theme_color_override("font_hover_pressed_color",Color("172732"))
		if i<4:
			b.text="%d   %s"%[(i+1)%4,NAMES[i]]
			b.pressed.connect(_choose.bind(i if i<3 else -1))
		else: b.pressed.connect(_pause)
		controls.add_child(b)
		buttons.append(b)
	paused_badge.text="ПАУЗА    ·    Shift + клик добавляет приказ"
	paused_badge.set_anchors_preset(Control.PRESET_CENTER_TOP)
	paused_badge.grow_horizontal=Control.GROW_DIRECTION_BOTH
	paused_badge.offset_top=67
	paused_badge.add_theme_stylebox_override("normal",_box(Color("33281af5")))
	paused_badge.add_theme_color_override("font_color",Color("ffd68c"))
	hud.add_child(paused_badge)
	var top:=HBoxContainer.new()
	top.position=Vector2(18,16)
	top.add_theme_constant_override("separation",7)
	hud.add_child(top)
	for label in [title,info]:
		label.add_theme_stylebox_override("normal",_box(Color("10202bf2")))
		label.add_theme_color_override("font_color",Color("edd6a0") if label==title else Color("daebee"))
		top.add_child(label)
	bar.add_theme_constant_override("separation",5)
	bar.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	bar.grow_horizontal=Control.GROW_DIRECTION_BEGIN
	bar.offset_right=-18
	bar.offset_top=16
	hud.add_child(bar)
	styles.position=Vector2(18,65)
	styles.add_theme_constant_override("separation",5)
	hud.add_child(styles)
	for i in STYLES.size():
		var btn:=Button.new()
		btn.text="F%d   %s"%[i+2,STYLES[i]]
		btn.toggle_mode=true
		btn.focus_mode=Control.FOCUS_NONE
		btn.add_theme_stylebox_override("normal",_box(Color("10202bf2")))
		btn.add_theme_stylebox_override("hover",_box(Color("355567")))
		btn.add_theme_stylebox_override("pressed",_box(Color("d9b677")))
		btn.add_theme_color_override("font_pressed_color",Color("132331"))
		btn.add_theme_color_override("font_hover_pressed_color",Color("132331"))
		btn.pressed.connect(pick_style.bind(i+3))
		styles.add_child(btn)
	for button in [swap,network,zones,sites]:
		button.focus_mode=Control.FOCUS_NONE
		button.add_theme_stylebox_override("normal",_box(Color("1d414afa")))
		button.add_theme_stylebox_override("hover",_box(Color("355567")))
		button.add_theme_stylebox_override("pressed",_box(Color("476577")))
		styles.add_child(button)
	swap.pressed.connect(_switch_map)
	network.pressed.connect(_switch_map.bind(true))
	sites.text="L   Места"
	sites.toggle_mode=true
	sites.toggled.connect(func(on):
		sites_key.visible=on
		if world.has_node("Sites"): world.get_node("Sites").visible=on)
	sites_key.position=Vector2(18,158)
	sites_key.text="Охра   логово      Голубой   атака сверху  ·  12 м"
	sites_key.add_theme_stylebox_override("normal",_box(Color("10202bf2")))
	sites_key.hide()
	hud.add_child(sites_key)
	zones.text="Z   Зоны"
	zones.toggle_mode=true
	zones.toggled.connect(func(on):
		if on: pick_style(7)
		_zones(on))
	legend.position=Vector2(18,114)
	legend.text="Оранжевый   осыпь      Бирюзовый   склон      Фиолетовый   карниз"
	legend.add_theme_stylebox_override("normal",_box(Color("10202bf2")))
	legend.hide()
	hud.add_child(legend)
	for i in 11:
		var b:=route_btn if i==9 else (rock_btn if i==10 else Button.new())
		if i>=9: b.text="R   Пути" if i==9 else "V   Скалы"
		b.toggle_mode=true
		b.focus_mode=Control.FOCUS_NONE
		b.add_theme_stylebox_override("normal",_box(Color("10202bf2")))
		b.add_theme_stylebox_override("hover",_box(Color("355567")))
		b.add_theme_stylebox_override("pressed",_box(Color("d9b677")))
		b.add_theme_color_override("font_pressed_color",Color("132331"))
		b.add_theme_color_override("font_hover_pressed_color",Color("132331"))
		if i<9:
			shots.append(b)
			b.pressed.connect(shot.bind(i))
		elif i==10:
			b.toggled.connect(func(on): world.shore.visible=on)
		else:
			b.toggled.connect(func(on):
				if world.lines: world.lines.visible=on)
		b.add_theme_font_size_override("font_size",14)
		bar.add_child(b)
	settings.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	settings.grow_horizontal=Control.GROW_DIRECTION_BEGIN
	settings.offset_right=-18
	settings.offset_top=16
	hud.add_child(settings)
	less.text="−"
	more.text="+"
	for b in [fog_button,less,radius_label,more,veil_button]:
		b.add_theme_stylebox_override("normal",_box(Color("10202bf2")))
		if b is Button:
			b.focus_mode=Control.FOCUS_NONE
			b.add_theme_stylebox_override("hover",_box(Color("355567")))
			b.add_theme_stylebox_override("pressed",_box(Color("305261")))
		else: b.add_theme_color_override("font_color",Color("edd6a0"))
		settings.add_child(b)
	veil_button.tooltip_text="Сравнить туман Cavern06a с Cavern06"
	veil_button.pressed.connect(_switch_veil)
	fog_button.toggle_mode=true
	fog_button.toggled.connect(func(on):
		party.sight.visible=on
		_pose())
	less.pressed.connect(_radius.bind(-10))
	more.pressed.connect(_radius.bind(10))
	hint.text="ЛКМ / WASD   сдвиг     ПКМ   поворот     Колесо   масштаб     F1   меню     F11   экран     Esc   выход"
	lab_hint=hint.text
	hint.add_theme_stylebox_override("normal",_box(Color("10202be6")))
	hint.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	hint.grow_vertical=Control.GROW_DIRECTION_BEGIN
	hint.offset_left=18
	hint.offset_bottom=-16
	hud.add_child(hint)
	warning.position=Vector2(20,110)
	warning.add_theme_color_override("font_color",Color("ffb07a"))
	warning.add_theme_constant_override("outline_size",5)
	hud.add_child(warning)

func _radius(change:int):
	party.sight.set_radius(party.sight.radius+change)
	_pose()
