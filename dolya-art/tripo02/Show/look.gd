extends SceneTree
# Standalone offline photo stage. Inputs are ordinary GLBs from plain.py.
var scene:Node3D
var cam:Camera3D
var center:Vector3
var height:float
var dest:String
var key:String
var meshes=[]
var matlist=[]
var env=Environment.new()
func _initialize():
    shoot.call_deferred()
func lamp(pos:Vector3,col:String,w:float):
    var light=DirectionalLight3D.new()
    scene.add_child(light)
    light.light_color=Color(col)
    light.light_energy=w
    light.position=pos
    light.look_at(Vector3.ZERO)
    if pos.y>2.9:
        light.shadow_enabled=true
        light.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
        light.directional_shadow_max_distance=7.0
        light.shadow_normal_bias=.58
        light.shadow_bias=.015
func view(label:String,angle:float,tilt:float,scale:float,up=0.0):
    var t=deg_to_rad(angle)
    var a=deg_to_rad(tilt)
    var target=center+Vector3.UP*up*height
    cam.size=height*scale
    cam.position=target+Vector3(cos(t)*cos(a),sin(a),sin(t)*cos(a))*3.4
    cam.look_at(target)
    for i in 7:await process_frame
    await RenderingServer.frame_post_draw
    var buffer=root.get_texture().get_image()
    var path=dest.path_join(key+"_"+label+".png")
    if buffer.save_png(path)!=OK:push_error("image not saved")
    print("SHOT ",path)
func shoot():
    var args=OS.get_cmdline_user_args()
    var file=args[0]
    dest=args[1]
    key=file.get_file().get_basename()
    var doc=GLTFDocument.new()
    var state=GLTFState.new()
    if doc.append_from_file(file,state)!=OK:
        quit(1)
        return
    scene=Node3D.new()
    root.add_child(scene)
    var actor=doc.generate_scene(state)
    scene.add_child(actor)
    var bbox:AABB
    for m in actor.find_children("*","MeshInstance3D",true,false):
        var box=m.global_transform*m.get_aabb()
        if meshes.is_empty():bbox=box
        else:bbox=bbox.merge(box)
        meshes.append(m)
        for j in m.mesh.get_surface_count():
            var mat=m.mesh.surface_get_material(j) as StandardMaterial3D
            if mat!=null and not mat in matlist:
                matlist.append(mat)
                if mat.albedo_texture==null:mat.albedo_color=Color("958a79")
                print("SHADER ",mat.resource_name," tex=",mat.albedo_texture!=null," normal=",mat.normal_enabled," rough=",mat.roughness_texture!=null," metal=",mat.metallic_texture!=null)
    print("TOTAL ",meshes.size()," ",bbox)
    if meshes.is_empty():
        quit(2)
        return
    center=bbox.get_center()
    height=bbox.size.y
    cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.far=9
    cam.near=.04
    cam.environment=env
    scene.add_child(cam)
    cam.current=true
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("222728")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("ccd9e5")
    env.ambient_light_energy=.39
    env.ssao_enabled=true
    env.ssao_radius=.088
    env.ssao_intensity=2.35
    env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
    env.tonemap_exposure=.85
    lamp(Vector3(3,3.8,-3.6),"ffe2bb",1.33)
    lamp(Vector3(3.2,.73,3.9),"d7e3ff",.52)
    lamp(Vector3(-2.2,2.1,1.92),"fbe7c9",1.82)
    await view("front",18,5,1.14)
    await view("back",201,6,1.14)
    if key.begins_with("coat"):
        await view("portrait",22,3,.43,.315)
        await view("cargo",162,12,.48,.20)
    if key.begins_with("jacket"):
        await view("weave",-24,9,.55,.215)
    if key.begins_with("pack"):
        await view("straps",127,17,1.28)
    if key.begins_with("jacket") and args.has("dyes"):
        var samples=[]
        for m in meshes:
            for i in m.mesh.get_surface_count():
                var src=m.mesh.surface_get_material(i) as StandardMaterial3D
                var dye=ShaderMaterial.new()
                dye.shader=load("res://dye.gdshader")
                dye.set_shader_parameter("garment_space",m.global_transform)
                dye.set_shader_parameter("pivot",center)
                dye.set_shader_parameter("height",height)
                dye.set_shader_parameter("fabric",src.albedo_texture)
                dye.set_shader_parameter("surface",src.roughness_texture)
                dye.set_shader_parameter("ridges",src.normal_texture)
                dye.set_shader_parameter("has_relief",src.normal_enabled)
                dye.set_shader_parameter("has_pbr",src.roughness_texture!=null)
                m.set_surface_override_material(i,dye)
                samples.append(dye)
        if args.has("save"):
            assert(meshes.size()==1 and samples.size()==1)
            var lib="res://Wardrobe/"
            DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(lib))
            var dye=samples[0]
            for p in ["fabric","surface","ridges"]:
                var tex=dye.get_shader_parameter(p)
                if tex!=null:
                    var dst=lib+p+".res"
                    assert(ResourceSaver.save(tex,dst,ResourceSaver.FLAG_COMPRESS)==OK)
                    tex.take_over_path(dst)
            var base=meshes[0].mesh
            base.surface_set_material(0,null)
            assert(ResourceSaver.save(base,lib+"Jacket.res",ResourceSaver.FLAG_COMPRESS)==OK)
            base.take_over_path(lib+"Jacket.res")
            for k in 4:
                var label=["Ochre","Madder","Moss","Indigo"][k]
                dye.set_shader_parameter("pattern",k)
                var variant=dye.duplicate(false)
                var path=lib+label+".tres"
                assert(ResourceSaver.save(variant,path)==OK)
                variant.take_over_path(path)
                var single=MeshInstance3D.new()
                single.name=label
                single.mesh=base
                single.transform=meshes[0].global_transform
                single.material_override=variant
                var pack=PackedScene.new()
                assert(pack.pack(single)==OK)
                assert(ResourceSaver.save(pack,lib+label+".tscn")==OK)
                single.free()
        for k in 4:
            for d in samples:d.set_shader_parameter("pattern",k)
            await view("dye"+str(k),18,5,1.14)
            await view("lining"+str(k),201,6,1.14)
    print("STAGE_OK")
    quit()
