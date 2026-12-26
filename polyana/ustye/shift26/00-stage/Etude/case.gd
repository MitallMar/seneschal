extends "res://capture.gd"
var kit={}
var notes=[]
func shoot():
    orders=OS.get_cmdline_user_args()
    headless=DisplayServer.get_name()=="headless"
    destination=orders[0]
    stage=preload("res://ambush.gd").new()
    root.add_child(stage)
    stage.build(false)
    for arg in orders.slice(1):
        if arg.begins_with("K0") and "=" in arg:
            var job=arg.split("=")
            stage.install(job[0],job[1],float(job[2]))
            kit[job[0]]=job[1]
    if orders.has("field") or orders.has("sample"):
        await field()
    if orders.has("clip"):
        stage.setup_trap(1)
        stage.arrange("ready")
        stage.action_camera()
        for i in 12:await process_frame
        var movie_dir=destination.path_join("K01")
        DirAccess.make_dir_recursive_absolute(movie_dir)
        for i in 111:
            var time=clampf(i/30.-.5,0.,1.9)
            if i>=42:time=clampf(i/30.-1.21,.9,1.9)
            stage.pose(time)
            await RenderingServer.frame_post_draw
            var img=root.get_texture().get_image()
            if img.save_jpg(movie_dir.path_join("%04d.jpg"%i),.976)!=OK:push_error("Failed movie image")
        print("PASS movie K01 111")
        await frame("end_K01")
    if orders.has("demo"):
        stage.setup_trap(1)
        stage.wide()
        await frame("hush")
        stage.arrange("caught")
        stage.pose(.9)
        stage.risk.visible=true
        await frame("stand")
        stage.action_camera()
        await frame("aim")
        stage.pose(1.4)
        await frame("hit")
        stage.risk.visible=false
        stage.arrange("flank")
        await frame("edge")
    if orders.has("group"):await group()
    if orders.has("trial"):await trial()
    print("SUMMARY images ",counter," assets ",kit)
    quit()

func group():
    var items=stage.hunters.values()
    for i in items.size():
        var animal=items[i]
        animal.visible=true
        animal.origin=stage.floor_at(stage.DRY+Vector2(-1.+(i-1)*3.65,0.))
        animal.rotation.y=deg_to_rad(-12.)
        animal.act_at(.61,false)
    stage.wide()
    await frame("compare_16")
    stage.wide(32.)
    await frame("compare_32")

func trial():
    for k in [1,0,2,-1]:
        stage.setup_trap(k)
        stage.wide()
        await frame("road"+str(k))

func field():
    var all:={}
    var slots=[1] if orders.has("sample") else [1,0,2,-1]
    for k in slots:
        var tag="p"+str(k+1)
        stage.setup_trap(k)
        var captures={}
        all[tag]=captures
        var scenes=[["road","approach",0.,false],["go","detour",0.,false]]
        if k>=0:
            scenes+=[["warn","caught",.9,true],["ready","ready",.9,false],
                ["evade","out",1.4,true],["hit","wound",1.4,true],["attack","flank",1.83,false],
                ["block","shield",1.27,true],["miss","approach",1.4,true],["retreat","out",1.9,false]]
        for x in scenes:
            stage.arrange(x[1])
            stage.pose(x[2])
            stage.risk.visible=x[3]
            stage.wide()
            await frame(tag+"_"+x[0],4)
            captures[x[0]]=stage.pin()
            if x[0] in ["road","warn","attack","hit","ready","evade","block","miss","retreat","go"]:
                stage.wide(32.)
                await frame(tag+"_"+x[0]+"_32",3)
                captures[x[0]+"_32"]=stage.pin()
            if x[0] in ["warn","evade","attack","hit","block","miss","ready","retreat"] or (k>=0 and x[0]=="road"):
                stage.action_camera()
                await frame(tag+"_"+x[0]+"_detail",3)
                captures[x[0]+"_detail"]=stage.pin()
    if not headless:
        var file=FileAccess.open(destination.path_join("positions.json"),FileAccess.WRITE)
        file.store_string(JSON.stringify(all,"  "))
        file.close()
