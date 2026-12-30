extends SceneTree
# Automated UI regression in a private stage.
func _initialize():
    start.call_deferred()

func need(ok:bool,what:String):
    if not ok:
        push_error(what)
        quit(2)
        return false
    return true

func press_key(key):
    for down in [true,false]:
        var evt=InputEventKey.new()
        evt.keycode=key
        evt.pressed=down
        Input.parse_input_event(evt)
        await process_frame

func click_control(b):
    for down in [true,false]:
        var evt=InputEventMouseButton.new()
        evt.button_index=MOUSE_BUTTON_LEFT
        evt.position=b.get_global_rect().get_center()
        evt.global_position=evt.position
        evt.pressed=down
        Input.parse_input_event(evt)
        await process_frame

func start():
    var scene=load("res://stage.tscn").instantiate()
    root.add_child(scene)
    for i in 6:await process_frame
    if not need(scene.f>0.0 and scene.playing,"play"):return
    await press_key(KEY_SPACE)
    if not need(not scene.playing,"pause"):return
    var prev=scene.f
    await press_key(KEY_RIGHT)
    if not need(scene.f==round(prev)+1,"step"):return
    await click_control(scene.controls[3])
    if not need(scene.clip==3 and scene.playing,"left button"):return
    await press_key(KEY_5)
    if not need(scene.clip==4,"right key"):return
    scene.jump(102)
    if not need(scene.puff.visible and scene.puff.beads.visible_instance_count>0,"discharge"):return
    await click_control(scene.fx_btn)
    if not need(not scene.puff.visible,"disable"):return
    await press_key(KEY_F)
    if not need(scene.puff.visible,"restore"):return
    await press_key(KEY_H)
    if not need(not scene.ui.visible,"hide"):return
    await press_key(KEY_H)
    if not need(scene.ui.visible,"restore menu"):return
    for i in range(4):
        scene.preset(i)
        await process_frame
        if not need(abs(scene.cam.size/root.size.y-scene.SPANS[i]/448.)<.00001,"zoom"):return
    await press_key(KEY_R)
    if not need(scene.large==-1,"reset"):return
    await click_control(scene.auto_btn)
    if not need(scene.demo and scene.clip==0,"playlist"):return
    for i in 8:
        scene.f=scene.duration()
        await process_frame
        if not need(scene.clip==scene.DEMO[(i+1)%8],"playlist transition"):return
    await press_key(KEY_8)
    scene.f=scene.duration()
    await process_frame
    if not need(not scene.playing and scene.clip==7,"hold last"):return
    print("CONTROLS OK")
    scene.free()
    quit()
