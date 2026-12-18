extends Node3D
# Each outcrop uses one mesh with two faceted surfaces, stone and mineral.
var rng:=RandomNumberGenerator.new()
var body:=MeshInstance3D.new()
var rim:=ShaderMaterial.new()
var lamp:OmniLight3D
var height:=0.0

func build(kind:int, seed_id:int):
	rng.seed=seed_id+378
	add_child(body)
	var shade:=MeshInstance3D.new()
	shade.mesh=PlaneMesh.new()
	shade.mesh.size=Vector2(1.95,1.67)
	shade.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shade.position.y=.045
	var mat_shadow:=ShaderMaterial.new()
	mat_shadow.shader=preload("res://party/shadow.gdshader")
	shade.material_override=mat_shadow
	add_child(shade)
	var mesh:=ArrayMesh.new()
	var stone:=SurfaceTool.new()
	stone.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 23:
		var a:=rng.randf()*TAU
		var r:=rng.randf_range(.04,.66)
		var radius:=rng.randf_range(.10,.24) if r<.42 else rng.randf_range(.04,.12)
		var p:=Vector3(cos(a),0,sin(a))*r
		var h:=radius*(.6 if kind==3 else rng.randf_range(.9,1.8))
		var hue:=Color("344250").lerp(Color("877e72"),rng.randf())
		_spire(stone,p,radius,h,a,.14,hue,false)
	stone.generate_normals()
	stone.commit(mesh)
	var mat:=StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo=true
	mat.roughness=.88
	mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	mesh.surface_set_material(0,mat)
	var gems:=SurfaceTool.new()
	gems.begin(Mesh.PRIMITIVE_TRIANGLES)
	var hue:Color=[Color("48f5f2"),Color("7fa4ff"),Color("93d9ed"),Color("69dfed"),Color("87939e"),Color("93d9ed")][kind]
	var count:int=[12,10,5,14,6,5][kind]
	for i in count:
		var a:=float(i)*2.399
		var f:=float(i)/count
		var p:=Vector3(cos(a),0,sin(a))*sqrt(f)*.45
		var h:=float([1.37,.89,.38,.29,.26,.38][kind])*(1.-.52*f)*rng.randf_range(.82,1.12)
		if kind==1: p.z*=.32
		if kind in [2,4,5]: p.y=.12
		if kind==3: p*=1.33
		var tilt:=rng.randf_range(.35,1.18) if kind==3 else .15+f*.79
		_spire(gems,p,h*.17+.018,h,a,tilt,hue,true)
		height=maxf(height,p.y+h*cos(tilt))
	gems.generate_normals()
	gems.commit(mesh)
	var glass:=StandardMaterial3D.new()
	glass.vertex_color_use_as_albedo=true
	glass.roughness=.13
	glass.metallic=.23
	glass.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
	glass.albedo_color=Color(1,1,1,.91)
	glass.emission_enabled=true
	glass.emission=hue
	glass.emission_energy_multiplier=float([.34,.22,.04,.22,0.,.04][kind])
	mesh.surface_set_material(1,glass)
	body.mesh=mesh
	rim.shader=preload("res://finds/rim.gdshader")
	if kind in [0,1,3]:
		lamp=OmniLight3D.new()
		lamp.light_color=hue
		lamp.position.y=.53
		lamp.light_energy=.75 if kind==0 else .34
		lamp.omni_range=2.2
		add_child(lamp)

func highlight(on:bool):
	if on!=(body.material_overlay!=null): body.material_overlay=rim if on else null

func exhaust():
	body.set_surface_override_material(1,body.mesh.surface_get_material(0))
	body.scale.y=.25
	height=.25
	if lamp: lamp.visible=false

func _spire(st:SurfaceTool,p:Vector3,r:float,h:float,angle:float,tilt:float,tone:Color,gem:bool):
	var basis:=Basis(Vector3.UP,angle)*Basis(Vector3.RIGHT,tilt)
	var tip:=p+basis*Vector3(0,h,0)
	var base:=PackedVector3Array()
	var ring:=PackedVector3Array()
	for i in 6:
		var a:=TAU*i/6.
		var v:=Vector3(cos(a),0,sin(a))*r
		base.append(p+basis*(v-Vector3.UP*.075))
		ring.append(p+basis*(v*(.91 if gem else .8)+Vector3.UP*h*(.76 if gem else rng.randf_range(.29,.83))))
	for i in 6:
		var col:=tone.darkened(rng.randf_range(.0,.44))
		var foot:=col.darkened(.68 if gem else .24)
		var top:=col.lightened(.48 if gem else .06)
		_tri(st,base[i-1],ring[i],ring[i-1],foot,col,col)
		_tri(st,base[i-1],base[i],ring[i],foot,foot,col)
		_tri(st,ring[i-1],ring[i],tip,top,col,top.lightened(.32))

func _tri(st:SurfaceTool,a:Vector3,b:Vector3,c:Vector3,x:Color,y:Color,z:Color):
	st.set_color(x)
	st.add_vertex(a)
	st.set_color(y)
	st.add_vertex(b)
	st.set_color(z)
	st.add_vertex(c)
