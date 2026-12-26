extends SceneTree
const Actor=preload("res://hound.gd")
const Location=preload("res://field.gd")
var env
var unit
var folder
var total=0

func _initialize():
    call_deferred("test")

func snap(id,clip,tick,yaw,down,size_m,aim=Vector3(0,.52,.19),lit=false):
    env.set_cove(size_m<6.)
    env.set_light(lit)
    unit.pose(clip,tick/60.,Transform3D.IDENTITY,false)
    env.look(aim,size_m,yaw,down)
    for k in 3:await process_frame
    await RenderingServer.frame_post_draw
    var im=root.get_texture().get_image()
    var name=folder+"/"+id+".png"
    assert(im.save_png(name)==OK and im.get_size()==Vector2i(1920,1080))
    total+=1

func test():
    var args=OS.get_cmdline_user_args()
    folder=args[0]
    env=Location.new()
    root.add_child(env)
    env.build()
    unit=Actor.new()
    env.add_child(unit)
    unit.setup("F","",Actor.data())
    unit.contact_shade(true)
    for k in 12:await process_frame
    for op in args.slice(1):
        if op=="stand":
            for j in [["side",270.,9.],["top",270.,90.],["front",180.,8.],["rear",0.,32.],["turn",222.,39.]]:
                await snap(j[0],"alert",0,j[1],j[2],2.42)
            await snap("toe","alert",0,214.,27.,.49,Vector3(-.14,.095,-.49))
        if op=="move":
            for tick in [32,37,42,49,53,59,64,68,73]:
                await snap("arc%02d"%tick,"flankLeft",tick,220.,40.,2.55)
            for k in [0,8,17,25]:await snap("run%02d"%k,"run",k,270.,12.,2.1)
            await snap("strike","strike",13,225.,35.,2.5)
            await snap("right","flankRight",63,146.,34.,2.52)
            await snap("miss","miss",24,236.,30.,2.5)
            await snap("fall","fall",53,227.,28.,2.7)
        if op=="study":
            for y in [185,216,248,276,311]:
                for clip in ["flankLeft","flankRight"]:
                    for k in [34,48,66]:
                        await snap("%s-%d-%d"%[clip,y,k],clip,k,y,42.,2.8)
        if op=="field":
            for d in [16.,32.]:
                for a in [224.,314.,44.,134.]:
                    for w in [false,true]:
                        await snap("field%d-%03d-%d"%[int(d),int(a),int(w)],"flankLeft",66,a,-1.,d,Vector3(0.,.54,0.),w)
    env.free()
    print("RESULT PASS images ",total)
    quit()
