extends SceneTree
# Standalone Rig01 and prop inspection. No game project, editor, input or user settings.
const CLIPS = ["Bend", "Turn", "Watch", "Block", "Walk", "Climb"]
var folder: String
var request: Dictionary
var cam: Camera3D
var figure: Node3D
var clay := StandardMaterial3D.new()
var variants := {}
var mounts := []
var shots := {}
var checks := {}

func _initialize():
    go.call_deferred()

func model(name):
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    var err = doc.append_from_file(folder.path_join(name), state)
    if err != OK:
        push_error(name)
        quit(2)
        return null
    return doc.generate_scene(state, 60, false, false)

func setup():
    var env := Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color("283437")
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color("d4e5ee")
    env.ambient_light_energy = 0.58
    clay.albedo_color = Color("d0bfa5")
    clay.roughness = 0.75
    var world := WorldEnvironment.new()
    world.environment = env
    root.add_child(world)
    for it in [[Vector3(-42,-50,0),1.05,"ffebcc"],[Vector3(-22,130,0),0.9,"ffe7bd"],[Vector3(-62,38,0),0.42,"d8e6ff"]]:
        var lamp := DirectionalLight3D.new()
        lamp.rotation_degrees = it[0]
        lamp.light_energy = it[1]
        lamp.light_color = Color(it[2])
        root.add_child(lamp)
    cam = Camera3D.new()
    cam.projection = Camera3D.PROJECTION_ORTHOGONAL
    root.add_child(cam)
    cam.current = true

func pose():
    figure = model("body.glb")
    root.add_child(figure)
    var sk: Skeleton3D = figure.find_children("*","Skeleton3D",true,false)[0]
    var anim: AnimationPlayer = figure.find_children("*","AnimationPlayer",true,false)[0]
    anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    checks.clips = {}
    for clip in CLIPS:
        checks.clips[clip] = anim.get_animation(clip).length
        anim.play(clip)
        anim.seek(checks.clips[clip] * .5, true)
        anim.advance(0)
    anim.play(request.clip)
    anim.seek(request.frame / 60.0, true)
    anim.advance(0)
    sk.force_update_all_bone_transforms()
    var spec = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("bind.json")))
    checks.mounts = {}
    for side in [".R", ".L"]:
        var idx = sk.find_bone("Sleeve" + side)
        var a = spec.mounts_m[side]
        var b = Transform3D(Vector3(a[0][0],a[2][0],-a[1][0]),Vector3(a[0][2],a[2][2],-a[1][2]),
                Vector3(-a[0][1],-a[2][1],a[1][1]), Vector3(a[0][3],a[2][3],-a[1][3]))
        var rest = sk.get_bone_global_rest(idx)
        var tf = sk.global_transform * sk.get_bone_global_pose(idx) * rest.affine_inverse() * b
        mounts.append(tf)
        checks.mounts[side] = [tf.origin.x, tf.origin.y, tf.origin.z]

func camera_at(target, size, az, el):
    var a = deg_to_rad(az)
    var e = deg_to_rad(el)
    cam.size = size
    cam.position = target + Vector3(sin(a)*cos(e),sin(e),cos(a)*cos(e))*6.0
    cam.look_at(target)

func snap(key, kind, neutral=false, visible_body=true, solo=false):
    for k in variants:
        for i in variants[k].size():
            var ob = variants[k][i]
            ob.visible = k == kind and (not solo or i == 0)
            if not ob.visible:
                continue
            ob.transform = Transform3D.IDENTITY if solo or mounts.is_empty() else mounts[i]
            for mesh in ob.find_children("*","MeshInstance3D",true,false):
                mesh.material_override = clay if neutral else null
    if figure:
        figure.visible = visible_body
    var tf = cam.global_transform
    shots[key] = {"size":cam.size, "transform":str(tf), "mesh":kind, "neutral":neutral, "body":visible_body and figure != null}
    if request.capture:
        await process_frame
        await RenderingServer.frame_post_draw
        var image = root.get_texture().get_image()
        if image.save_png(folder.path_join(key + ".png")) != OK:
            push_error(key)
            quit(2)

func go():
    folder = ProjectSettings.globalize_path("res://")
    request = JSON.parse_string(FileAccess.get_file_as_string("res://request.json"))
    setup()
    if request.body:
        pose()
    checks.triangles = {}
    for name in ["steel", "steel_lod", "special", "special_lod"]:
        var ob = model(name + ".glb")
        root.add_child(ob)
        var mesh = ob.find_children("*","MeshInstance3D",true,false)[0]
        var indices = mesh.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX]
        checks.triangles[name] = indices.size() / 3
        variants[name] = [ob]
        if figure:
            var other = ob.duplicate()
            root.add_child(other)
            variants[name].append(other)
    var isolated_center = Vector3(0,request.center,0)
    var field = request.size
    if request.kit:
        isolated_center = Vector3.ZERO
    if request.frame_kit:
        # Frame the pair once. An explicit field locks the origin across kits.
        var bounds = AABB()
        var first = true
        for key in ["steel","steel_lod"]:
            var mesh = variants[key][0].find_children("*","MeshInstance3D",true,false)[0]
            var box = mesh.global_transform * mesh.get_aabb()
            bounds = box if first else bounds.merge(box)
            first = false
        isolated_center = bounds.get_center()
        field = max(.01,bounds.size.length()*1.08)
    camera_at(isolated_center,field,17,14)
    await snap("detail","steel",false,false,true)
    await snap("neutral","steel",true,false,true)
    await snap("special","special",false,false,true)
    await snap("lod","steel_lod",false,false,true)
    camera_at(isolated_center,field,197,14)
    await snap("reverse","steel",false,false,true)
    if figure:
        for i in 2:
            var name = ["right","left"][i]
            camera_at(mounts[i]*Vector3(0,.121,0),.48,[-76,74][i],12)
            await snap(name,"steel")
            await snap(name+"_neutral","steel",true)
            await snap(name+"_off","")
            await snap(name+"_inside","steel",false,false)
        var target = Vector3(0,1.42,.84) if request.clip=="Climb" else Vector3(0,1.04,0)
        camera_at(target,3.45 if request.clip=="Climb" else 2.68,-42,8)
        await snap("body","steel")
        await snap("body_off","")
        for size in [16,32]:
            camera_at(target,size,-30,49 if size==16 else 54)
            await snap("field"+str(size),"steel_lod")
            await snap("field"+str(size)+"_off","")
    var file = FileAccess.open("res://observations.json",FileAccess.WRITE)
    file.store_string(JSON.stringify({"version":Engine.get_version_info().string,"views":shots,"checks":checks},"  "))
    file.close()
    print("WORKSHOP_GODOT_OK ",shots.size())
    quit()
