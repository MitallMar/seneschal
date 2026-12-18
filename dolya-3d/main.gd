extends Node3D
const Field=preload("res://field.gd")
const Terrain=preload("res://terrain.gd")
const Party=preload("res://party/party.gd")
const Selection=preload("res://party/selection.gd")
var party:Party
var trial:=false
var bar:=HBoxContainer.new()
var settings:=HBoxContainer.new()
var fog_button:=Button.new()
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
var right_at:=Vector2.INF
var right_dragged:=false
var notice:=0.
var paused_badge:=Label.new()
var controls:=HBoxContainer.new()
var buttons:Array[Button]=[]
var marquee:=Selection.new()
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
	load_map("res://layer.json")
	get_window().files_dropped.connect(func(files): load_map(files[0]))
	get_window().size_changed.connect(func():
		if trial: party.sync(camera)
		elif selected==0: shot(0))
	for arg in OS.get_cmdline_args()+OS.get_cmdline_user_args():
		if arg.to_lower().ends_with(".json"): load_map(arg)

func load_map(path:String):
	var f:=Field.new()
	if not f.read(path):
		warning.text="Не удалось прочитать карту dolya.layer/1"
		return
	warning.text=""
	notice=0.
	if world:
		remove_child(world)
		world.queue_free()
	party=null
	trial=false
	world=Terrain.new()
	add_child(world)
	world.build(f)
	title.text="ДОЛЯ ИСКАТЕЛЯ"
	info.text="500 × 500 м   ·   %d   ·   суша %.1f%%" % [f.seed_value, f.counts[1]/400.0]
	route_btn.visible=world.lines!=null
	route_btn.set_pressed_no_signal(false)
	for i in range(1,shots.size()): shots[i].visible=route_btn.visible
	rock_btn.visible=world.shore.get_child_count()>0
	rock_btn.set_pressed_no_signal(true)
	lab_info=info.text
	if route_btn.visible and f.origin==Vector2i(808,224):
		party=Party.new()
		world.add_child(party)
		party.setup(world,camera)
	set_trial(party!=null)

func set_trial(on:bool):
	trial=on
	_cancel_box()
	right_at=Vector2.INF
	right_dragged=false
	controls.visible=on
	orders.visible=on
	paused_badge.visible=on and party.march.paused
	warning.text=""
	bar.visible=not on
	settings.visible=on
	world.get_node("Relief").material_override.set_shader_parameter("rise",18.0 if on else 0.0)
	if party:
		party.visible=on
		party.viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
	if on:
		_free_view()
		route_btn.button_pressed=false
		rock_btn.button_pressed=true
		home_party()
		hint.text="ЛКМ идти / выбрать   рамка ЛКМ — отряд   СКМ / WASD сдвиг   Shift очередь   X стоп   ПКМ вращать   F следовать   B берег   Tab лаборатория   F1 интерфейс"
		orders.queue_redraw()
	else:
		info.text=lab_info
		hint.text=lab_hint if not party else "Tab   к отряду         "+lab_hint
		shot(1 if route_btn.visible else 0)

func home_party():
	follow=true
	focus=party.actors[party.chosen].position+Vector3.UP
	span=14
	angle=170
	tilt=49
	_pose()

func shot(i:int):
	selected=i
	match i:
		0:
			focus=Vector3(250,0,250)
			tilt=72
			angle=0
			span=610.0*maxf(1,1.0/get_window().size.aspect())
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
	for j in shots.size(): shots[j].button_pressed=j==i
	_pose()

func _pose():
	if trial:
		var sight=party.sight
		var offset:Vector2=Vector2(focus.x,focus.z)-sight.anchor
		var point:Vector2=sight.anchor+offset.limit_length(sight.limit())
		focus.x=point.x
		focus.z=point.y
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
		_sync_ui()

func _selection_text()->String:
	if party.all: return NAMES[3]
	var names:=PackedStringArray()
	for i in party.ids(): names.append(NAMES[i])
	return ", ".join(names)

