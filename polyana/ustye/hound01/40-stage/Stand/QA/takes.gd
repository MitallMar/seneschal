extends SceneTree
## Acquire comparable views on a fixed clock, separately from performance tests.
const Actor=preload("res://hound.gd")
const SetModel=preload("res://field.gd")
var beast
var place
var target
var folder
var args
var frames=[]
var quality
var atlas
var options={}
var baseline
var keeper
var silhouette=StandardMaterial3D.new()

func _initialize():
    call_deferred("test")

func snap(id:String,clip:String,tick:float,span:float,yaw:float,tilt:float,torch:=false,flat:=false,focus:=Vector3(0.,.55,0.),show_human:=false,shade:=true):
    place.set_cove(flat)
    place.set_light(torch)
    beast.contact_shade(shade)
    beast.pose(clip,tick/beast.book.fps,Actor.at(Vector3.ZERO),false)
    keeper.visible=show_human
    place.look(focus,span,yaw,tilt)
    for k in 3:await process_frame
    await RenderingServer.frame_post_draw
    var im=root.get_texture().get_image()
    var code=im.save_png(folder+"/"+id+".png")
    assert(code==OK and im.get_size()==Vector2i(1920,1080))
    frames.append({"id":id,"lod":quality,"atlas":atlas,"tris":beast.triangles,"clip":clip,"tick":tick,"span":span,"azimuth":yaw,"tilt":place.tilt,"warm":torch,"studio":flat,"projected":place.projected_height(),"focus":[focus.x,focus.y,focus.z]})

func raw():
    for key in ["run","runDog","bite","biteDog","prepare","strike","miss"]:
        if key not in beast.clips: continue
        var seq={"run":[0,4,8,13,17,21,25,30,34],"runDog":[8,17,25],"bite":[0,13,26,35,39,48],"biteDog":[26,39],"prepare":[0,15,30],"strike":[2,9,13,16,17,21,25,38,61],"miss":[17,25,30,42,55,74]}[key]
        for k in seq:
            await snap("%s-%02d"%[key,k],key,k,1.76,270.,7.,false,true)
    for pair in [["run",8],["run",25],["prepare",30],["strike",13],["miss",28]]:
        var key=pair[0]
        if key not in beast.clips:continue
        await snap("turn-%s"%key+str(pair[1]),key,pair[1],1.84,222.,33.,false,true)
        for span in [16.,32.]:
            await snap("iso-%s-%d-%d"%[key,pair[1],int(span)],key,pair[1],span,222.,-1.,false,false,Vector3(0,.5,0),true)

func scale_set():
    baseline=place.stand_in("hound")
    baseline.position+=Vector3(2.2,0.,0.)
    keeper.position.x=-1.98
    keeper.position.z=0.
    for n in [4.1,16.,32.]:
        await snap("scale%02d"%int(n),"bite",0,n,180.,20. if n<6. else -1.,false,n<6.,Vector3(0.,.79,.0),true)
        await snap("side%02d"%int(n),"bite",0,n,218.,30. if n<6. else -1.,true,n<6.,Vector3(0.,.8,.0),true)

func test():
    args=OS.get_cmdline_user_args()
    folder=args[0]
    quality=args[1]
    atlas="" if args[2]=="none" else args[2]
    place=SetModel.new()
    root.add_child(place)
    place.build()
    keeper=place.stand_in("radan")
    keeper.rotation.y=0.
    keeper.position.x=-2.4
    keeper.position.z=-.4
    keeper.visible=false
    beast=Actor.new()
    place.add_child(beast)
    beast.setup(quality,atlas,Actor.data("mature" if quality=="E" else "motion"))
    for i in 12:await process_frame
    for op in args.slice(3):
        match op:
            "sprint":
                for k in [0,2,7,9,13,17,20,24,29,31,32,33]:
                    await snap("run-%02d"%k,"run",k,1.93,270.,11.,false,true)
                    if k in [0,2,9,24,32,33]:await snap("iso-%02d"%k,"run",k,2.1,224.,37.,false,true)
                for k in [9,12,13,14,16,17,22,25]:
                    await snap("strike-%02d"%k,"strike",k,1.96,270.,11.,false,true)
                    await snap("leap-%02d"%k,"strike",k,2.1,224.,37.,false,true)
            "tune":
                await snap("turn","bite",0,2.1,222.,32.,false,true)
                await snap("dive","strike",13,2.2,222.,39.,false,true)
                await snap("profile","run",8,1.86,270.,11.,false,true)
                await snap("trail","run",8,1.92,222.,32.,false,false)
                await snap("warm","run",8,1.92,222.,32.,true,false)
                await snap("head","strike",13,.76,231.,21.,false,true,beast.marker("Head",Vector3(0.,.77,-.904)))
            "color":
                for entry in [["bite",0],["run",8],["run",26],["strike",13],["prepare",30],["miss",28]]:
                    var clip=entry[0]
                    var tick=entry[1]
                    var tag="%s-%02d"%[clip,tick]
                    await snap("turn-"+tag,clip,tick,1.77,222.,32.,false,true)
                    await snap("profile-"+tag,clip,tick,1.64,270.,11.,false,true)
                    await snap("warm-"+tag,clip,tick,1.87,222.,32.,true)
                    var centre=beast.marker("Head",Vector3(0.,.77,-.904))
                    await snap("head-"+tag,clip,tick,.69,243.,19.,false,true,centre)
                await snap("front","bite",0,1.6,180.,5.,false,true)
                await snap("other","strike",13,1.8,137.,24.,false,true)
            "raw":await raw()
            "scale":await scale_set()
            _:push_error("Unknown take "+op)
    var file=FileAccess.open(folder+"/takes.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(frames,"\t",true,true))
    file.close()
    place.free()
    print("RESULT PASS takes ",frames.size())
    quit()
