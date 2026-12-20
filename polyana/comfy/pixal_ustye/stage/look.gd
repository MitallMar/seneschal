extends SceneTree

var mount: Node3D
var cam: Camera3D
var prefix: String
var span: float
var pieces: Array[MeshInstance3D] = []


func _initialize():
    shoot.call_deferred()


func lamp(at: Vector3, color: String, energy: float):
    var l = DirectionalLight3D.new()
    root.add_child(l)
    l.position = at
    l.look_at(Vector3.ZERO)
    l.light_color = Color(color)
    l.light_energy = energy
    if at.y > 3:
        l.shadow_enabled = true
        l.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
        l.directional_shadow_max_distance = 7.0
        l.shadow_normal_bias = 0.52
        l.shadow_bias = 0.012


func view(label: String, yaw: float, tilt: float, zoom: float = 1.0, up: float = 0):
    var a = deg_to_rad(yaw)
    var t = deg_to_rad(tilt)
    var target = Vector3.UP * up
    cam.size = span * zoom
    cam.position = target + Vector3(sin(a)*cos(t), sin(t), cos(a)*cos(t))*3.5
    cam.look_at(target)
    for i in 4:
        await process_frame
    await RenderingServer.frame_post_draw
    var im = root.get_texture().get_image()
    if im.save_png(prefix+"_"+label+".png") != OK:
        push_error("Could not save " + label)
        quit(3)


func shoot():
    var args = OS.get_cmdline_user_args()
    prefix = args[1]
    var key = args[2]
    var doc = GLTFDocument.new()
    var state = GLTFState.new()
    if doc.append_from_file(args[0], state) != OK:
        quit(1)
        return
    var actor = doc.generate_scene(state)
    mount = Node3D.new()
    root.add_child(mount)
    mount.add_child(actor)
    actor.rotate_y(deg_to_rad(float(args[3])))
    var box: AABB
    var maps = 0
    for m in actor.find_children("*", "MeshInstance3D", true, false):
        var b = m.global_transform * m.get_aabb()
        box = b if pieces.is_empty() else box.merge(b)
        pieces.append(m)
        for i in m.mesh.get_surface_count():
            var mat = m.mesh.surface_get_material(i) as StandardMaterial3D
            if mat != null and mat.albedo_texture != null:
                maps += 1
    print("MESHES ", pieces.size(), " MAPS ", maps, " BOX ", box)
    if pieces.is_empty() or maps == 0 or box.size.y <= 0:
        quit(2)
        return
    actor.position -= box.get_center()
    mount.scale = Vector3.ONE / box.size.y
    span = 1.38 if key == "jacket" else 1.15
    cam = Camera3D.new()
    cam.projection = Camera3D.PROJECTION_ORTHOGONAL
    cam.near = 0.02
    cam.far = 10
    root.add_child(cam)
    cam.current = true
    var env = Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color("222728")
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color("e1e6ea")
    env.ambient_light_energy = 0.60
    env.ssao_enabled = true
    env.ssao_radius = 0.05
    env.ssao_intensity = 1.65
    env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
    env.tonemap_exposure = 0.96
    cam.environment = env
    lamp(Vector3(-3.6,3.8,3.0),"ffe5c7",1.3)
    lamp(Vector3(3.9,.75,3.2),"dceaff",.57)
    lamp(Vector3(1.9,2.1,-2.2),"fbe7c9",1.65)
    root.transparent_bg = true
    await view("front", 0, 0)
    await view("side", 90, 0)
    await view("back", 180, 0)
    await view("other", 270, 0)
    await view("angle", 32, 7)
    await view("game", 35, 38, 1.28)
    await view("rear", 148, 14)
    if key in ["pack", "jacket"]:
        await view("above", 0, 78, 1.13)
        await view("below", 0, -78, 1.13)
    else:
        await view("head", 15, 2, .30, .37)
        await view("hands", 5, 0, .7, .07)
    var neutral = StandardMaterial3D.new()
    neutral.albedo_color = Color("c2b9ae")
    neutral.roughness = 0.78
    for m in pieces:
        m.material_override = neutral
    await view("clay", 27, 6)
    pieces.clear()
    mount.queue_free()
    for i in 6:
        await process_frame
    await RenderingServer.frame_post_draw
    print("DONE ", key)
    quit.call_deferred()