func _sync_ui():
	info.text="%s   ·   %s   ·   C  контуры %s"%[_selection_text(),"Слежение" if follow else "Обзор","вкл" if party.enabled else "выкл"]
	var ids_now:Array=party.ids()
	var key:=3 if party.all else (party.chosen if ids_now.size()==1 else -1)
	for i in 4: buttons[i].set_pressed_no_signal(i==key)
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
	var origin:=camera.project_ray_origin(at)
	var ray:=PhysicsRayQueryParameters3D.create(origin,origin+camera.project_ray_normal(at)*2000.)
	ray.hit_back_faces=true
	var hit:=get_world_3d().direct_space_state.intersect_ray(ray)
	warning.text="Выберите разведанное место на тропе"
	if not hit.is_empty():
		var p:Vector3=hit.position
		var target:=Vector2(p.x,p.z)
		if party.sight.trail.known(target) and absf(p.y-party.sight.trail.floor_at(target).y)<.04:
			warning.text=party.march.issue(party.ids(),target,append)
	notice=1.6
	orders.queue_redraw()

func _select_box(box:Rect2):
	var feet:Array[Vector2]=[]
	var heads:Array[Vector2]=[]
	for actor in party.actors:
		feet.append(camera.unproject_position(actor.position))
		heads.append(camera.unproject_position(actor.position+Vector3.UP*1.8))
	var picked:Array=Selection.heroes(box,feet,heads)
	# Prefer the picked hero nearest the view as the new anchor, so the camera
	# stays put even when the previous anchor was not inside the marquee.
	picked.sort_custom(func(a,b): return party.actors[a].position.distance_squared_to(focus)<party.actors[b].position.distance_squared_to(focus))
	if picked.is_empty() or not party.pick(picked): return
	follow=false
	warning.text=""
	_sync_ui()

func _cancel_box():
	pressed_at=Vector2.INF
	dragged=false
	marquee.cancel()

func _on_hud(at:Vector2)->bool:
	for node in hud.get_children():
		if node!=orders and node!=marquee and _hud_hit(node,at): return true
	return false

func _hud_hit(node:Node,at:Vector2)->bool:
	if node is Control:
		if not node.is_visible_in_tree(): return false
		if node.get_global_rect().has_point(at): return true
	for child in node.get_children():
		if _hud_hit(child,at): return true
	return false

func _notification(what:int):
	if what==NOTIFICATION_APPLICATION_FOCUS_OUT or what==NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		_cancel_box()
		right_at=Vector2.INF
		right_dragged=false

