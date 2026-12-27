extends SceneTree
var ui
var out:String
var checks:=0
func _initialize():
    run.call_deferred()

func ensure(ok,txt):
    checks+=1
    if not ok:
        push_error(txt)
        quit(1)
        return false
    return true

func shot(file):
    for i in 4:await RenderingServer.frame_post_draw
    var image=root.get_texture().get_image()
    ensure(image.save_png(out.path_join(file+".png"))==OK,file)
    for k in ui.btn:
        var b=ui.btn[k]
        if b.is_visible_in_tree():
            ensure(b.get_global_rect().end.x<=ui.size.x+.1 and b.get_global_rect().end.y<=ui.size.y+.1,"Layout "+str(k))

func click(id):
    var p=ui.btn[id].get_global_rect().get_center()
    for down in [true,false]:
        var e=InputEventMouseButton.new()
        e.position=p
        e.global_position=p
        e.button_index=MOUSE_BUTTON_LEFT
        e.pressed=down
        root.push_input(e,true)
        await process_frame
    await process_frame
    ensure(ui.btn[id].visible,"Invisible "+id)

func key(k):
    for down in [true,false]:
        var e=InputEventKey.new()
        e.keycode=k
        e.pressed=down
        root.push_input(e,true)
        await process_frame
    await process_frame

func run():
    out=OS.get_cmdline_user_args()[0]
    ui=load("res://main.tscn").instantiate()
    root.add_child(ui)
    await shot("Start")
    print("SIZE ",ui.size," ",ui.panes[1].size)
    await click("move4")
    await click("jump1")
    ensure(ui.act=="Ambush" and abs(ui.seconds-.9)<.001,"warning")
    await click("special")
    ensure(ui.bays[1].marker.visible and not ui.bays[0].marker.visible,"Footprint")
    await shot("Arc")
    await click("bank")
    await click("jump0")
    ensure(ui.bays[0].field.visible and ui.bays[1].field.visible,"Cover")
    await shot("Ambush")
    await click("jump2")
    await click("view3")
    ensure(ui.bays[0].cam.size==16.,"16 m")
    await click("view4")
    ensure(ui.bays[1].cam.size==32.,"32 m")
    await key(KEY_2)
    ensure(ui.key=="F03" and ui.act=="Snatch","F03")
    await click("jump1")
    await click("view2")
    ensure(ui.bays[0].strap.visible and ui.bays[1].strap.visible,"Belt")
    await shot("Belt")
    await click("special")
    ensure(not ui.bays[1].strap.visible,"Remove belt")
    await key(KEY_SPACE)
    for i in range(4):await process_frame
    await key(KEY_SPACE)
    ensure(not ui.playing and ui.seconds>.705,"Play")
    var stamp=ui.seconds
    for i in 2:await process_frame
    ensure(ui.seconds==stamp,"Pause")
    await key(KEY_RIGHT)
    ensure(abs(ui.seconds-(round(stamp*30.)+1)/30.)<.0001,"Next")
    await key(KEY_LEFT)
    await click("speed")
    ensure(ui.speed==1.,"Speed")
    await click("warm")
    await click("single")
    ensure(ui.single and ui.warm and not ui.panes[0].visible,"Full")
    await click("view1")
    await shot("Face")
    await key(KEY_V)
    await key(KEY_R)
    await click("move0")
    for t in [.999,1.,1.999,2.,2.399,2.4,3.8,4.]:
        ui.scrub(t)
        await process_frame
        await process_frame
        var a=ui.bays[0]
        var b=ui.bays[1]
        ensure(a.center.distance_to(b.center)<.00001,"path")
        var bone=a.rig.find_bone("palm.R")
        var p=a.rig.get_bone_global_pose(bone).origin
        var q=b.rig.get_bone_global_pose(b.rig.find_bone("palm.R")).origin
        ensure(p.distance_to(q)<.00001,"pivot")
    ensure(abs(ui.bays[1].center.x+.7253333333*1.38)<.0001,"Root once")
    for j in 7:
        await click("display_pass")
        ensure(ui.display_pass==(j+1)%7,"pass")
        if j==5:await shot("Silhouette")
    await click("reset")
    await key(KEY_1)
    for k in ["K01","F03"]:
        await click(k)
        for i in 4:
            ui.lists[1].item_selected.emit(i)
            await process_frame
            await process_frame
            ensure(ui.bays[1].tag==k+ui.VERSIONS[i],"variant")
    await click("spin")
    var angle=ui.az
    await process_frame
    await process_frame
    ensure(angle!=ui.az,"orbit")
    await click("reset")
    await click("flip")
    ensure(abs(ui.az-67.)<.01,"Flip")
    var pt=ui.panes[1].get_global_rect().get_center()
    var e=InputEventMouseButton.new()
    e.position=pt
    e.global_position=pt
    e.button_index=MOUSE_BUTTON_WHEEL_UP
    e.pressed=true
    root.push_input(e,true)
    await process_frame
    ensure(ui.zoom<1.,"Wheel")
    await click("reset")
    await shot("Ferry")
    print("UI ",checks)
    print("INPUT OK")
    quit()
