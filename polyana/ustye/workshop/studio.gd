extends "res://probe.gd"
# Orthographic 640x360 crop at the pixel scale of a 1920x1080 play view.
var camera: Camera3D
var sun: DirectionalLight3D
var rim: DirectionalLight3D
var lamp: OmniLight3D
var floor_mesh: MeshInstance3D
var human: Node3D
var stage_env: Environment
var ink: StandardMaterial3D
var lit := ""
var seen := 0

func build_stage():
    camera = Camera3D.new()
    camera.projection = Camera3D.PROJECTION_ORTHOGONAL
    camera.near = 0.05
    camera.far = 60.
    root.add_child(camera)
    camera.current = true
    stage_env = Environment.new()
    stage_env.background_mode = Environment.BG_COLOR
    stage_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    stage_env.ambient_light_color = Color("#d2def2")
    camera.environment = stage_env
    floor_mesh = MeshInstance3D.new()
    var plane := PlaneMesh.new()
    plane.size = Vector2(90, 90)
    floor_mesh.mesh = plane
    var slab := StandardMaterial3D.new()
    slab.albedo_color = Color("#434d54")
    slab.roughness = 0.95
    floor_mesh.material_override = slab
    root.add_child(floor_mesh)
    sun = DirectionalLight3D.new()
    sun.rotation_degrees = Vector3(-54, -32, 0)
    sun.shadow_enabled = true
    sun.shadow_bias = 0.015
    sun.directional_shadow_max_distance = 36.
    sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
    root.add_child(sun)
    rim = DirectionalLight3D.new()
    rim.rotation_degrees = Vector3(-25, 137, 0)
    rim.light_color = Color("#bddeff")
    root.add_child(rim)
    lamp = OmniLight3D.new()
    lamp.light_color = Color("#ffb160")
    lamp.light_energy = 3.2
    lamp.omni_range = 5.
    lamp.shadow_enabled = true
    root.add_child(lamp)
    ink = StandardMaterial3D.new()
    ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    ink.albedo_color = Color("#192328")
    if ResourceLoader.exists("res://REF.glb"):
        human = load("res://REF.glb").instantiate()
        root.add_child(human)
        var aabb := AABB()
        var first := true
        for mesh in human.find_children("*", "MeshInstance3D", true, false):
            var box = mesh.global_transform * mesh.get_aabb()
            aabb = box if first else aabb.merge(box)
            first = false
        human.scale *= 1.75 / aabb.size.y
        human.position.y = -aabb.position.y * human.scale.y

func lighting(mode: String):
    if lit == mode:
        return
    lit = mode
    var shadow := mode == "ink"
    var warm := mode == "camp"
    floor_mesh.visible = not shadow
    stage_env.background_color = Color("#efe6d4") if shadow else Color("#344149")
    stage_env.ambient_light_energy = 0.14 if warm else 0.29
    sun.light_energy = 0.12 if warm else 0.75
    sun.light_color = Color("#bbcfee") if warm else Color("#fff1dc")
    lamp.visible = warm
    lamp.position = Vector3(-1.3,1.3,1.3)
    rim.light_energy = 0.25 if warm else 0.43
    for obj in [actor, human]:
        if not obj:
            continue
        for mesh in obj.find_children("*", "MeshInstance3D", true, false):
            mesh.material_override = ink if shadow else null

func frame(job: Dictionary, spec: Dictionary):
    var seg = spec.segments[job.label]
    var anim := player.get_animation(seg.clip)
    pose(seg.clip, anim.length * job.phase)
    lighting(job.light)
    var heading := deg_to_rad(job.angle)
    var toward := Vector3(sin(heading), 0, cos(heading))
    var side := Vector3(toward.z, 0, -toward.x)
    var span: int = job.span
    var bb := bounds()
    var target: Vector3 = (bb[0] + bb[1]) * 0.5
    var tilt := 31.
    floor_mesh.visible = job.light != "ink"
    if human:
        human.visible = span >= 16
        human.position = -side * 1.9 + Vector3.UP * human.position.y
        if span >= 16:
            target = Vector3(0,0.6,0) - side * 0.68
    if span >= 16:
        tilt = 49. if span == 16 else 54.
        camera.size = span / 3.
    elif span == 0:
        var bone: String = job.bone
        var v = spec.points[bone].local
        var point: Vector3 = rig.global_transform * (rig.get_bone_global_pose(rig.find_bone(bone)) * Vector3(v[0], v[1], v[2]))
        target = Vector3(point.x, 0, point.z)
        toward = Vector3.RIGHT if point.x > 0 else Vector3.LEFT
        floor_mesh.visible = false
        camera.size = 0.16
        tilt = 0.
    else:
        camera.size = job.size
    var phi := deg_to_rad(tilt)
    camera.position = target + (toward*cos(phi) + Vector3.UP*sin(phi))*12.
    camera.look_at(target, Vector3.UP)
    for i in range(3):
        await process_frame
    await RenderingServer.frame_post_draw
    var image := root.get_texture().get_image()
    var path := dst.path_join("frames").path_join(job.filename)
    if image.get_size() != Vector2i(640, 360) or image.save_png(path) != OK:
        push_error("Could not save " + path)
        quit(1)
        return
    seen += 1

func run():
    var specs = read_config()
    var jobs = JSON.parse_string(FileAccess.get_file_as_string(dst.path_join("shots.json")))
    build_stage()
    for spec in specs:
        if not jobs.has(spec.id):
            continue
        bind_model(spec)
        lit = ""
        for job in jobs[spec.id]:
            await frame(job, spec)
        actor.free()
        print("CAPTURE ", spec.id, " ", seen)
    print("STUDIO OK ", seen)
    quit()