# Exploration pointer: LMB click or marquee; any other button cancels a pending drag.
func _input(e):
	if not trial or not party: return
	if e is InputEventMouseButton and e.button_index==MOUSE_BUTTON_LEFT:
		if e.pressed:
			if pressed_at!=Vector2.INF or _on_hud(e.position): return
			pressed_at=e.position
			dragged=false
			right_at=Vector2.INF
			right_dragged=false
			marquee.begin(e.position)
			get_viewport().set_input_as_handled()
		elif pressed_at!=Vector2.INF:
			var start:=pressed_at
			var end:Vector2=e.position
			var append:bool=e.shift_pressed
			var boxed:=dragged or start.distance_to(end)>=Selection.DRAG_THRESHOLD
			pressed_at=Vector2.INF
			dragged=false
			get_viewport().set_input_as_handled()
			if boxed:
				marquee.drag(end)
				_select_box(marquee.finish())
			else:
				marquee.cancel()
				_order_at(end,append,not append)
	elif e is InputEventMouseMotion and pressed_at!=Vector2.INF:
		if not dragged and pressed_at.distance_to(e.position)<Selection.DRAG_THRESHOLD: return
		dragged=true
		marquee.drag(e.position)
		get_viewport().set_input_as_handled()
	elif e is InputEventMouseButton and pressed_at!=Vector2.INF and e.button_index in [MOUSE_BUTTON_RIGHT,MOUSE_BUTTON_MIDDLE,MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
		_cancel_box()
		get_viewport().set_input_as_handled()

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
		if e.keycode==KEY_ESCAPE: get_tree().quit()
		if e.keycode==KEY_F11:
			get_window().mode=Window.MODE_WINDOWED if get_window().mode==Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
		if e.keycode==KEY_F1: hud.visible=not hud.visible
		if e.keycode==KEY_TAB and party:
			set_trial(not trial)
			return
		if trial:
			if e.physical_keycode==KEY_F or e.keycode==KEY_HOME: home_party()
			if e.keycode==KEY_SPACE: _pause()
			if e.physical_keycode==KEY_X:
				party.march.stop(party.ids())
				warning.text=""
			if e.keycode==KEY_0: _choose(-1)
			if e.physical_keycode==KEY_B:
				follow=false
				focus=party.actors[0].position+Vector3(11,1,-10)
				angle=122
				tilt=34
				span=36
			if e.physical_keycode==KEY_G: party.sight.visible=not party.sight.visible
			if e.keycode in [KEY_EQUAL,KEY_PLUS,KEY_KP_ADD]: party.sight.set_radius(party.sight.radius+10)
			if e.keycode in [KEY_MINUS,KEY_KP_SUBTRACT]: party.sight.set_radius(party.sight.radius-10)
			if e.physical_keycode==KEY_C: party.enabled=not party.enabled
			if e.keycode>=KEY_1 and e.keycode<=KEY_3: _choose(e.keycode-KEY_1)
			_pose()
			return
		if e.keycode==KEY_HOME: shot(0)
		if e.keycode>=KEY_1 and e.keycode<=KEY_6 and shots[e.keycode-KEY_1].visible: shot(e.keycode-KEY_1)
		if e.physical_keycode==KEY_V and rock_btn.visible: rock_btn.button_pressed=not rock_btn.button_pressed
		if e.physical_keycode==KEY_R and route_btn.visible: route_btn.button_pressed=not route_btn.button_pressed
	if trial and e is InputEventMouseButton and e.button_index==MOUSE_BUTTON_RIGHT:
		if e.pressed:
			right_at=e.position
			right_dragged=false
		elif right_at!=Vector2.INF:
			if not right_dragged and right_at.distance_to(e.position)<Selection.DRAG_THRESHOLD:
				_order_at(e.position,e.shift_pressed,false)
			right_at=Vector2.INF
		return
	if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
		_free_view()
		var old:=span
		span=clampf(span*pow(1.16,-1 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1),6 if trial else 24,36 if trial else 900)
		var screen:=get_viewport().get_visible_rect().size
		if trial and follow: _pose()
		else: _pan((e.position-screen*.5)*(old-span)/screen.y)
	if e is InputEventMouseMotion:
		if trial and right_at!=Vector2.INF:
			if right_at.distance_to(e.position)<Selection.DRAG_THRESHOLD and not right_dragged: return
			right_dragged=true
		if e.button_mask & MOUSE_BUTTON_MASK_RIGHT:
			_free_view()
			angle-=e.relative.x*.3
			tilt=clampf(tilt+e.relative.y*.24,25 if trial else 24,65 if trial else 89)
			_pose()
		elif e.button_mask & (MOUSE_BUTTON_MASK_MIDDLE if trial else (MOUSE_BUTTON_MASK_MIDDLE|MOUSE_BUTTON_MASK_LEFT)):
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
	hud.add_child(marquee)
	marquee.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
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
	for i in 8:
		var b:=route_btn if i==6 else (rock_btn if i==7 else Button.new())
		b.text=["1   Обзор","2   Озеро","3   Обрыв","4   Разлом","5   Берег","6   Тропа","R   Пути","V   Скалы"][i]
		b.toggle_mode=true
		b.focus_mode=Control.FOCUS_NONE
		b.add_theme_stylebox_override("normal",_box(Color("10202bf2")))
		b.add_theme_stylebox_override("hover",_box(Color("355567")))
		b.add_theme_stylebox_override("pressed",_box(Color("d9b677")))
		b.add_theme_color_override("font_pressed_color",Color("132331"))
		b.add_theme_color_override("font_hover_pressed_color",Color("132331"))
		if i<6:
			shots.append(b)
			b.pressed.connect(shot.bind(i))
		elif i==7:
			b.toggled.connect(func(on): world.shore.visible=on)
		else:
			b.toggled.connect(func(on):
				if world.lines: world.lines.visible=on)
		bar.add_child(b)
	settings.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	settings.grow_horizontal=Control.GROW_DIRECTION_BEGIN
	settings.offset_right=-18
	settings.offset_top=16
	hud.add_child(settings)
	less.text="−"
	more.text="+"
	for b in [fog_button,less,radius_label,more]:
		b.add_theme_stylebox_override("normal",_box(Color("10202bf2")))
		if b is Button:
			b.focus_mode=Control.FOCUS_NONE
			b.add_theme_stylebox_override("hover",_box(Color("355567")))
			b.add_theme_stylebox_override("pressed",_box(Color("305261")))
		else: b.add_theme_color_override("font_color",Color("edd6a0"))
		settings.add_child(b)
	fog_button.toggle_mode=true
	fog_button.toggled.connect(func(on):
		party.sight.visible=on
		_pose())
	less.pressed.connect(_radius.bind(-10))
	more.pressed.connect(_radius.bind(10))
	hint.text="ЛКМ или WASD   сдвиг       ПКМ   поворот и наклон       Колесо   масштаб       F1   интерфейс       F11   полный экран       Esc   выход"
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
