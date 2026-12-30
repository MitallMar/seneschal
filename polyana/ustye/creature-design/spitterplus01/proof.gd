extends SceneTree
# Automatic coupling, per-instance isolation, every sample of both sides.
func _initialize():
    run.call_deferred()
func fail(why):
    push_error(why)
    quit(1)
func run():
    var scene = load("res://Spitter/SpitterPlus.tscn")
    var a = scene.instantiate()
    var b = scene.instantiate()
    root.add_child(a)
    root.add_child(b)
    var pa = a.animation_player
    var pb = b.animation_player
    pa.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    pb.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    pb.play("Spit")
    pb.seek(80./60.,true)
    pb.advance(0)
    var saved = b.bags[0].material_override
    if not saved.get_shader_parameter("state").is_equal_approx(Vector2(1.,0.)):
        fail("No automatic material update")
        return
    var results=[]
    for clip in pa.get_animation_list():
        var anim=pa.get_animation(clip)
        var morphs=0
        for i in anim.get_track_count():
            if anim.track_get_type(i)==Animation.TYPE_BLEND_SHAPE:morphs+=1
        if morphs!=10 or anim.get_track_count()!=40:
            fail("Invalid tracks")
            return
        pa.play(clip)
        for t in range(roundi(anim.length*60)+1):
            pa.seek(t/60.,true)
            pa.advance(0)
            var values={}
            for part in a.bags:
                var state=part.material_override.get_shader_parameter("state")
                values[part.name]=[state.x,state.y]
            results.append([clip,t,values])
            if not saved.get_shader_parameter("state").is_equal_approx(Vector2(1.,0.)):
                fail("Shared state")
                return
    if results.size()!=1628:
        fail("Wrong length")
        return
    var file=FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
    file.store_string(JSON.stringify(results,"",false,true))
    file.close()
    print("MATERIAL OK")
    a.free()
    b.free()
    quit()
