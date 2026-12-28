extends SceneTree
const Capture=preload("res://godot_capture.gd")

func _initialize():
    start.call_deferred()

func start():
    var folder=OS.get_cmdline_user_args()[0]
    if DirAccess.dir_exists_absolute(folder) or DirAccess.make_dir_absolute(folder)!=OK:
        quit(2)
        return
    var spec=JSON.parse_string(FileAccess.get_file_as_string("res://board.json"))
    var vp=SubViewport.new()
    vp.size=Vector2i(spec.size[0],spec.size[1])
    vp.world_3d=World3D.new()
    vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    root.add_child(vp)
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color.BLACK
    vp.world_3d.environment=env
    var cam=Camera3D.new()
    cam.name="Control"
    vp.add_child(cam)
    cam.current=true
    cam.keep_aspect=Camera3D.KEEP_WIDTH
    var mat=StandardMaterial3D.new()
    mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    var ids=[]
    for i in spec.markers_m.size():
        var ob=MeshInstance3D.new()
        ob.name="Marker"+str(i)
        ids.append(str(ob.name))
        ob.mesh=QuadMesh.new()
        ob.mesh.size=Vector2.ONE*spec.edge_m
        ob.material_override=mat
        vp.add_child(ob)
        var v=spec.markers_m[i]
        ob.position=Vector3(v[0],v[2],-v[1])
        ob.rotation.y=-deg_to_rad(spec.yaw)
    for kind in ["perspective","orthographic"]:
        var p=spec.camera_m
        cam.position=Vector3(p[0],p[2],-p[1])
        cam.rotation.y=-deg_to_rad(spec.yaw)
        if kind=="perspective":cam.set_perspective(spec.hfov,0.1,100)
        else:cam.set_orthogonal(spec.ortho_width_m,0.1,100)
        for suffix in ["","_repeat","_offset","_restored"]:
            if suffix=="_offset":
                cam.h_offset=0.25
            if suffix=="_restored" and not Capture.restore(cam,folder+"/"+kind+".png"):
                quit(3)
                return
            for i in 4: await RenderingServer.frame_post_draw
            var take=kind+suffix
            var meta=Capture.snapshot(cam,spec.name,folder.get_file()+"-"+take,0,0.0,{"light":"unshaded","exposure":null,"post":"off","warmup":4,"lod":null},ids)
            if not Capture.save(folder+"/"+take+".png",vp.get_texture().get_image(),meta):
                quit(4)
                return
    print("CAPTURE_OK ",folder.get_file())
    quit(0)
