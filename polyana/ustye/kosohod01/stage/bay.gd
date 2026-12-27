extends Node3D
## Studio coordinates are Godot metres. The sole parent scales both path and body.
const TIPS=["tip.R1","tip.R2","tip.R3","tip.R4","tip.L1","tip.L2","tip.L3","tip.L4"]
var cam:=Camera3D.new()
var holder:=Node3D.new()
var model:Node3D
var player:AnimationPlayer
var rig:Skeleton3D
var skin:MeshInstance3D
var strap:=MeshInstance3D.new()
var marker:=Node3D.new()
var field:=Node3D.new()
var plane:=MeshInstance3D.new()
var sun:=DirectionalLight3D.new()
var fill:=DirectionalLight3D.new()
var bounce:=DirectionalLight3D.new()
var env:=Environment.new()
var grip:Dictionary
var contacts:Dictionary
var tag:=""
var key:=""
var clip:=""
var scale_m:=1.
var act:=""
var base:=[]
var tips:=[]
var stage_mode:=""
var floor_mat:=ShaderMaterial.new()
var trim:=StandardMaterial3D.new()
var show_terrain:=false
var show_belt:=false
var instruction:=false
var show_area:=false
var cached:={}
var style:=""
var following:=false
var center:=Vector3.ZERO

func _ready():
    grip=JSON.parse_string(FileAccess.get_file_as_string("res://grip.json"))
    add_child(holder)
    add_child(cam)
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.keep_aspect=Camera3D.KEEP_HEIGHT
    cam.near=.025
    cam.far=90.
    cam.current=true
    cam.environment=env
    env.background_mode=Environment.BG_COLOR
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
    env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
    env.tonemap_white=5.
    env.ssao_enabled=true
    env.ssao_radius=.23
    env.ssao_intensity=1.38
    env.ssao_power=1.22
    env.ssao_detail=.75
    env.ssao_sharpness=.87
    for light in [sun,fill,bounce]:add_child(light)
    sun.shadow_enabled=true
    sun.shadow_bias=.015
    sun.shadow_normal_bias=.55
    sun.shadow_opacity=.75
    sun.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
    sun.directional_shadow_max_distance=36.
    sun.light_angular_distance=0.
    sun.shadow_blur=1.52
    fill.light_specular=.44
    bounce.light_specular=.65
    add_child(plane)
    plane.mesh=PlaneMesh.new()
    plane.mesh.size=Vector2(120,120)
    plane.position.y=-.0002
    floor_mat.shader=preload("res://ground.gdshader")
    floor_mat.set_shader_parameter("dirt",load("res://diff.jpg"))
    plane.material_override=floor_mat
    plane.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(field)
    add_child(marker)
    holder.add_child(strap)
    var box=BoxMesh.new()
    box.size=vec(grip.size)
    strap.mesh=box
    trim.albedo_color=Color("ad633b")
    trim.roughness=.91
    var leather=ShaderMaterial.new()
    leather.shader=preload("res://strap.gdshader")
    strap.material_override=leather
    dress()
    light_set(false)

