extends Node3D
const COLORS = ["ffbd5c", "63ded2", "eb8091", "a6a4ff"]
var clips: Array
var clip: Dictionary
var crew := []
var camera := Camera3D.new()
var clock := 0.0
var speed := 1.0
var running := true
var index := 0
var follow := false
var yaw := 0.085
var pitch := 0.61
var zoom := 1.0
var hud := CanvasLayer.new()
var play := Button.new()
var ruler := HSlider.new()
var timer := Label.new()
var stage := Label.new()
var reverse_button := Button.new()
var team := Button.new()
var focus := Button.new()
var rate := Button.new()
var path_marks := Node3D.new()
var distances := []
var palette := {}

func vec(a: Array) -> Vector3:
	return Vector3(a[0],a[1],a[2])

func paint(c: String) -> StandardMaterial3D:
	if not palette.has(c):
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(c)
		m.roughness = 0.83
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		palette[c] = m
	return palette[c]

func shape(parent: Node3D, mesh: Mesh, pos: Vector3, color: String) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.material_override = paint(color)
	m.position = pos
	parent.add_child(m)
	return m

func box(parent: Node3D, pos: Vector3, size: Vector3, color: String) -> MeshInstance3D:
	var b := BoxMesh.new()
	b.size = size
	return shape(parent,b,pos,color)

func ball(parent: Node3D, pos: Vector3, size: Vector3, color: String):
	var b := SphereMesh.new()
	b.radius = 0.5
	b.height = 1
	b.radial_segments = 16
	b.rings = 8
	var m := shape(parent,b,pos,color)
	m.scale = size
	return m

func rod(parent: Node3D, a: Vector3, b: Vector3, radius: float, color: String):
	if a.distance_to(b) < 0.0001: return
	var c := CylinderMesh.new()
	c.height = a.distance_to(b)
	c.top_radius = radius
	c.bottom_radius = radius
	c.radial_segments = 10
	var m := shape(parent,c,(a+b)*0.5,color)
	m.quaternion = Quaternion(Vector3.UP,(b-a).normalized())

func terrain():
	var data: Dictionary = clips[0]
	for f in data.triangles:
		var a := vec(f[1])
		var b := vec(f[2])
		var c := vec(f[3])
		if f[0] == "wall":
			if c.y==a.y and b.y>a.y: b=c
			if a.y != b.y or a.y>c.y or (a.y>0.01 and a.y<5.39): continue
			if a.y<0.01 and maxf(a.x,b.x)>7.01: continue
			if a.y>5.39 and minf(a.x,b.x)<10.75:
				if minf(a.z,b.z)>3.49:
					a.x=maxf(a.x,10.75)
					b.x=maxf(b.x,10.75)
				elif a.x==b.x:
					a.z=minf(a.z,2.5)
					b.z=minf(b.z,2.5)
			if a.distance_to(b)<0.001: continue
			var h := 0.14
			var edge := box(self,(a+b)*0.5+Vector3.UP*h/2,Vector3(a.distance_to(b),h,0.065),"8ca5a6")
			edge.rotation.y = -atan2(b.z-a.z,b.x-a.x)
		elif f[0] == "floor" or f[0] == "stairs":
			# Cut away the near slab in the replay so the rope stays visible.
			if f[0]=="floor" and a.y>5 and minf(a.x,minf(b.x,c.x))<10.75:
				if minf(a.z,minf(b.z,c.z))>=3.5: continue
				a.z=minf(a.z,2.5)
				b.z=minf(b.z,2.5)
				c.z=minf(c.z,2.5)
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			var n := (c-a).cross(b-a).normalized()
			if n.y < 0: n = -n
			for v in [a,b,c]:
				st.set_normal(n)
				st.add_vertex(v)
			var tint := "42606b" if a.y < 1 else "526b72"
			if f[0] == "stairs": tint = ("99856c" if roundi(a.y*5)%2==0 else "b09c81") if absf(n.y)>0.5 else "524b47"
			shape(self,st.commit(),Vector3.ZERO,tint)
	for rect in [[-6.5,0,-4,4,0],[10.75,18,-1,7,5.4]]:
		for axis in [0,2]:
			for i in range(ceil(rect[axis]),int(rect[axis+1])):
				var a := Vector3(rect[0],rect[4]+0.006,rect[2])
				var b := Vector3(rect[1],rect[4]+0.006,rect[3])
				a[axis]=i
				b[axis]=i
				rod(self,a,b,0.006,"647f84")
	var low := vec(data.rope[0])
	var high := vec(data.rope[1])
	rod(self,low,high+Vector3.UP*0.52,0.041,"ffc46a")
	for i in 12:
		ball(self,low+Vector3.UP*(0.15+0.29*i),Vector3.ONE*0.123,"f6b95a")
	for i in 4:
		var p := high+Vector3.UP*0.02
		var d := Vector3(0.5,0,0.5).rotated(Vector3.UP,PI/2*i)
		if i==1 or i==2: rod(self,p+d,p+d.rotated(Vector3.UP,PI/2),0.025,"ffd080")
	add_child(path_marks)

