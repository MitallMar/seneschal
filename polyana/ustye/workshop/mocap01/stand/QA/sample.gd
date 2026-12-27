extends SceneTree
# Dump Godot's evaluated skin matrices at quarter frames, including both endpoints.
const Actor=preload("res://actor.gd")
func _initialize():
    call_deferred("sample")

func sample():
    var args=OS.get_cmdline_user_args()
    var index=Actor.read_json("res://data/index.json")
    var book=Actor.read_json("res://Hound/motion.json")
    var beast=Actor.new()
    root.add_child(beast)
    beast.setup(index,book)
    var fp=FileAccess.open(args[0]+"/skin.bin",FileAccess.WRITE)
    var header={"names":beast.bind_names,"clips":{}}
    var tick=0
    var jobs=0
    var methods:Array=["ref"]+index.methods
    for test in index.cases:
        for clip in index.cases[test]:
            var n=int(index.cases[test][clip].keys)*4-3
            for label in methods:
                if label=="ref" and test!="clean":continue
                beast.load_track(clip,test,label)
                var key=test+"/"+clip+"/"+label
                var block=PackedFloat32Array()
                block.resize(n*32*12)
                var ix=0
                for i in n:
                    beast.seek(i*.25)
                    for j in 32:
                        var mat=beast.bind_pose(j)
                        for vec in [mat.basis.x,mat.basis.y,mat.basis.z,mat.origin]:
                            block[ix]=vec.x
                            block[ix+1]=vec.y
                            block[ix+2]=vec.z
                            ix+=3
                assert(ix==block.size())
                fp.store_buffer(block.to_byte_array())
                header.clips[key]=[tick,n]
                jobs+=1
                tick+=n
    fp.close()
    var json_file=FileAccess.open(args[0]+"/skin.json",FileAccess.WRITE)
    json_file.store_string(JSON.stringify(header,"",false,true))
    json_file.close()
    print("RESULT PASS samples=",tick," jobs=",jobs)
    beast.free()
    quit()
