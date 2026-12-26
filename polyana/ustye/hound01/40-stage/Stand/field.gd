extends Node3D
## A flat, surveyed centre. Scenery stays outside the camera test paths.
var cam:Camera3D
var key:DirectionalLight3D
var rim:DirectionalLight3D
var bounce:DirectionalLight3D
var lamp:OmniLight3D
var env:Environment
var stage:Node3D
var ground:ShaderMaterial
var studio=false
var warm=false
var span=2.2
var azimuth=220.
var tilt=25.
var focus=Vector3(0.,.55,0.)
var stone_mats={}

func beam(hue,energy,angles):
    var sun=DirectionalLight3D.new()
    add_child(sun)
    sun.light_color=Color(hue)
    sun.light_energy=energy
    sun.rotation_degrees=angles
    return sun

func build():
    var sky=WorldEnvironment.new()
    env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("1f272e")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_energy=.64
    env.ambient_light_color=Color("c2d0e7")
    env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
    env.tonemap_mode=Environment.TONE_MAPPER_ACES
    env.tonemap_exposure=.72
    env.ssao_enabled=true
    env.ssao_radius=.41
    env.ssao_power=1.36
    env.ssao_intensity=1.9
    env.ssao_light_affect=.44
    sky.environment=env
    add_child(sky)
    cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.near=.15
    cam.far=118.
    add_child(cam)
    cam.current=true
    key=beam("fff0da",2.0,Vector3(-49.,-124.,0.))
    key.shadow_enabled=true
    key.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
    key.directional_shadow_max_distance=90.
    key.shadow_bias=.024
    key.shadow_normal_bias=1.08
    key.light_angular_distance=.06
    key.shadow_blur=1.55
    rim=beam("afd2fc",1.24,Vector3(-25.,42.,0.))
    bounce=beam("ffe8d6",.33,Vector3(-18.,146.,0.))
    lamp=OmniLight3D.new()
    lamp.light_color=Color("ffb765")
    lamp.light_energy=2.74
    lamp.omni_range=7.8
    lamp.shadow_enabled=true
    lamp.shadow_normal_bias=.52
    lamp.light_size=.062
    add_child(lamp)
    var slab=MeshInstance3D.new()
    var plane=PlaneMesh.new()
    plane.size=Vector2(185,185)
    slab.mesh=plane
    slab.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    ground=ShaderMaterial.new()
    ground.shader=preload("res://floor.gdshader")
    for slot in [["sand","gravelly_sand_diff"],["coarse","rocky_trail_diff"],["sn","gravelly_sand_nor_gl"],["cn","rocky_trail_nor_gl"],["grain","rocky_trail_rough"]]:
        ground.set_shader_parameter(slot[0],load("res://materials/"+slot[1]+"_1k.jpg"))
    slab.material_override=ground
    add_child(slab)
    stage=Node3D.new()
    add_child(stage)
    bank()
    set_light(false)
    camera()

func rock(tag,pos:Vector3,yaw:float,dims:Vector3):
    var obj:Node3D=load("res://geology/"+tag+".glb").instantiate()
    stage.add_child(obj)
    obj.position=pos
    obj.scale=dims
    obj.rotation.y=deg_to_rad(yaw)
    for mesh in obj.find_children("*","MeshInstance3D",true,false):
        for i in mesh.mesh.get_surface_count():
            var src=mesh.mesh.surface_get_material(i)
            var k=src.resource_name+str(src.albedo_color)
            if not stone_mats.has(k):
                var mat=ShaderMaterial.new()
                mat.shader=preload("res://strata.gdshader")
                mat.set_shader_parameter("face",load("res://art/rock_face_03/rock_face_03_diff_1k.jpg"))
                mat.set_shader_parameter("grain",load("res://materials/rocky_trail_rough_1k.jpg"))
                mat.set_shader_parameter("pigment",src.albedo_color*Color(.41,.54,.67))
                mat.set_shader_parameter("mica",src.metallic)
                stone_mats[k]=mat
            mesh.set_surface_override_material(i,stone_mats[k])

func bank():
    var rng=RandomNumberGenerator.new()
    rng.seed=43591
    for side in [-1,1]:
        for j in range(-7,8):
            var x=side*rng.randf_range(10.4,12.4) + .96*sin(1.5*j)
            var z=j*4.05
            var yaw=side*(-90.)+rng.randf_range(-12.,12.)
            var y=rng.randf_range(.85,1.92)
            var tag=["G01","G05","G03","G06","G01","G02"][rng.randi_range(0,5)]
            rock(tag,Vector3(x,-.071,z),yaw,Vector3(1.31,y,1.22))
            rock("G01" if j%3 else "G05",Vector3(x+side*2.7,-.12,z+1.6),yaw+12.,Vector3(1.42,2.72,2.58))
            if abs(j)<4:
                rock("G02" if j%2 else "G03", Vector3(x-side*rng.randf_range(1.9,3.8),-.04,z-.8),yaw+22.,Vector3(.68,.57,.53))
    for j in [-1,1]:
        for i in range(-2,3):
            rock("G03" if i%2 else "G01",Vector3(i*5.,-.09,j*16.),j*180.+rng.randf_range(-25.,25.) if j==1 else 12.,Vector3(1.38,1.6,1.4))

func set_light(torch:bool):
    warm=torch
    lamp.visible=torch
    key.light_color=Color("c1d5ed" if torch else "fff1e0")
    key.light_energy=.77 if torch else 1.26
    rim.light_energy=.61 if torch else .74
    bounce.light_energy=.14 if torch else .27
    env.ambient_light_energy=.37 if torch else .48

func set_cove(on:bool):
    studio=on
    stage.visible=not on
    ground.set_shader_parameter("studio",on)

func camera():
    cam.size=span
    cam.near=40. if span<6. else 12.
    cam.far=54. if span<6. else 86.
    if tilt<24.:cam.far=100.
    key.directional_shadow_max_distance=cam.far
    var pitch=deg_to_rad(tilt)
    var yaw=deg_to_rad(azimuth)
    var v=Vector3(sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch))
    var up=Vector3.UP if abs(tilt)<89.999 else Vector3(-sin(yaw),0.,-cos(yaw))
    cam.position=focus+v*47.
    cam.look_at(focus,up)
    lamp.position=focus+Vector3(-1.5,2.2,-1.23)
    ground.set_shader_parameter("focus",Vector2(focus.x,focus.z))

func look(at:Vector3,size_m:float,yaw:float,down:float=-1.):
    focus=at
    span=size_m
    azimuth=yaw
    tilt=down if down>=0. else (49. if size_m==16. else (54. if size_m==32. else 25.))
    camera()

func projected_height():
    return cam.unproject_position(focus).distance_to(cam.unproject_position(focus+Vector3.UP*1.75))

func stand_in(id:String):
    var prop:Node3D=load("res://actors/"+id+".glb").instantiate()
    add_child(prop)
    var mat=ShaderMaterial.new()
    mat.shader=preload("res://actors/skin.gdshader")
    var min_y=INF
    var max_y=-INF
    for mesh in prop.find_children("*","MeshInstance3D",true,false):
        mesh.material_override=mat
        for i in mesh.mesh.get_surface_count():
            for vert in mesh.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
                var pt=mesh.global_transform*vert
                min_y=minf(min_y,pt.y)
                if mesh.name=="Head":max_y=maxf(max_y,pt.y)
    prop.scale=Vector3.ONE*(.895 if id=="hound" else 1.75/(max_y-min_y))
    prop.position.y=-min_y*prop.scale.y
    return prop
