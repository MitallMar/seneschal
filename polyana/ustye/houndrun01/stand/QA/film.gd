extends SceneTree
var lab
var folder
var phases=[]
func _initialize():
    call_deferred("test")

func record(tag:String,step:int,caption:String,show:bool):
    lab.film=caption
    lab.bones=show
    lab.select_view(1 if show else 0)
    lab.pitch=.135 if show else .24
    for i in range(0,136,step):
        var f=fposmod(19.+i/4.,34.)
        lab.go(f)
        await process_frame
        await RenderingServer.frame_post_draw
        var image=root.get_texture().get_image()
        assert(image.get_size()==Vector2i(1920,1080))
        var file=tag+"-%03d.png"%int(i/step)
        assert(image.save_png(folder+"/"+file)==OK)
        phases.append([file,f,lab.parts[0].angles().x,lab.parts[1].angles().x])

func test():
    folder=OS.get_cmdline_user_args()[0]
    lab=load("res://lab.tscn").instantiate()
    root.add_child(lab)
    for k in lab.controls:lab.controls[k].hide()
    for i in 12:await process_frame
    await record("real",4,"Бег   /   Обычная скорость",false)
    await record("slow",1,"Бег   /   Замедление в 4 раза",false)
    await record("bones",1,"Кости правой лапы   /   Замедление в 4 раза",true)
    var fp=FileAccess.open(folder+"/phases.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify(phases))
    fp.close()
    assert(phases.size()==306)
    print("RESULT PASS images ",phases.size())
    lab.free()
    quit()
