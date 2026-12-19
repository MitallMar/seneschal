extends SceneTree
# Loaded by the stand-alone Models02 studio to reuse only the art scene.
var stage
var out:String
func _initialize():
    shoot.call_deferred()
func image(n:String):
    for i in 12:await process_frame
    await RenderingServer.frame_post_draw
    var buffer=root.get_texture().get_image()
    var err=buffer.save_png(out.path_join(n+".png"))
    assert(err==OK)
    print("SHOT ",n)
func load_study(p:String,span:float,pos:Vector3,yaw:float):
    var doc=GLTFDocument.new()
    var state=GLTFState.new()
    if doc.append_from_file(p,state)!=OK:
        quit(1)
        return
    var obj=doc.generate_scene(state)
    stage.add_child(obj)
    var box:AABB
    var first=true
    for m in obj.find_children("*","MeshInstance3D",true,false):
        var a=m.global_transform*m.get_aabb()
        if first:box=a
        else:box=box.merge(a)
        first=false
    var s=span/box.size.y
    obj.scale=Vector3.ONE*s
    obj.rotation.y=deg_to_rad(yaw)
    obj.position=pos-obj.basis*(box.get_center()-Vector3.UP*box.size.y*.5)
    return obj
func shoot():
    var args=OS.get_cmdline_user_args()
    out=args[1]
    stage=load("res://still.gd").new()
    root.add_child(stage)
    stage.build(false)
    var guard=stage.people[0]
    await image("shore_before")
    var pos=guard.position
    guard.visible=false
    var soldier=load_study(args[0].path_join("coat_hd_tex.glb"),1.81,pos,134.)
    await image("shore_after")
    stage.look(Vector3(0,.64,0),32.,0,54.)
    await image("shore_far")
    stage.look(pos+Vector3.UP*.92,4.0,2.,28.)
    await image("shore_loaded")
    var main_pack=soldier.find_child("tripo_part_0",true,false)
    if main_pack==null:
        quit(3)
        return
    main_pack.visible=false
    var spot=pos+Vector3(-.96,0,-.55)
    spot.y=stage.altitude(spot.x,spot.z)
    load_study(args[0].path_join("pack_hd.glb"),.54,spot,-39.)
    await image("shore_removed")
    stage.look(spot+Vector3.UP*.265,.96,-15.,32.)
    await image("shore_pack")
    quit()
