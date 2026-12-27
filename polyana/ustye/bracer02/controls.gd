extends Node
# As in Axe01, viewport events must arrive on a Node even if the host is a SceneTree.
func _input(e):
    get_tree().handle_control(e)

func tap(key):
    for pressed in [true,false]:
        var event=InputEventKey.new()
        event.physical_keycode=key
        event.keycode=key
        event.pressed=pressed
        get_viewport().push_input(event,true)
        await get_tree().process_frame

func press(mouse,point):
    for down in [true,false]:
        var event=InputEventMouseButton.new()
        event.pressed=down
        event.button_index=mouse
        event.position=point
        get_viewport().push_input(event,true)
        await get_tree().process_frame

func validate():
    var desk=get_tree()
    await tap(KEY_4)
    assert(desk.slots[0]==3)
    await tap(KEY_Q)
    assert(desk.slots[1]==0)
    await tap(KEY_X)
    assert(desk.slots==[0,3])
    await tap(KEY_W)
    await tap(KEY_TAB)
    assert(desk.fov==1)
    await tap(KEY_5)
    assert(desk.dual and desk.assisted and desk.responds(1) and not desk.responds(0))
    assert(desk.fov==6 and desk.clip==5 and desk.stopped and desk.clock==9.)
    await tap(KEY_G)
    assert(not desk.guide and desk.responds(1))
    await tap(KEY_G)
    assert(desk.guide)
    await tap(KEY_T)
    assert(not desk.assisted and not desk.responds(1))
    await tap(KEY_T)
    await tap(KEY_L)
    assert(desk.low)
    await tap(KEY_M)
    assert(desk.paint==1)
    await tap(KEY_B)
    assert(not desk.panes[0].pair[0].visible)
    await tap(KEY_B)
    assert(desk.panes[0].pair[0].visible)
    await tap(KEY_H)
    assert(not desk.hud.visible)
    await tap(KEY_H)
    await tap(KEY_RIGHT)
    assert(desk.clip==0 and not desk.stopped)
    var before=desk.clock
    for i in 4:await desk.process_frame
    assert(not is_equal_approx(before,desk.clock))
    await tap(KEY_SPACE)
    assert(desk.stopped)
    before=desk.clock
    await tap(KEY_UP)
    assert(abs(desk.clock-before-1.)<.01)
    await tap(KEY_DOWN)
    assert(abs(desk.clock-before)<.01)
    var prev=desk.zoom
    await press(MOUSE_BUTTON_WHEEL_UP,Vector2(350,350))
    assert(desk.zoom<prev)
    var angle=desk.az
    var e=InputEventMouseMotion.new()
    e.position=Vector2(340,350)
    e.button_mask=MOUSE_BUTTON_MASK_LEFT
    e.relative=Vector2(28,0)
    get_viewport().push_input(e,true)
    await desk.process_frame
    assert(desk.az<angle)
    await press(MOUSE_BUTTON_LEFT,Vector2(80,40))
    assert(desk.slots[0]==2)
    await tap(KEY_0)
    assert(desk.zoom==1.)
    print("BR_INPUT_OK keys mouse wheel clock")
    await tap(KEY_ESCAPE)
