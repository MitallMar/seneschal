extends SceneTree
# Based on Workshop01 / probe.gd. Save the actual imported bindings and sampled matrices.
func _initialize():
    inspect.call_deferred()

func inspect():
    var out:String = OS.get_cmdline_user_args()[0]
    var animal = load("res://Petlya.glb").instantiate()
    root.add_child(animal)
    var rig:Skeleton3D = animal.find_children("*","Skeleton3D",true,false)[0]
    var player:AnimationPlayer = animal.find_children("*","AnimationPlayer",true,false)[0]
    player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    var m:MeshInstance3D = animal.find_children("*","MeshInstance3D",true,false)[0]
    assert(m.get_node(m.skeleton)==rig and m.mesh.get_surface_count()==1)
    var file = FileAccess.open(out.path_join("binding.bin"), FileAccess.WRITE)
    var a=m.mesh.surface_get_arrays(0)
    var ps:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
    var js:PackedInt32Array=a[Mesh.ARRAY_BONES]
    var ws:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
    file.store_buffer(ps.to_byte_array())
    file.store_buffer(js.to_byte_array())
    file.store_buffer(ws.to_byte_array())
    file.close()
    var ids=[]
    for i in m.skin.get_bind_count():
        var name=m.skin.get_bind_name(i)
        var bone=rig.find_bone(name) if name!=&"" else m.skin.get_bind_bone(i)
        assert(bone>=0)
        ids.append(bone)
    var mtl=m.mesh.surface_get_material(0)
    var info={"bones":ids.size(),"vertices":ps.size(),"weights":ws.size(),"triangles":a[Mesh.ARRAY_INDEX].size()/3,"clips":{},
        "albedo":mtl.albedo_texture!=null,"normal":mtl.normal_texture!=null,"vertex_colors":mtl.vertex_color_use_as_albedo}
    for clip in player.get_animation_list():
        var anim=player.get_animation(clip)
        var count=roundi(anim.length*120)
        info.clips[clip]=[count+1,anim.length,anim.get_track_count()]
        var data=FileAccess.open(out.path_join(clip+".bin"),FileAccess.WRITE)
        player.play(clip,0.)
        for k in range(count+1):
            player.seek(k/120.,true)
            player.advance(0.)
            var buf=PackedFloat32Array()
            for j in ids.size():
                var mat=rig.global_transform*rig.get_bone_global_pose(ids[j])*m.skin.get_bind_pose(j)
                for v in [mat.basis.x,mat.basis.y,mat.basis.z,mat.origin]:
                    buf.append(v.x)
                    buf.append(v.y)
                    buf.append(v.z)
            data.store_buffer(buf.to_byte_array())
        data.close()
    var report=FileAccess.open(out.path_join("imported.json"),FileAccess.WRITE)
    report.store_string(JSON.stringify(info,"  "))
    report.close()
    print("READBACK OK")
    animal.free()
    quit()
