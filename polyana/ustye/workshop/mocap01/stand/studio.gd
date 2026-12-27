extends SubViewportContainer
const Actor=preload("res://actor.gd")
const Floor=preload("res://floor.gdshader")
var vp:SubViewport
var scene:Node3D
var cam:Camera3D
var hound:Node3D
var floor_mat:ShaderMaterial
var heads=PackedVector3Array()
var parents=PackedInt32Array()
var bind_index={}
var root_pos:Vector3
var reference_dir:Vector3
var accent:Color
var ground:MeshInstance3D
var key:DirectionalLight3D
var fill:DirectionalLight3D
var edge:DirectionalLight3D
var ghost:Node3D

func light_at(v:Vector3,tone:Color,energy:float,shadow:bool)->DirectionalLight3D:
    var sun=DirectionalLight3D.new()
    sun.light_color=tone
    sun.light_energy=energy
    sun.shadow_enabled=shadow
    sun.shadow_bias=.015
    sun.shadow_normal_bias=.25
    sun.directional_shadow_max_distance=13.
    sun.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
    sun.light_angular_distance=0.
    scene.add_child(sun)
    sun.position=v
    sun.look_at(Vector3.ZERO,Vector3.UP)
    return sun

func setup(library:Dictionary,book:Dictionary,tint:Color):
    accent=tint
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    stretch=true
    vp=SubViewport.new()
    vp.own_world_3d=true
    vp.msaa_3d=Viewport.MSAA_4X
    vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    add_child(vp)
    scene=Node3D.new()
    vp.add_child(scene)
    cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.near=.04
    cam.far=240.
    scene.add_child(cam)
    cam.current=true
    var e=Environment.new()
    e.background_mode=Environment.BG_COLOR
    e.background_color=Color("657680")
    e.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    e.ambient_light_color=Color("d4e4f5")
    e.ambient_light_energy=.79
    e.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
    e.tonemap_mode=Environment.TONE_MAPPER_ACES
    e.tonemap_exposure=.81
    e.ssao_enabled=true
    e.ssao_radius=.145
    e.ssao_intensity=2.1
    e.ssao_light_affect=.55
    cam.environment=e
    key=light_at(Vector3(3.,5.,-2.),Color("ffe1b9"),2.15,true)
    fill=light_at(Vector3(-2.,1.,-1.),Color("b2d8fa"),.55,false)
    edge=light_at(Vector3(-1.,1.,4.),Color("ffe9c2"),1.35,false)
    ground=MeshInstance3D.new()
    ground.mesh=PlaneMesh.new()
    ground.mesh.size=Vector2(190.,190.)
    floor_mat=ShaderMaterial.new()
    floor_mat.shader=Floor
    ground.material_override=floor_mat
    ground.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    ground.position.y=-.002
    scene.add_child(ground)
    hound=Actor.new()
    scene.add_child(hound)
    hound.setup(library,book)
    heads.resize(32)
    for i in 32:
        var bone=hound.sk.find_bone(library.bones[i])
        bind_index[library.bones[i]]=i
        var pa=hound.sk.get_bone_parent(bone)
        parents.append(-1 if pa<0 else library.bones.find(str(hound.sk.get_bone_name(pa))))
    return self

func light_profile(warm:bool):
    key.light_color=Color("ffbb78") if warm else Color("ffe1b9")
    key.light_energy=1.5 if warm else 2.15
    edge.light_color=Color("ff9845") if warm else Color("ffe9c2")
    cam.environment.ambient_light_energy=.42 if warm else .79

func sample(frame:float,show_ref:bool):
    var route=hound.seek(frame)
    if show_ref and not ghost:
        ghost=Actor.new()
        scene.add_child(ghost)
        ghost.setup(hound.index,hound.book)
        var m=ShaderMaterial.new()
        m.shader=preload("res://ghost.gdshader")
        ghost.mesh.material_override=m
        ghost.mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    if ghost:
        ghost.visible=show_ref
        if show_ref:
            ghost.load_track(hound.clip,hound.mode,"ref")
            ghost.seek(frame)
    root_pos=route.origin
    reference_dir=route.basis*Vector3.FORWARD
    var sk=hound.sk
    for j in 32:
        var id=sk.find_bone(hound.index.bones[j])
        heads[j]=sk.global_transform*sk.get_bone_global_pose(id).origin
    floor_mat.set_shader_parameter("origin",root_pos)

func place(centre:Vector3,az:float,pitch:float,span:float,field:bool):
    var dir=Vector3(sin(az)*cos(pitch),sin(pitch),cos(az)*cos(pitch))
    cam.position=centre+dir*(45. if field else 5.)
    cam.look_at(centre,Vector3.UP)
    cam.size=span
    key.directional_shadow_max_distance=80. if field else 13.
    ground.visible=pitch>.01

func projected(points:PackedVector3Array)->PackedVector2Array:
    var result=PackedVector2Array()
    for p in points:result.append(position+cam.unproject_position(p))
    return result
