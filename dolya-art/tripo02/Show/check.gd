extends SceneTree
# Cold load of the four jacket study scenes, no dependency on imported GLB files.
func _initialize():
    run.call_deferred()
func run():
    var scene=Node3D.new()
    root.add_child(scene)
    var first:Mesh
    var i=0
    var textures=[]
    for label in ["Ochre","Madder","Moss","Indigo"]:
        var node=load("res://Wardrobe/"+label+".tscn").instantiate()
        scene.add_child(node)
        var material=node.material_override
        assert(material.get_shader_parameter("pattern")==i)
        if i==0:
            first=node.mesh
            for key in ["fabric","ridges","surface"]:
                var tex=material.get_shader_parameter(key)
                assert(tex!=null)
                textures.append(tex)
                print(key," ",tex.get_size())
        assert(first==node.mesh)
        assert(textures[0]==material.get_shader_parameter("fabric"))
        assert(textures[1]==material.get_shader_parameter("ridges"))
        assert(textures[2]==material.get_shader_parameter("surface"))
        node.position=Vector3(0,0,(1.5-i)*1.038)
        node.rotation_degrees.y=15
        i+=1
    var cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.size=1.30
    var env=Environment.new()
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
    cam.environment=env
    scene.add_child(cam)
    cam.position=Vector3(4.,.70,0)
    cam.look_at(Vector3(0,.468,0))
    cam.current=true
    for s in [[Vector3(3,3.8,-3.6),"ffe2bb",1.33],[Vector3(3.2,.73,3.9),"d7e3ff",.52],[Vector3(-2.2,2.1,1.92),"fbe7c9",1.82]]:
        var l=DirectionalLight3D.new()
        scene.add_child(l)
        l.light_color=Color(s[1])
        l.light_energy=s[2]
        l.position=s[0]
        l.look_at(Vector3.ZERO)
    for j in 12:await process_frame
    await RenderingServer.frame_post_draw
    var out=OS.get_cmdline_user_args()[0]
    var error=root.get_texture().get_image().save_png(out)
    print("SHARED ",i," ",first.surface_get_array_index_len(0)/3," ",error)
    quit(error)
