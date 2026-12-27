extends SceneTree
# Import the supplementary stream trajectories only after the video reader has finished.
const Actor=preload("res://actor.gd")

func _initialize():
    call_deferred("sample")

func sample():
    var args=OS.get_cmdline_user_args()
    var lib=Actor.read_json("res://data/index.json")
    var fp=FileAccess.open(args[0]+"/encoded.bin",FileAccess.WRITE)
    var head={"names":[],"clips":{}}
    var index=0
    for v in lib:
        for crf in [23,35]:
            var a=Actor.new()
            root.add_child(a)
            a.setup(lib[v],Actor.read_json("res://Hound/"+v+".json"))
            a.load_track("run","trio","edge")
            var key=lib[v].cases.trio.run.tag+"-crf"+str(crf)
            var buf=FileAccess.get_file_as_bytes(args[1]+"/"+key+".bin").to_float32_array()
            assert(buf.size()==35*32*7)
            var take=a.pl.get_animation(a.active).duplicate(true)
            a.pl.stop()
            for t in take.get_track_count():
                var j=a.index.bones.find(str(take.track_get_path(t).get_subname(0)))
                assert(j>=0 and take.track_get_key_count(t)==35)
                for k in 35:
                    var b=(k*32+j)*7
                    match take.track_get_type(t):
                        Animation.TYPE_POSITION_3D:take.track_set_key_value(t,k,Vector3(buf[b],buf[b+1],buf[b+2]))
                        Animation.TYPE_ROTATION_3D:take.track_set_key_value(t,k,Quaternion(buf[b+3],buf[b+4],buf[b+5],buf[b+6]).normalized())
                        Animation.TYPE_SCALE_3D:take.track_set_key_value(t,k,Vector3.ONE)
            a.extra.add_animation("encoded",take)
            a.pl.play("Solve/encoded",0.)
            head.names=a.bind_names.duplicate()
            head.clips[key]=[index,137]
            for i in 137:
                a.seek(i*.25)
                for j in 32:
                    var m=a.bind_pose(j)
                    for vec in [m.basis.x,m.basis.y,m.basis.z,m.origin]:
                        fp.store_float(vec.x)
                        fp.store_float(vec.y)
                        fp.store_float(vec.z)
                index+=1
            a.free()
    fp.close()
    assert(index==548)
    var out=FileAccess.open(args[0]+"/encoded.json",FileAccess.WRITE)
    out.store_string(JSON.stringify(head,"",false,true))
    out.close()
    print("RESULT PASS encoded=",index)
    quit()
