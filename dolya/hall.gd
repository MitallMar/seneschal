extends Node3D
## Single owner of simulation time. While the tactical map is paused, only the UI,
## camera and path planner continue to accept input.
const Stage=preload("res://stage.gd")
const Seeker=preload("res://seeker.gd")
const Trails=preload("res://trails.gd")
const Hud=preload("res://hud.gd")
const Audio=preload("res://sounds.gd")
const ALL:=[0,1,2]
const CENTER:=Vector2(0,-.52)
const ZOOM:=20.95
const MAX_GOALS:=8

@onready var cam:Camera3D=$Camera
@onready var stage:Stage=$Cavern
var trail:=Trails.new()
var hud:=Hud.new()
var sound:=Audio.new()
var squad:Array=[]
var plan: Dictionary
var selection:Array=ALL.duplicate()
var flags:=[false,false]
var finish:Vector2
var won:=false
var paused:=false
var help:=false
var pause_before_help:=false
var sim_time:=0.0
var clock:=0.0
var focus:=CENTER
var zoom:=ZOOM
var zoom_goal:=ZOOM
var hovered:=-1
var grabbed:=false
var dragging:=false
var drag_start:Vector2
var mouse:=Vector2(-1,-1)
var flash:=.0
var marker:Vector2
var notice:=""
var notice_end:=.0
var last_order:=.0
var steps:=0
var dwell:=0.0
var passing:Dictionary={}
var held:=PackedFloat32Array([0.0,0.0,0.0])
var ping_color:=Color.WHITE

func _ready() -> void:
	plan=JSON.parse_string(FileAccess.get_file_as_string("res://art/plan.json"))
	finish=trail.point(plan.goal)
	trail.build(plan)
	stage.setup(plan)
	add_child(sound)
	for i in 3:
		var actor=Seeker.new()
		actor.name=["Guard","Scout","Mage"][i]
		$Expedition.add_child(actor)
		actor.setup(i,stage,trail,trail.point(plan.spawn[i]))
		squad.append(actor)
	$Interface.add_child(hud)
	hud.setup(self)
	get_viewport().size_changed.connect(update_camera)
	update_camera()
	stage.animate(.0,flags)
	if OS.is_debug_build() and OS.get_cmdline_user_args().has("--verify"):
		var suite=load("res://tests/check.gd").new()
		add_child(suite)
		suite.run(self)

func reset() -> void:
	paused=false
	won=false
	help=false
	flags=[false,false]
	sim_time=.0
	steps=0
	dwell=.0
	for i in 3:
		squad[i].reset(trail.point(plan.spawn[i]))
		held[i]=.0
	focus=CENTER
	zoom=ZOOM
	zoom_goal=ZOOM
	passing.clear()
	stage.open=.0
	stage.clock=.0
	stage.animate(.0,flags)
	notice_end=.0
	flash=.0
	dragging=false
	grabbed=false
	choose(ALL,false)
	update_camera()

func update_camera() -> void:
	var size:=get_viewport().get_visible_rect().size
	var aspect:=size.x/maxf(1.0,size.y)
	cam.size=zoom*maxf(1.0,1.66/aspect)
	var view_h:=cam.size/.679
	var view_w:=cam.size*aspect
	var limits:=Vector2(maxf(.0,17.92-view_w*.42),maxf(.0,14.4-view_h*.41))
	focus=focus.clamp(CENTER-limits,CENTER+limits)
	cam.position=Vector3(focus.x,33.6,focus.y+36.52)
	cam.look_at(Stage.at(focus))

func screen(q:Vector2,h:=0.0) -> Vector2:
	return cam.unproject_position(Stage.at(q,h))

func ground(q:Vector2) -> Vector2:
	var eye:=cam.project_ray_origin(q)
	var dir:=cam.project_ray_normal(q)
	var p:=eye-dir*(eye.y/dir.y)
	var xz:=Vector2(p.x,p.z)
	if trail.bridge(xz,-.15):
		p=eye-dir*((eye.y-trail.height(xz))/dir.y)
	return Vector2(p.x,p.z)

