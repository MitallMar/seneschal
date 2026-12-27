extends SceneTree
# Actual Godot imported skin and sampled world poses. Order by name, never by fixed offsets.

func _initialize():
    run.call_deferred()

func pack(a: PackedFloat32Array, t: Transform3D):
    for v in [t.basis.x,t.basis.y,t.basis.z,t.origin]:
        a.append(v.x)
        a.append(v.y)
        a.append(v.z)

func run():
    var out = OS.get_cmdline_user_args()[0]
    var cfg = JSON.parse_string(FileAccess.get_file_as_string("res://plan.json"))
    var actor: Node3D = load("res://body.glb").instantiate()
    var carrier = Node3D.new()
    root.add_child(carrier)
    carrier.add_child(actor)
    var sk: Skeleton3D = actor.find_children("*","Skeleton3D",true,false)[0]
    var player: AnimationPlayer = actor.find_children("*","AnimationPlayer",true,false)[0]
    player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    var names = cfg.bones.keys()
    var ids = []
    assert(sk.get_bone_count()==names.size())
    for name in names:
        var idx = sk.find_bone(name)
        assert(idx>=0)
        ids.append(idx)
    for i in ids.size():
        var p = sk.get_bone_parent(ids[i])
        assert((names[ids.find(p)] if p!=-1 else null)==cfg.bones[names[i]].parent)
    var meshes = actor.find_children("*","MeshInstance3D",true,false)
    assert(meshes.size()==1)
    var ob: MeshInstance3D = meshes[0]
    var skin = ob.skin
    assert(skin and ob.get_node_or_null(ob.skeleton)==sk)
    assert(skin.get_bind_count()==names.size())
    var owners = []
    for i in skin.get_bind_count():
        var idx = skin.get_bind_bone(i)
        if skin.get_bind_name(i)!=&"":
            idx=sk.find_bone(skin.get_bind_name(i))
        assert(ids.has(idx))
        owners.append(ids.find(idx))
    var inv = PackedFloat32Array()
    for i in names.size():
        assert(owners.has(i))
        pack(inv,skin.get_bind_pose(owners.find(i)))
    var geo = PackedFloat32Array()
    var indices = PackedInt32Array()
    var count = 0
    var maps = []
    for s in ob.mesh.get_surface_count():
        var mat = ob.get_active_material(s)
        assert(mat and mat.albedo_texture and mat.normal_texture and mat.roughness_texture)
        maps.append([mat.albedo_color.to_html(),mat.albedo_texture.get_width(),mat.normal_texture.get_width(),mat.roughness_texture.get_width()])
        var ar = ob.mesh.surface_get_arrays(s)
        var verts: PackedVector3Array = ar[Mesh.ARRAY_VERTEX]
        var uv: PackedVector2Array = ar[Mesh.ARRAY_TEX_UV]
        var weights: PackedFloat32Array = ar[Mesh.ARRAY_WEIGHTS]
        var joints: PackedInt32Array = ar[Mesh.ARRAY_BONES]
        assert(weights.size()==4*verts.size() and joints.size()==weights.size())
        for i in verts.size():
            var v = verts[i]
            geo.append_array(PackedFloat32Array([v.x,v.y,v.z,uv[i].x,uv[i].y]))
            for k in 4:
                geo.append(owners[joints[4*i+k]])
            for k in 4:
                geo.append(weights[4*i+k])
        var tri = ar[Mesh.ARRAY_INDEX]
        if tri!=null:
            for j in tri:
                indices.append(count+j)
        else:
            for j in verts.size():
                indices.append(count+j)
        count+=verts.size()
    var stream = FileAccess.open(out.path_join("samples.bin"),FileAccess.WRITE)
    stream.store_buffer(geo.to_byte_array())
    stream.store_buffer(indices.to_byte_array())
    stream.store_buffer(inv.to_byte_array())
    var result = {"vertices":count,"triangles":indices.size()/3,"joints":names,"maps":maps,"clips":{}}
    assert(player.get_animation_list().size()==cfg.clips.size())
    for clip in cfg.clips:
        var row = cfg.clips[clip]
        var anim = player.get_animation(clip)
        assert(anim and abs(anim.length-row.duration)<0.00001)
        anim.loop_mode=Animation.LOOP_NONE
        var tracks = []
        for j in anim.get_track_count():
            var n = anim.track_get_key_count(j)
            tracks.append([str(anim.track_get_path(j)),anim.track_get_type(j),n,anim.track_get_key_time(j,n-1)])
        player.play(clip)
        player.advance(0.)
        var arr = PackedFloat32Array()
        for k in row.root.size():
            var a = row.root[k]
            carrier.transform=Transform3D(Basis(Vector3.UP,a[2]),Vector3(a[0],0.,a[1]))
            player.seek(anim.length*k/float(row.root.size()-1),true)
            player.advance(0.)
            pack(arr,sk.global_transform)
            for i in ids:
                pack(arr,sk.get_bone_global_pose(i))
        stream.store_buffer(arr.to_byte_array())
        result.clips[clip]={"n":row.root.size(),"tracks":tracks,"duration":anim.length}
    stream.close()
    var report=FileAccess.open(out.path_join("samples.json"),FileAccess.WRITE)
    report.store_string(JSON.stringify(result,"",false,true))
    report.close()
    carrier.free()
    print("CREATURE_ENGINE_OK")
    quit()
