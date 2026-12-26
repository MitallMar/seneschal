extends SceneTree
# Evaluate the imported AnimationPlayer and CPU skin in an isolated scene.
var actor: Node3D
var player: AnimationPlayer
var rig: Skeleton3D
var bindings := []
var model_data := {}
var dst: String

func _initialize():
    run.call_deferred()

func read_config():
    dst = OS.get_cmdline_user_args()[0]
    return JSON.parse_string(FileAccess.get_file_as_string("res://models.json"))

func save_data(name: String, data):
    var f := FileAccess.open(dst.path_join(name), FileAccess.WRITE)
    f.store_string(JSON.stringify(data, "", false, true))
    f.close()

func bind_model(spec: Dictionary):
    actor = load("res://" + spec.id + ".glb").instantiate()
    root.add_child(actor)
    var rigs = actor.find_children("*", "Skeleton3D", true, false)
    var players = actor.find_children("*", "AnimationPlayer", true, false)
    rig = rigs[0] if rigs.size() == 1 else null
    player = players[0] if players.size() == 1 else null
    if player:
        player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    bindings = []
    model_data = {"triangles": 0, "bones": rig.get_bone_count() if rig else 0,
        "tracks": {}, "durations": {}, "samples": {}, "front_z": null}
    var front := []
    for m in actor.find_children("*", "MeshInstance3D", true, false):
        var binds := []
        if m.skin != null:
            assert(rig and m.get_node_or_null(m.skeleton) == rig)
            for i in m.skin.get_bind_count():
                var bone = m.skin.get_bind_bone(i)
                if m.skin.get_bind_name(i) != &"":
                    bone = rig.find_bone(m.skin.get_bind_name(i))
                assert(bone >= 0)
                binds.append([bone, m.skin.get_bind_pose(i)])
        for k in m.mesh.get_surface_count():
            var a = m.mesh.surface_get_arrays(k)
            var verts: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
            var indices = a[Mesh.ARRAY_INDEX]
            model_data.triangles += int((indices.size() if indices != null else verts.size()) / 3.0)
            var mat = m.mesh.surface_get_material(k)
            if spec.has("front_material") and mat and mat.resource_name.begins_with(spec.front_material):
                for v in verts:
                    front.append((m.global_transform * v).z)
            var js := PackedInt32Array()
            var ws := PackedFloat32Array()
            var offsets := PackedInt32Array([0])
            if not binds.is_empty():
                var weights: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
                var joints: PackedInt32Array = a[Mesh.ARRAY_BONES]
                var width := int(weights.size() / float(verts.size()))
                for j in verts.size():
                    for n in range(j * width, (j + 1) * width):
                        if weights[n] > 0.0000001:
                            js.append(joints[n])
                            ws.append(weights[n])
                    offsets.append(js.size())
            bindings.append([m, verts, binds, js, ws, offsets])
    if not front.is_empty():
        model_data.front_z = front.reduce(func(x, y): return x + y, 0.) / front.size()
    assert(not bindings.is_empty())

func bounds() -> Array:
    var low := Vector3.INF
    var high := -Vector3.INF
    for b in bindings:
        var verts: PackedVector3Array = b[1]
        var xf: Array[Transform3D] = []
        for pair in b[2]:
            xf.append(rig.global_transform * rig.get_bone_global_pose(pair[0]) * pair[1])
        var js: PackedInt32Array = b[3]
        var ws: PackedFloat32Array = b[4]
        var starts: PackedInt32Array = b[5]
        for j in verts.size():
            var v := Vector3.ZERO
            if xf.is_empty():
                v = b[0].global_transform * verts[j]
            else:
                for k in range(starts[j], starts[j+1]):
                    v += (xf[js[k]] * verts[j]) * ws[k]
            low = low.min(v)
            high = high.max(v)
    return [low, high]

func pose(clip: String, t: float):
    if player.current_animation != clip:
        player.play(clip, 0.)
    player.seek(t, true)
    player.advance(0.)

func examine(spec: Dictionary):
    bind_model(spec)
    if player:
        for clip in player.get_animation_list():
            model_data.durations[clip] = player.get_animation(clip).length
    for label in spec.get("segments", {}):
        var s = spec.segments[label]
        var anim := player.get_animation(s.clip)
        var tracks := {}
        for j in anim.get_track_count():
            if anim.track_get_type(j) == Animation.TYPE_ROTATION_3D:
                var bone = String(anim.track_get_path(j)).get_slice(":", 1)
                if bone in s.get("watch", []):
                    var times := []
                    for key in anim.track_get_key_count(j):
                        times.append(anim.track_get_key_time(j, key))
                    tracks[bone] = times
        model_data.tracks[label] = tracks
        var rows := []
        var count := roundi(anim.length * 60.)
        assert(count > 0)
        for j in range(count + 1):
            pose(s.clip, anim.length * j / count)
            var xyz := {}
            for bone in spec.points:
                var index := rig.find_bone(bone)
                assert(index >= 0, "Missing anchor " + bone)
                var v = spec.points[bone].local
                var p = rig.global_transform * (rig.get_bone_global_pose(index) * Vector3(v[0], v[1], v[2]))
                xyz[bone] = [p.x, p.y, p.z]
            var bb := bounds()
            rows.append({"feet": xyz, "bottom": bb[0].y})
        model_data.samples[label] = rows
    var box := bounds()
    var size: Vector3 = box[1] - box[0]
    model_data.size_m = [size.x, size.y, size.z]
    model_data.floor = box[0].y
    actor.free()
    return model_data

func run():
    var results := {}
    for spec in read_config():
        results[spec.id] = examine(spec)
        print("MEASURED ", spec.id)
    save_data("samples.json", results)
    print("PROBE OK ", results.size())
    quit()