func avg() -> Vector2:
	var result:=Vector2.ZERO
	for i in selection:result+=squad[i].pos
	return result/selection.size()

func choose(ids:Array,play:=true) -> void:
	selection=ids.duplicate() if not ids.is_empty() else ALL.duplicate()
	selection.sort()
	for i in 3:squad[i].set_focus(selection.has(i))
	if play:sound.cue("focus")
	hud.queue_redraw()

func select_one(i:int,extend:bool) -> void:
	if not extend:
		choose([i])
	elif selection.has(i):
		var ids=selection.duplicate()
		ids.erase(i)
		choose(ids)
	else:
		choose(selection+[i])

func say(text:String,secs:=2.3) -> void:
	notice=text
	notice_end=clock+secs

func pause_game() -> void:
	if help:return
	paused=not paused
	sound.cue("pause" if paused else "resume")
	notice_end=0
	hud.queue_redraw()

func toggle_help() -> void:
	if not help:pause_before_help=paused
	help=not help
	paused=help or pause_before_help
	dragging=false
	grabbed=false
	hud.queue_redraw()

func stop_selected() -> void:
	for i in selection:squad[i].cancel()
	flash=0
	say("Приказы отменены",1.3)
	sound.cue("stop")

func click_target(q:Vector2) -> Vector2:
	for i in 2:
		var p:=trail.point(plan.beacons[i])
		if q.distance_to(screen(p,1.23))<maxf(44,76*ZOOM/zoom) or q.distance_to(screen(p))<54:
			var dir:=p.direction_to(avg())
			if dir.is_zero_approx():dir=Vector2.DOWN
			return p+dir*1.52
	if q.distance_to(screen(finish))<52 or q.distance_to(screen(Vector2(1.34,-10.22),1.9))<maxf(71,79*ZOOM/zoom):
		return finish
	return ground(q)

func hit(q:Vector2) -> int:
	var best:=INF
	var found:=-1
	for i in 3:
		var a=squad[i]
		var scale_px:=get_viewport().get_visible_rect().size.y/cam.size
		var d:=q.distance_to(Geometry2D.get_closest_point_to_segment(q,screen(a.pos,.3),screen(a.pos,1.97)))
		if d<maxf(22,.65*scale_px) and d<best:
			best=d
			found=i
	return found

func order(p:Vector2,append:bool) -> bool:
	var start:Array=[]
	var reserve:Array=[]
	for i in 3:
		if i in selection:
			start.append(squad[i].destination() if append else squad[i].pos)
			if append and squad[i].goals.size()>=MAX_GOALS:
				say("До восьми точек на маршрут")
				return false
		else:reserve.append(squad[i].destination())
	var dst:=trail.formation(p,start,reserve)
	if p.distance_to(dst[0])>1.82:
		say("Здесь не пройти",1.22)
		sound.cue("stop")
		ping(p,Color("ff7856"))
		return false
	for k in selection.size():
		var a=squad[selection[k]]
		var occupied:=reserve.duplicate()
		for j in dst.size():
			if j!=k:occupied.append(dst[j])
		if not a.order(dst[k],append,occupied):return false
		held[selection[k]]=0
	sound.cue("plan" if paused else "go")
	notice_end=0
	last_order=clock
	ping(dst[0],Color("f7da8a"))
	return true

func ping(p:Vector2,c:Color) -> void:
	marker=p
	flash=.54
	ping_color=c

