extends Node3D
const MODELS=[preload("res://party/guard.glb"),preload("res://party/scout.glb"),preload("res://party/mage.glb")]
const Selection=preload("res://party/selection.gd")
var sight:=preload("res://party/sight.gd").new()
var viewport:=SubViewport.new()
var eye:=Camera3D.new()
var screen:=MeshInstance3D.new()
var outline:=ShaderMaterial.new()
var actors:Array[Node3D]=[]
var proxies:Array[Node3D]=[]
var rings:Array[MeshInstance3D]=[]
var all:=true
var picked:=[true,true,true]
var march:=preload("res://party/march.gd").new()
var ring:=MeshInstance3D.new()
var chosen:=0
var enabled:=true

func setup(world,cam:Camera3D):
	viewport.own_world_3d=true
	viewport.use_hdr_2d=true
	viewport.transparent_bg=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	add_child(viewport)
	viewport.add_child(eye)
	eye.projection=cam.projection
	eye.far=cam.far
	eye.near=cam.near
	eye.environment=Environment.new()
	eye.environment.background_mode=Environment.BG_COLOR
	eye.environment.background_color=Color.BLACK
	var cells:=[Vector2i(102,58),Vector2i(100,56),Vector2i(103,60)]
	for i in 3:
		var actor:Node3D=MODELS[i].instantiate()
		add_child(actor)
		actors.append(actor)
		var cell:Vector2i=cells[i]
		var p:Vector3=world._on_floor(Vector3(cell.x+.5,0,cell.y+.5)*2.5)
		actor.position=p-Vector3.UP*.045
		actor.rotation.y=[1.82,2.55,1.42][i]
		var proxy:=actor.duplicate()
		viewport.add_child(proxy)
		proxies.append(proxy)
		var tag:=ShaderMaterial.new()
		tag.shader=preload("res://party/mask.gdshader")
		tag.set_shader_parameter("actor",.25*(i+1))
		for node in proxy.find_children("*","MeshInstance3D",true,false):
			node.material_override=tag
			node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for node in actor.find_children("*","MeshInstance3D",true,false):
			for s in node.mesh.get_surface_count():
				var mat:StandardMaterial3D=node.mesh.surface_get_material(s)
				mat.vertex_color_use_as_albedo=true
				mat.vertex_color_is_srgb=false
				mat.cull_mode=BaseMaterial3D.CULL_DISABLED
		var shadow:=MeshInstance3D.new()
		shadow.mesh=PlaneMesh.new()
		shadow.mesh.size=Vector2(1.7,1.24)
		shadow.position.y=.045
		shadow.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var shade:=ShaderMaterial.new()
		shade.shader=preload("res://party/shadow.gdshader")
		shadow.material_override=shade
		actor.add_child(shadow)
	ring.mesh=TorusMesh.new()
	ring.mesh.inner_radius=.73
	ring.mesh.outer_radius=.77
	ring.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var gold:=StandardMaterial3D.new()
	gold.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	gold.albedo_color=Color("ffcc60")
	ring.material_override=gold
	add_child(ring)
	outline.shader=Selection.outline_shader()
	outline.set_shader_parameter("actors",viewport.get_texture())
	outline.render_priority=10
	screen.mesh=QuadMesh.new()
	screen.mesh.size=Vector2(2,2)
	screen.material_override=outline
	screen.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	screen.ignore_occlusion_culling=true
	screen.extra_cull_margin=3000
	add_child(screen)
	add_child(sight)
	sight.setup(world,actors)
	rings.append(ring)
	for i in 2:
		var extra:=ring.duplicate()
		add_child(extra)
		rings.append(extra)
	march.setup(self)
	select(-1)

func select(index:int):
	picked=[false,false,false]
	if index<0:
		picked=[true,true,true]
		chosen=0
	else:
		chosen=clampi(index,0,2)
		picked[chosen]=true
	_apply()

# Keep a non-empty subset from the marquee. Returns whether the selection changed.
func pick(ids_now:Array)->bool:
	var wanted:=[false,false,false]
	for i in ids_now:
		if i>=0 and i<3: wanted[i]=true
	if not wanted.has(true) or wanted==picked: return false
	picked=wanted
	if not picked[chosen]:
		for i in 3:
			if picked[i]:
				chosen=i
				break
	_apply()
	return true

func _apply():
	all=picked[0] and picked[1] and picked[2]
	refresh()
	outline.set_shader_parameter("selected",Vector4(1. if all else 0.,1. if picked[0] else 0.,1. if picked[1] else 0.,1. if picked[2] else 0.))

func ids()->Array:
	var selected:=[]
	for i in 3:
		if picked[i]: selected.append(i)
	return selected

func refresh():
	var center:=Vector3.ZERO
	for i in 3:
		rings[i].visible=picked[i]
		rings[i].position=actors[i].position+Vector3.UP*.075
		center+=actors[i].position/3.
	if not all or center.distance_to(actors[0].position)>9.:
		center=actors[chosen].position
	sight.anchor=Vector2(center.x,center.z)
	sight.fog.set_shader_parameter("center",sight.anchor)

func sync(cam:Camera3D):
	viewport.size=get_window().size
	eye.transform=cam.global_transform
	eye.size=cam.size
	screen.visible=enabled
