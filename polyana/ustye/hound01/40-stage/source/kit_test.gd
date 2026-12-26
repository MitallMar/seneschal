extends SceneTree
func _initialize():
    call_deferred("test")
func test():
    var root_model=load("res://lab.tscn").instantiate()
    root.add_child(root_model)
    root_model.set_process(false)
    for i in 12:await process_frame
    var folder=OS.get_cmdline_user_args()[0]
    var ok=true
    for t in [1.1,2.565,3.56,5.25]:
        root_model.timer=t
        root_model.call("_process",0.)
        for k in 6:await process_frame
        await RenderingServer.frame_post_draw
        var im=root.get_texture().get_image()
        ok=ok and im.save_png(folder+"/%03d.png"%roundi(t*100))==OK
        print("QA ",t," ",root_model.animal.phase," ",root_model.animal.fang())
    root_model.free()
    print("RESULT ","PASS" if ok else "FAIL"," kit")
    quit(0 if ok else 1)
