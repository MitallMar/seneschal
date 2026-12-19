extends SceneTree
var game
var tag="lift"
func _initialize():
    call_deferred("_run")

func _run():
    DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://shots"))
    game=load("res://main.tscn").instantiate()
    game.lab=true
    root.add_child(game)
    await process_frame
    assert(game.load_ok and game.town and not game.c.disk)
    var t=Time.get_ticks_usec()
    game.down()
    print("down ",Time.get_ticks_usec()-t)
    game.set_process(false)
    var d=game.g.places
    var g=game.g
    await shot("start",d.mouth,15.8,0,true)
    game.hud.hide()
    await shot("lift",d.mouth+Vector2(6.6,-.6),10.,0.)
    await shot("left",d.mouth+Vector2(6.6,-.6),11.,66.)
    await shot("back",d.mouth+Vector2(6.6,-.6),12.,182.)
    await shot("bridge",d.niche,15.,0.)
    await shot("cross",d.bridge,10.,52.)
    await shot("post",d.high,12.,-34.)
    await shot("marker",game.props.landmarks[2][1],10.,22.)
    await shot("sign",game.props.landmarks[3][1],10.,82.)
    game.queue_free()
    game = null
    for i in 6: await process_frame
    print("done")
    quit()

func shot(label:String,at: Vector2,span:float,angle:float,initial:=false):
    var j=game.j
    var g=game.g
    if not initial:
        var anchor=at+Vector2(-1,4).rotated(-deg_to_rad(angle))
        for i in 6:
            var h=j.b.heroes[i]
            var p=g.nearest(anchor+Vector2((i%3-1)*1.5,((i/3)-.5)*1.9))
            if p==Vector2.INF:p=g.nearest(at)
            h.pos=p
        j.sight()
        game.center=at
        game.size_m=span
        game.yaw=deg_to_rad(angle)
        game.sync_camera(0.)
    for i in 26:
        game.render_field(.016)
        if i==0:game.hud.queue_redraw()
        await process_frame
    await RenderingServer.frame_post_draw
    var err=root.get_texture().get_image().save_png("res://shots/"+tag+"-"+label+".png")
    assert(err==OK)
    print("shot ",label," draw ",Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)," tris ",Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
