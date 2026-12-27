extends SceneTree
func _initialize():
    call_deferred("test")

func test():
    var actor=load("res://Hound/Hound.glb").instantiate()
    root.add_child(actor)
    var sk=actor.find_children("*","Skeleton3D",true,false)[0]
    var pl=actor.find_children("*","AnimationPlayer",true,false)[0]
    print(sk.global_transform, " meshes ",actor.find_children("*","MeshInstance3D",true,false).size())
    print(sk.get_bone_name(0)," ",sk.get_bone_rest(0)," ",sk.get_bone_rest(1))
    var anim=pl.get_animation("run")
    print(anim.get_track_count(), " ",anim.length, " ",anim.loop_mode)
    for i in 6:
        print(anim.track_get_path(i), " ",anim.track_get_type(i)," ",anim.track_get_key_count(i)," ",anim.track_get_key_value(i,0))
    assert(pl.get_animation_list().size()==33 and sk.get_bone_count()==32)
    print("RESULT PASS")
    actor.free()
    quit()