func adventurer(color: String):
	var root := Node3D.new()
	add_child(root)
	ball(root,Vector3(0,0.025,0),Vector3(0.62,0.045,0.62),"1c3339")
	ball(root,Vector3(0,0.975,0),Vector3(0.50,0.73,0.36),color)
	box(root,Vector3(0,0.86,0),Vector3(0.48,0.095,0.37),"573d30")
	box(root,Vector3(0,1.08,-0.196),Vector3(0.36,0.42,0.17),"594433")
	ball(root,Vector3(0,1.47,0),Vector3(0.49,0.52,0.49),color)
	ball(root,Vector3(0,1.46,0.133),Vector3(0.397,0.32,0.252),"30292a")
	var limbs := []
	for side in [-1,1]:
		ball(root,Vector3(side*0.078,1.47,0.247),Vector3.ONE*0.045,"ffe9af")
		var hip := Node3D.new()
		root.add_child(hip)
		hip.position=Vector3(side*0.124,0.76,0)
		rod(hip,Vector3.ZERO,Vector3(0,-0.60,0),0.099,"2c3b4a")
		box(hip,Vector3(0,-0.63,0.04),Vector3(0.192,0.203,0.27),"392f2a")
		var shoulder := Node3D.new()
		root.add_child(shoulder)
		shoulder.position=Vector3(side*0.234,1.228,0)
		rod(shoulder,Vector3.ZERO,Vector3(0,-0.35,0),0.078,color)
		ball(shoulder,Vector3(0,-0.41,0.05),Vector3.ONE*0.16,"d9a685")
		limbs.append([hip,shoulder])
	crew.append([root,limbs])

func ui(c: Control, x: int, y: int, w: int, h: int, font: int, tint: String):
	hud.add_child(c)
	c.position = Vector2(x,y)
	c.size = Vector2(w,h)
	c.add_theme_font_size_override("font_size",font)
	c.add_theme_color_override("font_color",Color(tint))
	if c is Label: c.vertical_alignment=VERTICAL_ALIGNMENT_CENTER

func button(c: Button,x: int,w: int,fn: Callable):
	ui(c,x,644,w,44,17,"eff4f1")
	c.focus_mode = Control.FOCUS_NONE
	c.pressed.connect(fn)
	for state in ["normal","hover","pressed"]:
		var bg := StyleBoxFlat.new()
		bg.bg_color=Color("193342" if state=="normal" else "33606a")
		if c == play: bg.bg_color = Color("a9562c" if state=="normal" else "c97436")
		bg.set_corner_radius_all(7)
		c.add_theme_stylebox_override(state,bg)

func controls():
	add_child(hud)
	var title := Label.new()
	title.text="УСТЬЕ     /     ЛАБОРАТОРИЯ ПУТИ     02"
	ui(title,44,18,520,26,15,"74d5c9")
	ui(stage,42,45,715,48,30,"f2f2eb")
	var hint := Label.new()
	hint.text="ЛКМ  ·  вращение       Колесо  ·  масштаб       Пробел  ·  пауза"
	ui(hint,660,22,574,28,16,"a9c1c8")
	hint.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
	var desc := Label.new()
	desc.text="Щель  1 м       /       12 ступеней       /       Верёвка  3 м"
	ui(desc,678,54,556,28,17,"e3d2b4")
	desc.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
	ui(ruler,44,588,1010,38,16,"ffffff")
	ruler.step=0.01
	ruler.focus_mode=Control.FOCUS_NONE
	ruler.value_changed.connect(func(v): clock=v; running=false)
	ui(timer,1056,588,180,38,21,"ffca78")
	timer.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
	button(play,44,128,toggle)
	var restart := Button.new()
	restart.text="Сначала"
	button(restart,182,117,func(): clock=0;running=true)
	button(reverse_button,309,178,func(): select_clip(index ^ 1))
	button(team,497,150,func(): select_clip((index+2)%8))
	button(rate,657,108,func(): speed=1 if speed>=4 else speed*2)
	button(focus,775,204,func(): follow=not follow;zoom=1)
	var reset := Button.new()
	reset.text="Вернуть камеру"
	button(reset,989,247,func(): follow=false;zoom=1;pitch=0.61;yaw=0.085)

func toggle():
	if clock>=clip.duration: clock=0
	running=not running

