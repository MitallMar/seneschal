extends SceneTree
var ui
var home:String
var quiet:bool
var tests:=0
func _initialize():
    run.call_deferred()
func expect(b:bool,label:String):
    if not b:push_error(label)
    else:tests+=1
func snap(label:String):
    if quiet:return
    for j in 4:await process_frame
    await RenderingServer.frame_post_draw
    var buffer:=root.get_texture().get_image()
    expect(buffer.get_size()==Vector2i(1920,1080),"Frame size")
    buffer.save_png(home.path_join(label+".png"))
func tap(key:int):
    var e=InputEventKey.new()
    e.keycode=key
    e.physical_keycode=key
    e.pressed=true
    root.push_input(e,true)
    var up=e.duplicate()
    up.pressed=false
    root.push_input(up,true)
func run():
    home=OS.get_cmdline_user_args()[0]
    quiet=DisplayServer.get_name()=="headless"
    ui=load("res://fork.tscn").instantiate()
    root.add_child(ui)
    await process_frame
    for i in 8:
        tap(KEY_1+i)
        expect(ui.current==i,"Subject")
        tap(KEY_F)
        expect(ui.paused,"Pause")
        var t=ui.timer
        await process_frame
        expect(ui.timer==t,"Pause drift")
        expect(ui.stage.active==ui.FILES[i][0],"Switched actor")
        await snap("active"+str(i+1))
        ui.scale_buttons[1].pressed.emit()
        expect(ui.metres==16,"Scale")
        ui.scale_buttons[2].pressed.emit()
        expect(ui.metres==32,"Scale")
        tap(KEY_RIGHT)
        expect(is_equal_approx(ui.angle,45.),"Camera")
        tap(KEY_LEFT)
        ui.scale_buttons[0].pressed.emit()
        tap(KEY_H)
        expect(not ui.menu.visible,"Hide UI")
        tap(KEY_H)
        tap(KEY_SPACE)
        expect(not ui.paused,"Play")
    tap(KEY_1)
    expect(ui.current==0 and not ui.paused,"Reset")
    await snap("first")
    print("PASS controls ",tests)
    quit()