func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventKey and ev.pressed and not ev.echo:
		if help:
			if ev.keycode in [KEY_ESCAPE,KEY_F1,KEY_SPACE]: toggle_help()
			return
		match ev.keycode:
			KEY_SPACE: pause_game()
			KEY_F1: toggle_help()
			KEY_1,KEY_2,KEY_3: select_one(ev.keycode-KEY_1,ev.shift_pressed)
			KEY_0,KEY_TAB: choose(ALL)
			KEY_ESCAPE:
				if dragging:dragging=false
				elif selection.size()<3:choose(ALL)
				elif paused:pause_game()
			KEY_BACKSPACE, KEY_X: stop_selected()
			KEY_R: reset()
			KEY_F: focus=avg();update_camera()
			KEY_HOME: focus=CENTER;zoom_goal=ZOOM;update_camera()
			KEY_M: sound.toggle()
			KEY_F11:
				if DisplayServer.window_get_mode()==DisplayServer.WINDOW_MODE_FULLSCREEN:
					DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
				else:DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
		return
	if ev is InputEventMouseMotion:
		mouse=ev.position
		if grabbed and not help:
			focus+=ground(mouse-ev.relative)-ground(mouse)
			update_camera()
		return
	if not ev is InputEventMouseButton:return
	var mb:InputEventMouseButton=ev
	mouse=mb.position
	if help:
		if mb.pressed:toggle_help()
		return
	if mb.button_index==MOUSE_BUTTON_MIDDLE:
		grabbed=mb.pressed
		return
	if mb.pressed:
		if mb.button_index==MOUSE_BUTTON_WHEEL_UP or mb.button_index==MOUSE_BUTTON_WHEEL_DOWN:
			var factor:=.873 if mb.button_index==MOUSE_BUTTON_WHEEL_UP else 1.1455
			zoom_goal=clampf(zoom_goal*factor,7.88,23.2)
			return
		if mb.button_index==MOUSE_BUTTON_LEFT:
			if hud.click(mouse,mb.shift_pressed,mb.double_click):return
			drag_start=mouse
			dragging=true
		elif mb.button_index==MOUSE_BUTTON_RIGHT:
			dragging=false
			if not hud.covers(mouse): order(click_target(mouse),mb.shift_pressed)
	elif mb.button_index==MOUSE_BUTTON_LEFT and dragging:
		dragging=false
		if drag_start.distance_to(mouse)>9:
			var area:=Rect2(drag_start,mouse-drag_start).abs().grow(4)
			var ids:Array=selection.duplicate() if mb.shift_pressed else []
			for i in 3:
				if area.has_point(screen(squad[i].pos,1.0)) and not ids.has(i):ids.append(i)
			if not ids.is_empty():choose(ids)
		elif not hud.covers(mouse):
			var i:=hit(mouse)
			if i>=0:select_one(i,mb.shift_pressed)
			else:order(click_target(mouse),mb.shift_pressed)


func move_party(dt:float) -> void:
	var next:Array=[]
	for a in squad:next.append(a.predict(dt))
	for i in 3:
		var actor=squad[i]
		var current:Vector2=actor.pos
		if actor.route.is_empty() or next[i].is_equal_approx(actor.route[0]):continue
		var forward:=current.direction_to(next[i])
		var near:=false
		for j in 3:
			if j==i:continue
			var other=squad[j]
			var toward:Vector2=other.pos-current
			var gap:=toward.length()
			if gap>1.17 or toward.dot(forward)<.0:continue
			var other_forward:Vector2=other.pos.direction_to(next[j])
			# Queue up on the footbridge. A stationary companion can be passed.
			if not other.route.is_empty() and forward.dot(other_forward)>.35 and toward.dot(forward)>.11:
				if absf(toward.cross(forward))<.77 and held[i]<.75:
					near=true
					next[i]=current.lerp(next[i],clampf((gap-.83)*3.1,.0,1.0))
			elif gap<.94 and toward.dot(forward)>.015:
				var side:=forward.orthogonal()
				if side.dot(toward)>.05:side=-side
				var candidate:Vector2=next[i]+side*dt*3.35
				if trail.clear(candidate,.285) and not actor.route.is_empty() and trail.straight(candidate,actor.route[0]):
					next[i]=candidate
		held[i]=held[i]+dt if near else 0
	for i in 3:
		squad[i].walk(next[i],dt,sim_time)
	make_room(dt)

