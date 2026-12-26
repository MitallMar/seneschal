extends SceneTree
const Actor=preload("res://hound.gd")
const Location=preload("res://field.gd")
func _initialize():call_deferred("test")
func test():
    var folder=OS.get_cmdline_user_args()[0]
    var arena=Location.new()
    root.add_child(arena)
    arena.build()
    arena.set_cove(true)
    var dog=Actor.new()
    arena.add_child(dog)
    dog.setup("T","",Actor.data())
    dog.contact_shade(true)
    for shot in [["alert",0,226,32],["alert",0,270,9],["alert",0,180,17],["alert",0,125,47],["alert",0,213,74],["run",17,245,30],["stop",25,225,18],["fall",67,224,31],["blockLeft",52,200,40],["watchLeft",0,212,27],["pinLeft",20,222,21],["pinRight",25,171,32],["bite",26,212,26]]:
        dog.pose(shot[0],shot[1]/60.)
        arena.look(dog.position+Vector3(0.,.77,0.),3.04,shot[2],shot[3])
        for i in 4:await process_frame
        await RenderingServer.frame_post_draw
        var im=root.get_texture().get_image()
        if im.save_png(folder+"/%s-%s-%s.png"%[shot[0],shot[1],shot[2]])!=OK:quit(1);return
    arena.free()
    print("RESULT PASS look")
    quit()
