extends SceneTree
# Inspect actual Godot transforms and mesh weights at the same time.
func _initialize():
    probe.call_deferred()

func probe():
    var out:String = OS.get_cmdline_user_args()[0]
    var animal=load("res://Spitter.glb").instantiate()
    root.add_child(animal)
    var rig:Skeleton3D=animal.find_children("*","Skeleton3D",true,false)[0]
    var player:AnimationPlayer=animal.find_children("*","AnimationPlayer",true,false)[0]
    player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    var names=[]
    for i in rig.get_bone_count(): names.append(rig.get_bone_name(i))
    var info={"bones":names,"clips":{},"meshes":[]}
    var meshes=animal.find_children("*","MeshInstance3D",true,false)
    var pockets=[]
    for m in meshes:
        var ks=[]
        for i in m.get_blend_shape_count():
            ks.append(m.mesh.get_blend_shape_name(i))
        if not ks.is_empty():pockets.append(m)
        var a=m.mesh.surface_get_arrays(0)
        var ps:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
        var js:PackedInt32Array=a[Mesh.ARRAY_BONES]
        var ws:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
        var bind=FileAccess.open(out.path_join(m.name+".bin"),FileAccess.WRITE)
        bind.store_buffer(ps.to_byte_array())
        bind.store_buffer(js.to_byte_array())
        bind.store_buffer(ws.to_byte_array())
        var arrays=m.mesh.surface_get_blend_shape_arrays(0)
        for morph in arrays:
            var coords:PackedVector3Array=morph[Mesh.ARRAY_VERTEX]
            bind.store_buffer(coords.to_byte_array())
        bind.close()
        var ids=[]
        for i in m.skin.get_bind_count():
            var bone=rig.find_bone(m.skin.get_bind_name(i))
            var pose=m.skin.get_bind_pose(i)
            var flat=[]
            for v in [pose.basis.x,pose.basis.y,pose.basis.z,pose.origin]:
                flat.append_array([v.x,v.y,v.z])
            ids.append([bone,flat])
        var mat=m.mesh.surface_get_material(0)
        info.meshes.append({"name":m.name,"keys":ks,"vc":ps.size(),"jc":js.size(),"source":m.mesh.resource_name,
              "bind":ids,"skin":m.get_node(m.skeleton)==rig,"mode":m.mesh.blend_shape_mode,
              "maps":[mat.albedo_texture!=null,mat.normal_texture!=null,mat.roughness_texture!=null]})
    for clip in player.get_animation_list():
        var a=player.get_animation(clip)
        var ticks=roundi(a.length*60.0)
        var channel_count=0
        for tr in a.get_track_count():
            if a.track_get_type(tr)==Animation.TYPE_BLEND_SHAPE:channel_count+=1
        var clipinfo={"tracks":a.get_track_count(),"length":a.length,"ticks":ticks,"morph_tracks":channel_count,"weights":[]}
        var sink=FileAccess.open(out.path_join(clip+".bin"),FileAccess.WRITE)
        player.play(clip)
        var peak=0.
        for f in range(ticks+1):
            player.seek(f/60.0,true)
            player.advance(0)
            var buf=PackedFloat32Array()
            for j in rig.get_bone_count():
                var pose=rig.get_bone_global_pose(j)
                for v in [pose.basis.x,pose.basis.y,pose.basis.z,pose.origin]:
                    buf.append(v.x)
                    buf.append(v.y)
                    buf.append(v.z)
            for m in pockets:
                for k in m.get_blend_shape_count():
                    var value=m.get_blend_shape_value(k)
                    buf.append(value)
                    peak=max(peak,value)
            sink.store_buffer(buf.to_byte_array())
        clipinfo.weights=[channel_count,peak]
        sink.close()
        info.clips[clip]=clipinfo
    var file=FileAccess.open(out.path_join("imported.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify(info,"  ",false,true))
    file.close()
    print("READBACK OK")
    animal.free()
    quit()
