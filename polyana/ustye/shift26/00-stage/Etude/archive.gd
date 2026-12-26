extends SceneTree
var stage
var company
var dest:String
func _initialize():
    shoot.call_deferred()

func shot(label:String):
    for i in 6:await process_frame
    await RenderingServer.frame_post_draw
    var buffer:=root.get_texture().get_image()
    var path:=dest.path_join(label+".png")
    if buffer.get_size()!=Vector2i(1920,1080) or buffer.save_png(path)!=OK:
        push_error("Capture failed "+path)
        quit(1)
    print("SHOT ",label," ",buffer.get_size())

func shoot():
    dest=OS.get_cmdline_user_args()[0]
    stage=preload("res://still.gd").new()
    root.add_child(stage)
    stage.build(false)
    for old in stage.people:old.visible=false
    company=preload("res://company.gd").new()
    stage.add_child(company)
    var pts:Array[Vector2]=[Vector2(.86,1.42),Vector2(-1.6,-1.15),Vector2(-.66,-.24),Vector2(-2.87,-1.29)]
    company.start(stage,pts,Vector2(3.21,2.38))
    company.inspect()
    if DisplayServer.get_name()!="headless":
        await shot("archive_16")
        stage.look(Vector3(0,.56,0),32,0,54)
        await shot("archive_32")
        stage.look(Vector3(.15,.83,.3),6.2,-28,32)
        await shot("archive_detail")
    print("PASS archive ",company.cast.figures.size())
    quit()
