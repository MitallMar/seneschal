extends SceneTree
var lab
var folder
func _initialize():
    call_deferred("test")

func grab(label):
    for i in 6:await process_frame
    await RenderingServer.frame_post_draw
    var image=root.get_texture().get_image()
    var err=image.save_png(folder+"/"+label+".png")
    assert(err==OK)
    print(label," ",image.get_size())

func test():
    folder=OS.get_cmdline_user_args()[0]
    lab=load("res://lab.tscn").instantiate()
    root.add_child(lab)
    for i in 16:await process_frame
    await grab("overview")
    lab.command("bones")
    lab.command("ghost")
    lab.command("errors")
    await grab("overlay")
    lab.set_view(5)
    await grab("right")
    lab.set_view(0)
    lab.command("reset")
    lab.jump_option("case",1)
    lab.jump_option("case",1)
    lab.jump_option("case",1)
    lab.jump_option("case",1)
    lab.jump_option("clip",-1)
    lab.command("solo2")
    await grab("noise")
    lab.command("help")
    await grab("help")
    lab.free()
    print("RESULT PASS")
    quit()
