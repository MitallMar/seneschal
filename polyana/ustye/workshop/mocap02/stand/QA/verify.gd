extends SceneTree
const Actor=preload("res://actor.gd")
func _initialize():
    call_deferred("test")

func test():
    var total=0
    var previous=[]
    for ver in ["v10","v11"]:
        var actor=Actor.new()
        root.add_child(actor)
        var book=Actor.read_json("res://Hound/"+ver+".json")
        actor.setup({"version":ver,"file":"Original" if ver=="v10" else "Hound"},book)
        assert(actor.pl.get_animation_list().size()==33)
        if previous:assert(previous==actor.bind_names)
        previous=actor.bind_names.duplicate()
        for clip in book.clips:
            var take=actor.pl.get_animation(clip)
            var n=book.clips[clip].root.size()
            assert(take.get_track_count()==96)
            for t in 96:
                assert(take.track_get_key_count(t)==n)
                for k in n:
                    assert(abs(take.track_get_key_time(t,k)*60.-k)<.0001)
            total+=n
        actor.free()
    assert(total==3412)
    print("RESULT PASS 2 rigs ",total," poses")
    quit()
