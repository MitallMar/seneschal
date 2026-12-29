extends SceneTree
# Dump what the engine really evaluates. The route is external to this local skeleton.
func _initialize():
    sample.call_deferred()

func pack(out: PackedFloat32Array, t: Transform3D):
    for v in [t.basis.x,t.basis.y,t.basis.z,t.origin]:
        out.append(v.x)
        out.append(v.y)
        out.append(v.z)

func sample():
    var args = OS.get_cmdline_user_args()
    var target = args[0]
    var fps = int(args[1])
    var parts = int(args[2])
    var results = {}
    for id in ["original","scipy","momentum"]:
        var animal = load("res://"+id+".glb").instantiate()
        root.add_child(animal)
        var rig: Skeleton3D = animal.find_children("*","Skeleton3D",true,false)[0]
        var player: AnimationPlayer = animal.find_children("*","AnimationPlayer",true,false)[0]
        var m: MeshInstance3D = animal.find_children("*","MeshInstance3D",true,false)[0]
        player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
        assert(m.get_node(m.skeleton)==rig and m.mesh.get_surface_count()==1)
        var mesh=m.mesh.surface_get_arrays(0)
        var x:PackedVector3Array=mesh[Mesh.ARRAY_VERTEX]
        var joint:PackedInt32Array=mesh[Mesh.ARRAY_BONES]
        var wt:PackedFloat32Array=mesh[Mesh.ARRAY_WEIGHTS]
        var tri:PackedInt32Array=mesh[Mesh.ARRAY_INDEX]
        var stream=FileAccess.open(target.path_join(id+"-skin.bin"),FileAccess.WRITE)
        for data in [x.to_byte_array(),joint.to_byte_array(),wt.to_byte_array(),tri.to_byte_array()]:
            stream.store_buffer(data)
        stream.close()
        var ids=[]
        var binds=PackedFloat32Array()
        var info={"joints":[],"vertices":x.size(),"weights":wt.size(),"faces":tri.size()/3,
            "samples":0,"clips":{},"fps":fps,"sub":parts}
        assert(m.skin.get_bind_count()==rig.get_bone_count())
        for j in m.skin.get_bind_count():
            var bone_name=m.skin.get_bind_name(j)
            var k=rig.find_bone(bone_name) if bone_name!=&"" else m.skin.get_bind_bone(j)
            assert(k>=0)
            ids.append(k)
            info.joints.append(rig.get_bone_name(k))
            pack(binds,m.skin.get_bind_pose(j))
        stream=FileAccess.open(target.path_join(id+"-poses.bin"),FileAccess.WRITE)
        stream.store_buffer(binds.to_byte_array())
        for clip in player.get_animation_list():
            var a=player.get_animation(clip)
            var n=roundi(a.length*fps)
            var count=a.get_track_count()
            var timing_error=0.
            for j in count:
                var keys=a.track_get_key_count(j)
                assert(keys==n+1)
                for k in keys:
                    timing_error=maxf(timing_error,absf(a.track_get_key_time(j,k)-float(k)/fps))
            assert(count==rig.get_bone_count()*3 and timing_error<0.00001)
            info.clips[clip]=[info.samples,n*parts+1,a.length,count,timing_error]
            a.loop_mode=Animation.LOOP_NONE
            player.play(clip,0.)
            for frame in range(n*parts+1):
                player.seek(minf(float(frame)/(fps*parts),a.length),true)
                player.advance(0.)
                var buf=PackedFloat32Array()
                for k in ids:
                    pack(buf,rig.global_transform*rig.get_bone_global_pose(k))
                stream.store_buffer(buf.to_byte_array())
                info.samples+=1
        stream.close()
        results[id]=info
        animal.free()
    var report=FileAccess.open(target.path_join("godot.json"),FileAccess.WRITE)
    report.store_string(JSON.stringify(results,"  "))
    report.close()
    print("MOMENTUM_READBACK_OK")
    quit()
