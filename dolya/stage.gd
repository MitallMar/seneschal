extends Node3D
## Presentation of the cavern. The game clock is supplied by the controller.
var plan: Dictionary
var water: ShaderMaterial
var fires: Array = []
var motes: MultiMesh
var floating: Array = []
var lights: Array = []
var key_light: DirectionalLight3D
var clock := 0.0
var finish_light: OmniLight3D
var doors: Array = []
var stones: Array = []
var lit := [false,false]
var open := 0.0
var tap := 0.0
var tap_pos := Vector2.ZERO
var tap_color := Color.WHITE

static func point(p: Array) -> Vector2:
	return Vector2(p[0],p[1])

static func at(p: Vector2, height := 0.0) -> Vector3:
	return Vector3(p.x,height,p.y)

func material(color: Color, glow := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color=color
	m.roughness=0.78
	if glow>0:
		m.emission_enabled=true
		m.emission=color
		m.emission_energy_multiplier=glow
	return m

func tint(root: Node) -> void:
	for node in root.find_children("*","MeshInstance3D",true,false):
		for s in node.mesh.get_surface_count():
			var m: StandardMaterial3D = node.mesh.surface_get_material(s)
			if not m: continue
			m.cull_mode=BaseMaterial3D.CULL_DISABLED
			m.vertex_color_use_as_albedo=true
			m.vertex_color_is_srgb=true
			var glow := 0.0
			match m.resource_name:
				"Wick": glow=2.8
				"Deepglass": glow=.63
				"Dew": glow=.32
			if glow>0:
				m.emission_enabled=true
				m.emission_operator=BaseMaterial3D.EMISSION_OP_MULTIPLY
				m.emission=Color.WHITE
				m.emission_energy_multiplier=glow

func setup(data: Dictionary) -> void:
	plan=data
	tint($Hall)
	var env_node := WorldEnvironment.new()
	var env := Environment.new()
	env_node.environment=env
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("132133")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("a3c6f5")
	env.ambient_light_energy=.50
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure=.99
	env.tonemap_white=4.4
	env.ssao_enabled=true
	env.ssao_radius=1.12
	env.ssao_intensity=3.0
	env.ssao_power=1.68
	env.ssao_detail=.88
	env.ssao_light_affect=.76
	env.glow_enabled=true
	env.glow_intensity=.55
	env.glow_strength=1.2
	env.glow_bloom=.075
	env.glow_hdr_threshold=1.2
	env.glow_blend_mode=Environment.GLOW_BLEND_MODE_ADDITIVE
	env.adjustment_enabled=true
	env.adjustment_saturation=1.08
	env.adjustment_contrast=1.05
	add_child(env_node)
	key_light=DirectionalLight3D.new()
	add_child(key_light)
	key_light.light_color=Color("ffeacf")
	key_light.light_energy=1.15
	key_light.rotation_degrees=Vector3(-48,-53,0)
	key_light.shadow_enabled=true
	key_light.directional_shadow_max_distance=86
	key_light.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
	key_light.shadow_bias=.085
	key_light.shadow_normal_bias=1.27
	key_light.light_angular_distance=2.0
	var rim := DirectionalLight3D.new()
	add_child(rim)
	rim.rotation_degrees=Vector3(-24,150,0)
	rim.light_color=Color("73ceff")
	rim.light_energy=.79
	rim.light_specular=.38
	for c in data.crystals:
		var s: float=c[2]
		lamp(at(point(c),1.26*s),Color("2dfff2"),2.4*s,3.6*s)
	var pool_lamp := lamp(Vector3(0,1.2,0),Color("33e6ef"),1.25,7)
	pool_lamp.omni_attenuation=.66
	make_lake()
	for i in plan.fires.size():
		var p := at(point(plan.fires[i]),.36 if i==0 else 1.34)
		make_fire(p,1.03 if i>0 else .8)
	for i in plan.beacons.size():
		var p := at(point(plan.beacons[i]),1.64)
		var crystal=diamond(p,Color("d89b55"),.23,1.3)
		var source=lamp(p+Vector3.UP*.4,Color("ffd685"),.94,3.27)
		stones.append([crystal,source])
	for i in [-1,1]:
		var leaf: MeshInstance3D=MeshInstance3D.new()
		var slab:=BoxMesh.new()
		slab.size=Vector3(1.77,3.26,.37)
		leaf.mesh=slab
		leaf.material_override=material(Color("223641"))
		leaf.position=Vector3(1.34+i*.89,1.61,-10.51)
		add_child(leaf)
		doors.append(leaf)
	finish_light=lamp(Vector3(1.34,2.27,-9.6),Color("a1ffe7"),0,6.8)

func lamp(p: Vector3,c: Color,energy: float,radius: float) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.position=p
	l.light_color=c
	l.light_energy=energy
	l.omni_range=radius
	l.omni_attenuation=1.3
	l.light_specular=.56
	add_child(l)
	return l


func make_lake() -> void:
	var plane := PlaneMesh.new()
	plane.size=Vector2(12,10)
	var node := MeshInstance3D.new()
	node.mesh=plane
	node.position=Vector3(0,-.116,0)
	water=ShaderMaterial.new()
	water.shader=load("res://art/lake.gdshader")
	var edges := PackedVector2Array()
	for p in plan.pool: edges.append(point(p))
	water.set_shader_parameter("outline",edges)
	node.material_override=water
	node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)

