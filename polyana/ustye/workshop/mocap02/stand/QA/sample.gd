extends SceneTree
const Actor=preload("res://actor.gd")
var header={"names":[],"clips":{}}
var fp:FileAccess
var cursor=0

func _initialize():
    call_deferred("sample")

func record(actor:Node3D,clip:String,mode:String,method:String):
    actor.load_track(clip,mode,method)
    var ticks=actor.src.root.size()*4-3
    var key=actor.ver+"/"+mode+"/"+clip+"/"+method
    assert(not header.clips.has(key))
    var data=PackedFloat32Array()
    data.resize(ticks*32*12)
    var ix=0
    for i in ticks:
        actor.seek(i*.25)
        for j in 32:
            var mat=actor.bind_pose(j)
            for vec in [mat.basis.x,mat.basis.y,mat.basis.z,mat.origin]:
                data[ix]=vec.x
                data[ix+1]=vec.y
                data[ix+2]=vec.z
                ix+=3
    assert(ix==data.size())
    fp.store_buffer(data.to_byte_array())
    header.clips[key]=[cursor,ticks]
    cursor+=ticks

func sample():
    var folder=OS.get_cmdline_user_args()[0]
    var all=Actor.read_json("res://data/index.json")
    fp=FileAccess.open(folder+"/skin.bin",FileAccess.WRITE)
    for ver in all:
        var actor=Actor.new()
        root.add_child(actor)
        actor.setup(all[ver],Actor.read_json("res://Hound/"+ver+".json"))
        if header.names:assert(header.names==actor.bind_names)
        header.names=actor.bind_names.duplicate()
        for clip in actor.book.clips:record(actor,clip,"native","ref")
        for mode in all[ver].cases:
            for clip in all[ver].cases[mode]:
                for method in all[ver].cases[mode][clip].offset:
                    record(actor,clip,mode,method)
        actor.free()
    fp.close()
    var output=FileAccess.open(folder+"/skin.json",FileAccess.WRITE)
    output.store_string(JSON.stringify(header,"",false,true))
    output.close()
    print("RESULT PASS samples=",cursor," jobs=",header.clips.size())
    quit()
