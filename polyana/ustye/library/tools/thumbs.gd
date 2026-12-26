extends SceneTree
# Load each GLB from memory. All editor state goes to the private test project.
var world=Node3D.new()
var camera=Camera3D.new()
var output
var failures=[]
var counts=[]
func _initialize():
    call_deferred("test")

func sun(angles,hue,energy):
    var beam=DirectionalLight3D.new()
    beam.rotation_degrees=angles
    beam.light_color=Color(hue)
    beam.light_energy=energy
    world.add_child(beam)

func test():
    var args=OS.get_cmdline_user_args()
    output=args[1]
    var jobs=JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    root.transparent_bg=true
    root.msaa_3d=Viewport.MSAA_4X
    root.add_child(world)
    world.add_child(camera)
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    camera.current=true
    camera.near=.04
    camera.far=290.
    var sky=WorldEnvironment.new()
    sky.environment=Environment.new()
    var env=sky.environment
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("202930")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("c7d7e5")
    env.ambient_light_energy=.55
    env.tonemap_mode=Environment.TONE_MAPPER_ACES
    env.tonemap_exposure=.76
    env.ssao_enabled=true
    env.ssao_radius=.46
    env.ssao_power=1.35
    env.ssao_intensity=2.
    env.ssao_light_affect=.55
    world.add_child(sky)
    sun(Vector3(-52.,-117.,0.),"fff1db",1.58)
    sun(Vector3(-27.,51.,0.),"bed7ff",1.04)
    sun(Vector3(-16.,121.,0.),"ffdfab",.28)
    for job in jobs:
        await draw_model(job)
    var report=FileAccess.open(output+"/report.json",FileAccess.WRITE)
    report.store_string(JSON.stringify({"version":Engine.get_version_info().string,"counts":counts,"errors":failures},"\t"))
    report.close()
    print("RESULT ", "PASS" if failures.is_empty() else "FAIL"," ",counts.size()," / ",jobs.size()," ",failures)
    world.free()
    quit(0 if failures.is_empty() and counts.size()==jobs.size() else 1)

func draw_model(job):
    var gltf=GLTFDocument.new()
    var state=GLTFState.new()
    state.handle_binary_image=GLTFState.HANDLE_BINARY_EMBED_AS_UNCOMPRESSED
    var e=gltf.append_from_buffer(FileAccess.get_file_as_bytes(job.path),"",state)
    if e!=OK:
        failures.append([job.id,"read",e])
        return
    var node=gltf.generate_scene(state,60)
    if not node:
        failures.append([job.id,"empty"])
        return
    world.add_child(node)
    var players=node.find_children("*","AnimationPlayer",true,false)
    if job.has("action") and job.action!="":
        if players.size()!=1 or not players[0].has_animation(job.action):
            failures.append([job.id,"action"])
            node.free()
            return
        var control=players[0]
        control.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
        control.play(job.action)
        control.seek(job.sec,true)
    var meshes=node.find_children("*","MeshInstance3D",true,false)
    if node is MeshInstance3D:meshes.append(node)
    for snap in 2:await process_frame
    var yaw=deg_to_rad(job.yaw)
    var pitch=deg_to_rad(job.tilt)
    var view=Vector3(sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch))
    camera.position=view*85.
    camera.look_at(Vector3.ZERO)
    var basis=camera.global_basis.inverse()
    var first=true
    var bb=AABB()
    var faces=0
    for mesh in meshes:
        if not mesh.visible:continue
        mesh.extra_cull_margin=10.
        var geo=mesh.mesh
        if mesh.skin and mesh.get_node_or_null(mesh.skeleton) is Skeleton3D:
            var sample=mesh.bake_mesh_from_current_skeleton_pose()
            if sample:geo=sample
        for j in geo.get_surface_count():
            var a=geo.surface_get_arrays(j)
            faces+=int((a[Mesh.ARRAY_INDEX].size() if a[Mesh.ARRAY_INDEX]!=null else a[Mesh.ARRAY_VERTEX].size())/3.)
            if job.style=="clay":
                var mat=StandardMaterial3D.new()
                mat.albedo_color=Color("8b8b94")
                mat.roughness=.72
                mesh.set_surface_override_material(j,mat)
            elif a[Mesh.ARRAY_COLOR]!=null:
                var current=mesh.mesh.surface_get_material(j)
                if not current or (current is BaseMaterial3D and not current.albedo_texture):
                    var mat=StandardMaterial3D.new()
                    mat.vertex_color_use_as_albedo=true
                    mat.roughness=.76
                    mat.cull_mode=BaseMaterial3D.CULL_DISABLED
                    mesh.set_surface_override_material(j,mat)
            for x in a[Mesh.ARRAY_VERTEX]:
                var pt=basis*(mesh.global_transform*x)
                if first:
                    bb=AABB(pt,Vector3.ZERO)
                    first=false
                else:bb=bb.expand(pt)
    if first or maxf(bb.size.x,bb.size.y)<=.001:
        failures.append([job.id,"bounds"])
        node.free()
        return
    camera.size=maxf(bb.size.y,bb.size.x*.75)*1.162
    camera.position=view*85.+camera.global_basis*bb.get_center()
    for i in 4:await process_frame
    await RenderingServer.frame_post_draw
    var img=root.get_texture().get_image()
    var err=img.save_png(output+"/"+job.name+".png")
    if err!=OK or img.get_size()!=Vector2i(640,480) or faces!=job.triangles:
        failures.append([job.id,"image",err,faces,job.triangles])
    counts.append({"id":job.id,"name":job.name,"sha256":job.sha256,"triangles":faces,"size":camera.size,"pose":job.action})
    print("THUMB ",job.id," ",faces)
    node.free()
