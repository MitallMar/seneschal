extends SceneTree
func _initialize():
    for name in OS.get_cmdline_user_args().slice(1):
        var scene=load("res://animals/"+name+".glb").instantiate()
        var player=scene.find_children("*","AnimationPlayer",true,false)[0]
        var anim=player.get_animation("F02_Run")
        print("QA Node ",scene.get_path_to(player),", ",anim.get_track_count()," tracks")
        for i in anim.get_track_count():
            var id=String(anim.track_get_path(i))
            if not ("upper.R1" in id or "upper.L1" in id):continue
            if anim.track_get_type(i)!=Animation.TYPE_ROTATION_3D:continue
            var times:Array=[]
            for j in anim.track_get_key_count(i):
                times.append(snappedf(30.*anim.track_get_key_time(i,j),.0001))
            print("QA ",id," ",anim.track_get_key_count(i)," ticks ",times)
        scene.free()
    quit()