func select_clip(id: int):
	index=id
	clip=clips[id]
	clock=0
	running=true
	ruler.max_value=clip.duration
	team.text="Отряд   ·   %d" % int(clip.count)
	reverse_button.text="Идти вперёд" if clip.reverse else "Идти обратно"
	for child in path_marks.get_children(): child.queue_free()
	for r in range(1,clip.route.size()):
		var a := vec(clip.route[r-1])
		var b := vec(clip.route[r])
		if (a.y<0.01 and b.y<0.01) or (a.y>5.39 and b.y>5.39):
			rod(path_marks,a+Vector3.UP*0.028,b+Vector3.UP*0.028,0.016,"d8c696")
	distances.clear()
	for i in 4:
		crew[i][0].visible=i<clip.count
		if i>=clip.count: continue
		var steps := [0.0]
		for k in range(1,clip.frames.size()):
			var frame: Array=clip.frames[k].p[i]
			steps.append(steps.back()+vec(frame).distance_to(vec(clip.frames[k-1].p[i])))
		distances.append(steps)

func _ready():
	clips=JSON.parse_string(FileAccess.get_file_as_string("res://tracks.json"))
	terrain()
	for color in COLORS: adventurer(color)
	var env := Environment.new()
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("e0edff")
	env.ambient_light_energy=0.37
	camera.environment=env
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect=Camera3D.KEEP_WIDTH
	add_child(camera)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-53,-32,0)
	sun.light_energy=0.61
	sun.shadow_enabled=true
	add_child(sun)
	controls()
	select_clip(0)
	if "--proof" in OS.get_cmdline_user_args(): proof()

func _unhandled_input(e):
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode==KEY_SPACE: toggle()
		if e.keycode==KEY_R: select_clip(index ^ 1)
	if e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
		yaw-=e.relative.x*0.006
		pitch=clampf(pitch+e.relative.y*0.006,0.12,1.54)
	if e is InputEventMouseButton and e.pressed:
		if e.button_index==MOUSE_BUTTON_WHEEL_UP: zoom=minf(zoom*1.12,4)
		if e.button_index==MOUSE_BUTTON_WHEEL_DOWN: zoom=maxf(zoom/1.12,0.6)

func _process(dt):
	if running:
		clock=minf(clip.duration,clock+dt*speed)
		if clock>=clip.duration: running=false
	var frames: Array=clip.frames
	var k := mini(int(clock*10),frames.size()-2)
	var alpha := clampf(clock*10-k,0,1)
	var center := Vector3.ZERO
	var stair := false
	var rope := false
	var file := false
	for i in int(clip.count):
		var a := vec(frames[k].p[i])
		var b := vec(frames[k+1].p[i])
		var p := a.lerp(b,alpha)
		var root: Node3D=crew[i][0]
		root.position=p
		center+=p/int(clip.count)
		var climb := p.y>2.401 and p.y<5.399
		stair=stair or (p.y>0.001 and p.y<=2.4)
		rope=rope or climb
		file=file or (p.x>=0 and p.x<7)
		var d := vec(frames[mini(frames.size()-1,k+2)].p[i])-vec(frames[maxi(0,k-2)].p[i])
		root.rotation.y=atan2(d.x,d.z) if Vector2(d.x,d.z).length()>0.01 else (-PI/2 if clip.reverse else PI/2)
		var stride := sin(lerpf(distances[i][k],distances[i][k+1],alpha)*5.5)*minf(d.length()*4,1)
		for j in 2:
			var s := stride*(1 if j==0 else -1)
			crew[i][1][j][0].rotation.x=0.43*s
			crew[i][1][j][1].rotation.x=0.48*(-s) - (2.35 if climb else 0.0)
	var target := (center+Vector3.UP*0.8) if follow else Vector3(5.75,2.7,1.9)
	camera.position=target+Vector3(sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch))*50
	camera.look_at(target)
	camera.size=(15.0 if follow else 29.0)/zoom
	timer.text="%.1f  /  %.1f с" % [clock,clip.duration]
	ruler.set_value_no_signal(clock)
	play.text="Пауза" if running else ("Повтор" if clock>=clip.duration else "Пуск")
	rate.text="× %d" % int(speed)
	focus.text="Весь путь" if follow else "Следить за отрядом"
	var state := "В зале"
	if file: state="Узкая щель"
	if stair: state="На ступенях"
	if rope: state="На верёвке"
	if clock>=clip.duration: state="Все прибыли"
	stage.text=("Б → А     " if clip.reverse else "А → Б     ")+state

func proof():
	for i in 8:
		select_clip(i)
		running=false
		clock=clip.duration*0.46
		await get_tree().process_frame
		await get_tree().process_frame
		if i==0:
			play.pressed.emit()
			assert(running)
			ruler.value=12.0
			assert(not running and is_equal_approx(clock,12.0))
			reverse_button.pressed.emit()
			assert(index==1)
			team.pressed.emit()
			assert(index==3)
			select_clip(0)
			clock=26.0
			running=false
			await get_tree().process_frame
			await get_tree().process_frame
			print("UI PASS")
		if i==0 and DisplayServer.get_name()!="headless":
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(OS.get_cmdline_user_args()[1])
		print("REPLAY ",i," ",stage.text," ",timer.text)
	get_tree().quit()
