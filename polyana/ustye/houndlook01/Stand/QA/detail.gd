extends SceneTree
const Actor=preload("res://hound.gd")
const Location=preload("res://field.gd")
func _initialize():call_deferred("test")
func test():
    var args=OS.get_cmdline_user_args()
    var folder=args[0]
    var site=Location.new()
    root.add_child(site)
    site.build()
    site.set_cove(true)
    site.set_light(false)
    var dog=Actor.new()
    site.add_child(dog)
    var tags=args.slice(1) if args.size()>1 else ["O","A","B","C"]
    for tag in tags:
        if dog.actor:
            dog.free()
            dog=Actor.new()
            site.add_child(dog)
        dog.setup(tag,"",Actor.data())
        dog.contact_shade(true)
        for cfg in [["hero","alert",0.,Vector3(0.,.54,0.),2.03,226.,32.],
                    ["side","alert",0.,Vector3(0.,.56,0.),1.61,268.,10.],
                    ["face","bite",18.,Vector3(0.,.76,-.7),.98,226.,15.],
                    ["rear","run",14.,Vector3(0.,.54,0.),2.15,302.,33.],
                    ["back","trot",12.,Vector3(0.,.54,0.),2.23,128.,49.]]:
            dog.pose(cfg[1],cfg[2]/60.,Transform3D.IDENTITY,false)
            site.look(cfg[3],cfg[4],cfg[5],cfg[6])
            for i in 4:await process_frame
            await RenderingServer.frame_post_draw
            if root.get_texture().get_image().save_png(folder+"/"+cfg[0]+tag+".png")!=OK:quit(1);return
    site.free()
    print("RESULT PASS material angles")
    quit()
