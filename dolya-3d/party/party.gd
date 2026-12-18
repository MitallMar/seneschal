extends Node3D
const MODELS=[preload("res://party/guard.glb"),preload("res://party/scout.glb"),preload("res://party/mage.glb")]
var sight:=preload("res://party/sight.gd").new()
var viewport:=SubViewport.new()
var eye:=Camera3D.new()
var screen:=MeshInstance3D.new()
var outline:=ShaderMaterial.new()
var actors:Array[Node3D]=[]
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
	outline.shader=preload("res://party/outline.gdshader")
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
	select(0)

func select(index:int):
	chosen=index
	ring.position=actors[index].position+Vector3.UP*.055
	outline.set_shader_parameter("selected",.25*(index+1))

func sync(cam:Camera3D):
	viewport.size=get_window().size
	eye.transform=cam.global_transform
	eye.size=cam.size
	screen.visible=enabled
