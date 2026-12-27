extends SceneTree

func _initialize():
    call_deferred("sample")

func sample():
    var folder=OS.get_cmdline_user_args()[0]
    var actions=JSON.parse_string(FileAccess.get_file_as_string("res://takes.json")).takes
    var routes={}
    if FileAccess.file_exists("res://routes.json"):
        routes=JSON.parse_string(FileAccess.get_file_as_string("res://routes.json"))
    var source=load("res://Hound/Hound.glb").instantiate()
    root.add_child(source)
    var sk=source.find_children("*","Skeleton3D",true,false)[0]
    var pl=source.find_children("*","AnimationPlayer",true,false)[0]
    var skin=source.find_children("*","MeshInstance3D",true,false)[0].skin
    pl.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    var head={"names":[],"clips":{}}
    var ids=[]
    assert(skin.get_bind_count()==32 and pl.get_animation_list().size()==6)
    for i in 32:
        var bone=sk.find_bone(skin.get_bind_name(i))
        assert(bone>=0)
        head.names.append(str(sk.get_bone_name(bone)))
        ids.append(bone)
    var fp=FileAccess.open(folder+"/skin.bin",FileAccess.WRITE)
    var cursor=0
    for name_k in actions:
        var a=pl.get_animation(name_k)
        var frames=int(actions[name_k].keys)
        assert(a.get_track_count()==96)
        for t in 96:assert(a.track_get_key_count(t)==frames)
        var n=frames*4-3
        var arr=PackedFloat32Array()
        arr.resize(n*32*12)
        var ix=0
        pl.play(name_k,0.)
        for k in n:
            if routes:
                var keys=routes[name_k].root
                var j=mini(k>>2,frames-2)
                var s=k*.25-float(j)
                var x=lerpf(keys[j][1],keys[j+1][1],s)
                var z=lerpf(keys[j][2],keys[j+1][2],s)
                var yaw=lerpf(keys[j][3],keys[j+1][3],s)
                source.transform=Transform3D(Basis(Vector3.UP,yaw),Vector3(x,0,z))
            pl.seek(minf(k/240.,a.length),true)
            for i in 32:
                var mat=sk.global_transform*sk.get_bone_global_pose(ids[i])*skin.get_bind_pose(i)
                for v in [mat.basis.x,mat.basis.y,mat.basis.z,mat.origin]:
                    arr[ix]=v.x
                    arr[ix+1]=v.y
                    arr[ix+2]=v.z
                    ix+=3
        head.clips[name_k]=[cursor,n]
        cursor+=n
        fp.store_buffer(arr.to_byte_array())
    fp.close()
    var header=FileAccess.open(folder+"/skin.json",FileAccess.WRITE)
    header.store_string(JSON.stringify(head,"",false,true))
    header.close()
    print("RESULT PASS samples=",cursor)
    source.free()
    quit()
