extends Node3D
## Target queues are laid out in the horizontal XZ plane, in metres.
const NAMES:=["Страж","Разведчик","Маг"]
const MODELS:=["guard","scout","mage"]
const TINT:=[Color("ff9766"),Color("89e3a1"),Color("c4a4ff")]
const SPEED:=3.88
var index:int
var model:Node3D
var coat:Node3D
var limbs:Array=[]
var phase:=0.0
var gait:=0.0
var pace:=0.0
var direction:=Vector2.DOWN
var trail
var route:=PackedVector2Array()
var goals:Array[Vector2]=[]
var pos:=Vector2.ZERO
var offset:=Vector2.ZERO
var step_distance:=0.0
var commands_done:=0
var starts: Array=[]
var ring:MeshInstance3D
var shadow:MeshInstance3D

func setup(i:int, stage, map, p:Vector2) -> void:
	index=i
	trail=map
	model=load("res://art/%s.glb" % MODELS[i]).instantiate()
	add_child(model)
	stage.tint(model)
	coat=model.find_child("Coat*",true,false)
	for suffix in ["West","East"]:
		limbs.append([model.find_child("Hip"+suffix+"*",true,false),model.find_child("Boot"+suffix+"*",true,false),model.find_child("Sleeve"+suffix+"*",true,false)])
		starts.append(limbs[-1][1].position)
	for node in model.find_children("*","MeshInstance3D",true,false):
		node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	ring=MeshInstance3D.new()
	var torus:=TorusMesh.new()
	torus.inner_radius=.59
	torus.outer_radius=.65
	torus.rings=52
	torus.ring_segments=6
	ring.mesh=torus
	ring.position.y=.054
	ring.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ring)
	set_focus(true)
	shadow=MeshInstance3D.new()
	var disk:=PlaneMesh.new()
	disk.size=Vector2(1.48,1.12)
	shadow.mesh=disk
	var shade:=ShaderMaterial.new()
	shade.shader=preload("res://art/shadow.gdshader")
	shadow.material_override=shade
	shadow.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shadow.position.y=.029
	add_child(shadow)
	reset(p)

func set_focus(selected:bool) -> void:
	var m:=StandardMaterial3D.new()
	m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color=TINT[index] if selected else TINT[index].darkened(.48)
	m.emission_enabled=selected
	m.emission=TINT[index]
	m.emission_energy_multiplier=.72
	ring.material_override=m
	ring.scale=Vector3.ONE*(1.0 if selected else .78)

func reset(p:Vector2) -> void:
	pos=p
	offset=Vector2.ZERO
	commands_done=0
	step_distance=0
	gait=0
	phase=index*1.6
	pace=0
	cancel()
	direction=Vector2([.39,-.07,.59][index],.85).normalized()
	model.rotation.y=atan2(direction.x,direction.y)
	position=Vector3(pos.x,trail.height(pos),pos.y)
	animate(0.0,0.0)

func cancel() -> void:
	route.clear()
	goals.clear()
	pace=0

func destination() -> Vector2:
	return goals[-1] if not goals.is_empty() else pos

func order(goal:Vector2,append:bool,occupied:Array) -> bool:
	var start:=destination() if append else pos
	var path:PackedVector2Array=trail.approach(start,goal,occupied)
	if path.is_empty():return false
	if not append:cancel()
	goals.append(path[-1])
	route.append_array(path)
	return true

func predict(dt:float) -> Vector2:
	if route.is_empty():return pos
	pace=move_toward(pace,SPEED,dt*16)
	return pos.move_toward(route[0],dt*pace)

func walk(toward:Vector2,dt:float,t:float) -> void:
	var walked:=pos.distance_to(toward)
	if walked>.0001:
		direction=pos.direction_to(toward)
		pos=toward
		model.rotation.y=lerp_angle(model.rotation.y,atan2(direction.x,direction.y),1-exp(-dt*13))
	if not route.is_empty() and pos.distance_to(route[0])<.021:
		pos=route[0]
		route.remove_at(0)
		if not goals.is_empty() and pos.is_equal_approx(goals[0]):
			goals.pop_front()
			commands_done+=1
	step_distance+=walked
	phase+=walked*4.8
	position=Vector3(pos.x,trail.height(pos),pos.y)
	gait=move_toward(gait,1.0 if walked>.0001 else 0.0,dt*8.15)
	animate(dt,t)

func animate(_dt:float,t:float) -> void:
	var idle:=sin(2.42*t+index*2.7)*(1-gait)
	var wave:=sin(phase)*gait
	coat.position.y=.948+.015*idle+.048*absf(wave)
	coat.rotation.y=wave*.077
	coat.rotation.x=.066*gait
	for i in 2:
		var s:=1.0 if i==0 else -1.0
		var knee:=maxf(0.0,cos(phase)*s)*gait
		var theta:=s*wave*.56+.24*knee
		var hip:Node3D=limbs[i][0]
		var boot:Node3D=limbs[i][1]
		var arm:Node3D=limbs[i][2]
		hip.rotation.x=-theta
		var d:Vector3=starts[i]-hip.position
		boot.position=hip.position+d.rotated(Vector3.RIGHT,-theta)
		boot.rotation.x=-theta+.68*knee
		arm.position.y=1.259+.037*absf(wave)+.011*idle
		arm.rotation.x=wave*s*(.21 if i==0 or index==2 else .348)+idle*.035

