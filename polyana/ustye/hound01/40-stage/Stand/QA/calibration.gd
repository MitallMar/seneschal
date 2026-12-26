extends SceneTree
func _initialize():
    call_deferred("test")

func test():
    var field=preload("res://field.gd").new()
    root.add_child(field)
    field.build()
    var ref=field.stand_in("hound")
    var man=field.stand_in("radan")
    man.position.x=1.46
    man.position.z=-.66
    var folder=OS.get_cmdline_user_args()[0]
    var viewport=root.get_viewport_rid()
    RenderingServer.viewport_set_measure_render_time(viewport,true)
    var ok=true
    for i in [0,1,2,3,4,5]:
        man.visible=i>=2
        field.set_cove(i<2)
        field.set_light(i%2==1)
        var span=[2.5,2.1,3.8,4.2,16.,32.][i]
        field.look(Vector3(.46 if i>1 else .08,.62,.23),span,224.)
        if i==4 or i==5:
            var h=field.projected_height()
            print("SCALE ",span," m ",h," px")
            ok=ok and absf(h-(77.5 if i==4 else 34.72))<.08
        for k in 9:await process_frame
        await RenderingServer.frame_post_draw
        var image=root.get_texture().get_image()
        ok = ok and image.get_size()==Vector2i(1920,1080) and image.save_png(folder+"/%d.png" % i)==OK
        print("GPU ",i," draw=",RenderingServer.viewport_get_measured_render_time_cpu(viewport)," / ",RenderingServer.viewport_get_measured_render_time_gpu(viewport)," vis=",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
    field.free()
    print("RESULT ","PASS" if ok else "FAIL"," calibration")
    quit(0 if ok else 1)