# At crossings, sidestep on the walkable surface. Pick the side once on approach,
# then return smoothly to the planned line. Waiting companions lean aside briefly.
func make_room(dt:float) -> void:
	var offsets:=[Vector2.ZERO,Vector2.ZERO,Vector2.ZERO]
	for i in 3:
		for j in range(i+1,3):
			var a=squad[i]
			var b=squad[j]
			var d:Vector2=a.pos-b.pos
			var key:=i*3+j
			if d.length()>1.37:
				passing.erase(key)
				continue
			if a.route.is_empty() and b.route.is_empty():continue
			if not passing.has(key):
				var relative:Vector2=(a.direction if not a.route.is_empty() else Vector2.ZERO)-(b.direction if not b.route.is_empty() else Vector2.ZERO)
				var side:=relative.normalized().orthogonal()
				if side.dot(d)<0:side=-side
				if side.is_zero_approx():side=d.normalized()
				passing[key]=side
			var side:Vector2=passing[key]
			var amount:=maxf(.0,.95-absf(side.dot(d)))*smoothstep(1.41,.84,d.length())
			var share:=.28 if a.route.is_empty() else (.72 if b.route.is_empty() else .5)
			offsets[i]+=side*amount*share
			offsets[j]-=side*amount*(1.0-share)
	for i in 3:
		var actor=squad[i]
		var side:Vector2=actor.offset.move_toward(offsets[i].limit_length(.57),dt*4.85)
		while side.length()>.015 and not trail.clear(actor.pos+side,.20):
			side*=.73
		if side.length()<.015:side=Vector2.ZERO
		actor.offset=side
		actor.position=Stage.at(actor.pos+side,trail.height(actor.pos+side))
	# Keep shoulders apart at a bottleneck even when the rock edge limits one sidestep.
	for i in 3:
		for j in range(i+1,3):
			var a=squad[i]
			var b=squad[j]
			var d:Vector2=(a.pos+a.offset)-(b.pos+b.offset)
			var gap:=d.length()
			if gap>=.79:continue
			var axis:Vector2=d.normalized() if gap>.025 else passing.get(i*3+j,Vector2.RIGHT)
			var pushed:=shift_body(a,axis,.5*(.79-gap))
			var other:=shift_body(b,-axis,.79-gap-pushed)
			if other+pushed<.78-gap:
				shift_body(a,axis,.79-gap-pushed-other)

func shift_body(actor,axis:Vector2,distance:float) -> float:
	var p:Vector2=actor.pos+actor.offset
	while distance>.005:
		var candidate:=p+axis*distance
		if candidate.distance_to(actor.pos)<.86 and trail.clear(candidate,.22):
			actor.offset=candidate-actor.pos
			actor.position=Stage.at(candidate,trail.height(candidate))
			return distance
		distance*=.6
	return .0

func simulate(dt:float) -> void:
	sim_time+=dt
	steps+=1
	move_party(dt)
	for i in 2:
		if flags[i]:continue
		for actor in squad:
			if actor.pos.distance_to(trail.point(plan.beacons[i]))<2.2:
				flags[i]=true
				sound.cue("gate" if flags[1-i] else "light")
				say("Врата открыты. Соберите отряд у арки" if flags[1-i] else "Маяк зажжён   ·   Остался один",2.9)
				break
	if not won and flags[0] and flags[1]:
		var there:=true
		for actor in squad:
			if actor.pos.distance_to(finish)>2.94:there=false
		dwell=dwell+dt if there else .0
		if dwell>.36:
			won=true
			notice_end=.0
			sound.cue("victory")
	stage.animate(dt,flags)

func _physics_process(dt:float) -> void:
	if not paused:simulate(dt)

func _process(dt:float) -> void:
	clock+=dt
	flash=maxf(.0,flash-dt)
	if not help:
		var dx:=float(Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT))-float(Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT))
		var dz:=float(Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN))-float(Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP))
		var v:=Vector2(dx,dz)
		if v!=Vector2.ZERO:
			focus+=v.normalized()*dt*zoom*.65
			update_camera()
		if absf(zoom-zoom_goal)>.001:
			var anchor:=ground(mouse)
			zoom=lerpf(zoom,zoom_goal,1-exp(-dt*13))
			update_camera()
			if get_viewport().get_visible_rect().has_point(mouse):
				focus+=anchor-ground(mouse)
				update_camera()
	hud.queue_redraw()