func dress():
    var stone=StandardMaterial3D.new()
    stone.albedo_texture=load("res://diff.jpg")
    stone.roughness_texture=load("res://rough.jpg")
    stone.normal_enabled=true
    stone.normal_texture=load("res://nor_gl.jpg")
    stone.normal_scale=.78
    stone.ao_enabled=true
    stone.ao_texture=load("res://ao.jpg")
    stone.uv1_scale=Vector3.ONE*.245
    stone.uv1_triplanar=true
    stone.uv1_triplanar_sharpness=4.
    stone.uv1_world_triplanar=true
    stone.albedo_color=Color("ecd6c1")
    for j in range(-1,2):
        var rock=load("res://G03.glb").instantiate()
        field.add_child(rock)
        rock.position=Vector3(j*4.-.35,-.055,-1.69+.22*j)
        rock.rotation.y=deg_to_rad(5.+11*j)
        rock.scale=Vector3(1.-.095*j,.88,.82)
        for part in rock.find_children("*","MeshInstance3D",true,false):
            if "sweep" in part.name.to_lower():part.visible=false
            else:part.material_override=stone
    field.visible=false
    if FileAccess.file_exists("res://outline.json"):
        var points=JSON.parse_string(FileAccess.get_file_as_string("res://outline.json"))
        var st=SurfaceTool.new()
        st.begin(Mesh.PRIMITIVE_TRIANGLES)
        var a=Vector3(points[0][0],.014,points[0][1])
        for i in range(1,points.size()-1):
            st.add_vertex(a)
            st.add_vertex(Vector3(points[i][0],.014,points[i][1]))
            st.add_vertex(Vector3(points[i+1][0],.014,points[i+1][1]))
        var area=MeshInstance3D.new()
        marker.add_child(area)
        area.mesh=st.commit()
        var mat=StandardMaterial3D.new()
        mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
        mat.albedo_color=Color(.98,.49,.13,.43)
        mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
        mat.cull_mode=BaseMaterial3D.CULL_DISABLED
        area.material_override=mat
        area.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    marker.visible=false

func light_set(warm:bool):
    sun.position=Vector3(-4.65,4.7,2.52)
    fill.position=Vector3(3.,1.4,3.6)
    bounce.position=Vector3(1.3,2.,-3.)
    for light in [sun,fill,bounce]:light.look_at(Vector3.ZERO)
    env.background_color=Color("17242a") if not warm else Color("2d2423")
    env.ambient_light_color=Color("d4e4fb") if not warm else Color("b9cced")
    env.ambient_light_energy=.29 if not warm else .25
    sun.light_color=Color("fff0da") if not warm else Color("ffb664")
    sun.light_energy=1.47 if not warm else 1.91
    fill.light_color=Color("d5e0ff") if not warm else Color("ffd8a8")
    fill.light_energy=.29 if not warm else .25
    bounce.light_color=Color("fff0cd") if not warm else Color("a6cafe")
    bounce.light_energy=.73 if not warm else .74
    floor_mat.set_shader_parameter("warm",warm)
    if style in ["mask","chip"]:env.background_color=Color.BLACK

func vec(v):
    return Vector3(v[0],v[1],v[2])

func frame(data):
    return Transform3D(Basis(vec(data.across),vec(data.normal),vec(data.along)).orthonormalized(),vec(data.origin))

func mount(label:String):
    if label==tag:return
    if model:holder.remove_child(model)
    tag=label
    key=label.left(3)
    scale_m=1.5 if key=="K01" else 1.38
    contacts=JSON.parse_string(FileAccess.get_file_as_string("res://"+key+".json"))
    if not cached.has(tag):
        cached[tag]=load("res://"+tag+".glb").instantiate()
    model=cached[tag]
    holder.add_child(model)
    holder.scale=Vector3.ONE*scale_m
    rig=model.find_children("*","Skeleton3D",true,false)[0]
    player=model.find_children("*","AnimationPlayer",true,false)[0]
    player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    skin=model.find_children("*","MeshInstance3D",true,false)[0]
    skin.extra_cull_margin=2.
    base.clear()
    tips.clear()
    for i in skin.mesh.get_surface_count():
        var m=skin.mesh.surface_get_material(i)
        assert(m.albedo_texture and m.normal_texture)
        base.append(m)
    for k in TIPS:tips.append([rig.find_bone(k),vec(contacts[k].local)])
    style=""
    clip=""

