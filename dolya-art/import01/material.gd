extends SceneTree
# Diagnostic only. One static mesh, identical transforms and exposure between captures.
var model: MeshInstance3D
var input: StandardMaterial3D
var camera: Camera3D
var out: String
var original: Material

func _initialize():
    go.call_deferred()

func go():
    var arg := OS.get_cmdline_user_args()
    assert(arg.size() >= 1)
    out = arg[0]
    var mode := arg[1] if arg.size()>1 else "initial"
    var headless := DisplayServer.get_name() == "headless"
    var instance: Node3D = load("res://gate.glb").instantiate()
    root.add_child(instance)
    model = instance.find_children("*","MeshInstance3D",true,false)[0]
    original = model.get_active_material(0)
    input = load("res://from_mcp.tres") as StandardMaterial3D
    var names := []
    for t in [input.albedo_texture,input.normal_texture,input.roughness_texture,input.ao_texture]:
        assert(t != null)
        names.append(t.resource_path)
    var arrays := model.mesh.surface_get_arrays(0)
    var bench := {
        "name":model.name,"ext":original.resource_path,
        "uv":arrays[Mesh.ARRAY_TEX_UV] != null,
        "mcp_textures":names,"mcp_normal_enabled":input.normal_enabled,
        "mcp_ao_enabled":input.ao_enabled,"mcp_triplanar":input.uv1_triplanar,
        "mcp_world_projection":input.uv1_world_triplanar,
        "display":DisplayServer.get_name(),"method":RenderingServer.get_current_rendering_method()
    }
    print("READ_BACK ",JSON.stringify(bench))
    print("GEOMETRY ",model.get_aabb()," transform ",model.global_transform)
    if mode == "initial" or mode == "original":
        assert(original.resource_path == "res://slate.tres")
    else:
        assert(original.resource_path == "res://calibrated.tres")
        var m := original as StandardMaterial3D
        assert(m.normal_enabled and m.ao_enabled and m.uv1_triplanar and m.uv1_world_triplanar)
        assert(m.albedo_texture and m.normal_texture and m.roughness_texture and m.ao_texture)
        print("EXTERNAL ",model.name," ",m.resource_path," maps=4 normal=",m.normal_enabled," ao=",m.ao_enabled," triplanar=",m.uv1_triplanar)
    if headless:
        print("CHECK_OK ",mode)
        quit(0)
        return
    var world := Environment.new()
    world.background_mode = Environment.BG_COLOR
    world.background_color = Color("1e2428")
    world.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    world.ambient_light_color = Color("ccd6e2")
    world.ambient_light_energy = .41
    world.ssao_enabled=true
    world.ssao_radius=1.1
    world.ssao_intensity=2.1
    world.tonemap_mode = Environment.TONE_MAPPER_FILMIC
    world.tonemap_exposure=1.23
    camera = Camera3D.new()
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    camera.size=13.
    camera.environment=world
    root.add_child(camera)
    var bounds := model.global_transform * model.get_aabb()
    var target := bounds.get_center() + Vector3.UP*.15
    camera.position=target+Vector3(10,14,34)
    camera.look_at(target)
    var ground := MeshInstance3D.new()
    var mesh := PlaneMesh.new()
    mesh.size=Vector2(200,200)
    ground.mesh=mesh
    var floor_mat := StandardMaterial3D.new()
    floor_mat.albedo_color=Color("34393b")
    floor_mat.roughness=.91
    ground.material_override=floor_mat
    root.add_child(ground)
    var sun := DirectionalLight3D.new()
    sun.light_energy=1.45
    sun.light_color=Color("f6eadb")
    sun.shadow_enabled=true
    sun.directional_shadow_max_distance=70
    sun.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
    root.add_child(sun)
    sun.position=Vector3(-8,9,4)
    sun.look_at(Vector3.ZERO)
    var rim := DirectionalLight3D.new()
    rim.light_color=Color("b4d7f0")
    rim.light_energy=.78
    root.add_child(rim)
    rim.position=Vector3(1,3,-7)
    rim.look_at(Vector3.ZERO)
    if mode != "initial":
        var same := original as StandardMaterial3D
        assert(same != null)
        for tex in [same.albedo_texture,same.normal_texture,same.roughness_texture,same.ao_texture]:
            var levels: int = tex.get_image().get_mipmap_count()
            print("MIP ",tex.resource_path," ",levels)
            assert((levels>0) == (mode=="mips"))
        await angles(mode,target)
        if mode=="mips":
            # Isolated viewport, no changes to project defaults.
            root.texture_mipmap_bias=-.5
            await angles("bias05",target)
            root.texture_mipmap_bias=-1.
            await angles("bias10",target)
            root.texture_mipmap_bias=0.
            var angled := same.duplicate() as StandardMaterial3D
            angled.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
            await angles("aniso",target,angled)
            camera.size=13.
            camera.position=target+Vector3(10,14,34)
            camera.look_at(target)
            world.tonemap_exposure=.92
            world.ambient_light_energy=.21
            world.ambient_light_color=Color("98acc8")
            ground.material_override.albedo_color=Color("202329")
            sun.light_color=Color("b1c9df")
            sun.light_energy=.7
            sun.position=Vector3(-8,7,1)
            sun.look_at(Vector3.ZERO)
            rim.light_color=Color("a3c4db")
            rim.light_energy=1.28
            var lamp := OmniLight3D.new()
            lamp.light_color=Color("ffc379")
            lamp.light_energy=2.3
            lamp.omni_range=8.
            lamp.shadow_enabled=true
            lamp.position=Vector3(-3.85,2.1,5.1)
            root.add_child(lamp)
            await shot("light",null)
        print("PROBE_OK ",mode)
        quit()
        return
    await shot("01_slate",null)
    await shot("02_mcp",input)
    var mapped := input.duplicate() as StandardMaterial3D
    mapped.uv1_triplanar=true
    mapped.uv1_world_triplanar=true
    mapped.uv1_triplanar_sharpness=4.
    mapped.uv1_scale=Vector3.ONE*.245
    await shot("03_mapped",mapped)
    var normal := mapped.duplicate() as StandardMaterial3D
    normal.normal_enabled=true
    await shot("04_normal",normal)
    var fixed := normal.duplicate() as StandardMaterial3D
    fixed.ao_enabled=true
    await shot("05_complete",fixed)
    assert(ResourceSaver.save(fixed,"res://calibrated.tres")==OK)
    var readback := ResourceLoader.load("res://calibrated.tres","",ResourceLoader.CACHE_MODE_IGNORE) as StandardMaterial3D
    assert(readback.ao_enabled and readback.normal_enabled and readback.uv1_world_triplanar)
    var torch := OmniLight3D.new()
    torch.light_color=Color("ffb065")
    torch.light_energy=12
    torch.omni_range=10
    torch.shadow_enabled=true
    torch.position=Vector3(-2,1.8,4.2)
    root.add_child(torch)
    await shot("06_warm",readback)
    print("PROBE_OK")
    quit()

func angles(label:String,target:Vector3,mat:Material=null):
    camera.size=13.
    camera.position=target+Vector3(10,14,34)
    camera.look_at(target)
    await shot(label+"_close",mat)
    for preset in [[16.0,49.0],[32.0,54.0]]:
        var a: float = deg_to_rad(preset[1])
        camera.size=preset[0]
        var direction := Vector3(.3,0,1).normalized()
        camera.position=target+(direction*cos(a)+Vector3.UP*sin(a))*40.
        camera.look_at(target)
        var basename := label+"_"+str(int(preset[0]))
        # Half a screen pixel at 800 x 600. Vertical span is the orthographic size.
        var offset := camera.global_basis.x*(camera.size/1200.0)
        await shot(basename,mat)
        camera.global_position+=offset
        await shot(basename+"_step",mat)

func shot(label:String, material:Material):
    model.material_override=material
    for i in 6:
        await process_frame
    await RenderingServer.frame_post_draw
    var frame := root.get_texture().get_image()
    var status := frame.save_png(out.path_join(label+".png"))
    assert(status==OK)
    print(label," ",frame.get_size())
