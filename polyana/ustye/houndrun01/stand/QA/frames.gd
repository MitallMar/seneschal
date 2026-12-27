extends SceneTree
var folder
var lab
var count=0
var bad=[]
func _initialize():
    call_deferred("test")

func grab(tag:String):
    for i in 4:await process_frame
    await RenderingServer.frame_post_draw
    assert(root.get_texture().get_image().save_png(folder+"/"+tag+".png")==OK)
    count+=1

func test():
    folder=OS.get_cmdline_user_args()[0]
    lab=load("res://lab.tscn").instantiate()
    root.add_child(lab)
    for i in 8:await process_frame
    await grab("issue")
    for clip in lab.NAMES:
        lab.set_clip(clip)
        for k in roundi(lab.length*4)+1:
            lab.go(.25*k)
            for i in 2:
                var e=abs(lab.parts[i].angles().x-lab.chart[clip][i][k])
                if e>.012:bad.append([clip,k,i,e])
        lab.go(lab.length*.5)
        await grab(clip)
    lab.set_clip("run")
    for ph in [3.,9.,15.,20.75,22.,25.,28.,31.,33.]:
        lab.go(ph)
        await grab("frame-"+str(int(ph*4)))
    lab.command("bones")
    lab.select_view(1)
    for ph in [3.,9.,20.75]:
        lab.go(ph)
        await grab("skeleton-"+str(int(ph*4)))
    lab.select_view(2)
    await grab("close")
    lab.command("reset")
    lab.command("solo")
    lab.go(3.)
    await grab("solo")
    lab.free()
    if bad.size():
        print("Drift: ",bad.size()," ",bad[0])
        quit(1)
    else:
        print("RESULT PASS images ",count)
        quit()