func material_set(kind:String):
    if kind==style:return
    style=kind
    for i in base.size():
        var m=base[i].duplicate()
        if kind in ["mask","clay","normals","light"]:
            m.albedo_texture=null
            m.albedo_color=Color("ac9f8d")
            m.vertex_color_use_as_albedo=false
        if kind in ["clay","mask","color","light","flat","noNormals","chip"]:
            m.normal_enabled=false
        if kind in ["clay","mask","color","normals","flat","noOrm","chip"]:
            m.ao_enabled=false
            m.roughness_texture=null
            m.roughness=.77
            m.metallic=0.
            m.metallic_texture=null
        if kind in ["mask","color","chip"]:m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
        if kind=="mask":m.albedo_color=Color.WHITE
        if kind=="chip":
            m.albedo_color=Color.WHITE
            m.albedo_texture=load("res://chip.png")
        skin.set_surface_override_material(i,m if kind!="pbr" else null)
    var solid=kind in ["mask","chip"]
    sun.visible=not solid
    fill.visible=not solid
    bounce.visible=not solid
    if solid:env.background_color=Color.BLACK
    else:env.background_color=Color("2d2423") if floor_mat.get_shader_parameter("warm") else Color("17242a")
    env.tonemap_mode=Environment.TONE_MAPPER_LINEAR if solid or kind=="color" else Environment.TONE_MAPPER_FILMIC
    env.ssao_enabled=not solid and kind!="color"

func at_time(kind:String,t:float):
    var label=("K01" if kind=="Ambush" else "F01" if key=="K01" else "F03")+"_"+kind
    if label!=clip:
        clip=label
        assert(player.has_animation(clip))
        player.play(clip,0.)
    var duration=player.get_animation(clip).length
    t=clamp(t,0.,duration)
    player.seek(t,true)
    player.advance(0.)
    var s=t/duration
    var dx=-.32*s if kind=="Sidestep" else (-.32*.4*(s-.333333333333*s*s*s) if kind=="Brake" else 0.)
    model.position=Vector3(dx,0.,0.)
    center=model.global_position
    var world=rig.global_transform
    var pads=PackedVector3Array()
    for k in tips:pads.append(world*(rig.get_bone_global_pose(k[0])*k[1]))
    floor_mat.set_shader_parameter("pads",pads)
    floor_mat.set_shader_parameter("center",center)
    for k in ["palm","finger"]:
        floor_mat.set_shader_parameter(k,world*rig.get_bone_global_pose(rig.find_bone(k+".R")).origin)
    strap.visible=show_belt and kind=="Snatch" and t>=.36 and t<=1.43 and style!="mask"
    if strap.visible:
        if t>=.7 and t<=35./30.:
            strap.transform=rig.get_bone_global_pose(rig.find_bone("palm.R"))*frame(grip.bone_local)
        else:
            var u=clampf(t*60.,0.,96.)
            var p=mini(95,int(u))
            strap.transform=frame(grip.poses[p].strip).interpolate_with(frame(grip.poses[p+1].strip),u-p)
    marker.visible=show_area and key=="K01" and kind=="Ambush" and style!="mask"
    field.visible=show_terrain and style not in ["mask","chip"]
    floor_mat.set_shader_parameter("bank",field.visible)
    floor_mat.set_shader_parameter("river",key=="F03")

func camera_set(focus:Vector3,az:float,el:float,span:float):
    var x=deg_to_rad(az)
    var y=deg_to_rad(el)
    cam.size=span
    cam.position=focus+Vector3(sin(x)*cos(y),sin(y),cos(x)*cos(y))*12.
    cam.look_at(focus)
    plane.visible=el>=0 and style not in ["mask","chip"]

func shot(d:Dictionary):
    mount(d.tag)
    light_set(d.get("warm",false))
    style=""
    material_set(d.get("mat","pbr"))
    show_belt=d.get("belt",false)
    show_terrain=d.get("bank",false)
    show_area=d.get("area",false)
    at_time(d.act,d.t)
    camera_set(vec(d.at),d.az,d.el,d.span)

func _exit_tree():
    for instance in cached.values():
        if is_instance_valid(instance) and not instance.is_inside_tree():instance.free()