func diamond(p: Vector3,c: Color,sz: float,glow: float) -> MeshInstance3D:
	var geom := CylinderMesh.new()
	geom.top_radius=0
	geom.bottom_radius=1
	geom.height=2
	geom.radial_segments=5
	geom.rings=0
	var obj := MeshInstance3D.new()
	obj.mesh=geom
	obj.position=p
	obj.material_override=material(c,glow)
	obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	obj.scale=Vector3(sz,sz*1.6,sz)
	add_child(obj)
	return obj

func make_fire(p: Vector3,s: float) -> void:
	var l := lamp(p+Vector3.UP*.51,Color("ff993f"),4.6,5.08)
	var tongues := []
	for i in 6:
		var obj:=diamond(p,Color("ff8029") if i%2 else Color("ffcb56"),.14*s,3.8)
		tongues.append(obj)
	fires.append([p,s,l,tongues])

func animate(dt: float, flags: Array) -> void:
	clock+=dt
	water.set_shader_parameter("clock",clock)
	for i in fires.size():
		var p: Vector3=fires[i][0]
		var s: float=fires[i][1]
		var t:=clock*4+i*43
		fires[i][2].light_energy=5.1+.32*sin(t*4.31)+.17*cos(t*5)
		for j in 6:
			var obj: MeshInstance3D=fires[i][3][j]
			var a:=j*2.311+t*.24
			var h: float=s*(.285+.114*sin(t*2.53+j*1.1))
			obj.position=p+Vector3(cos(a)*.166*s,h*.72,sin(a)*.166*s)
			obj.scale=Vector3(.153*s,h,.153*s)
			obj.rotation=Vector3(.17*sin(a),a,.29*sin(a+t))
	for i in flags.size():
		var crystal: MeshInstance3D=stones[i][0]
		crystal.rotation.y=clock+i
		crystal.position.y=1.84+.083*sin(clock*2.2+i)
		if flags[i]!=lit[i]:
			lit[i]=flags[i]
			crystal.material_override=material(Color("80ffe3") if flags[i] else Color("d89b55"),3.64 if flags[i] else 1.3)
			stones[i][1].light_color=Color("50ffdb") if flags[i] else Color("ffcd70")
			stones[i][1].light_energy=5.84 if flags[i] else 1.1
	open=move_toward(open,1.0 if flags.all(func(v):return v) else 0.0,dt*.94)
	for i in 2:
		doors[i].position.x=1.34+(i*2-1)*(.89+1.86*open)
	finish_light.light_energy=7*open

