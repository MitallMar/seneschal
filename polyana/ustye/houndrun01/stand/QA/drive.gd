extends SceneTree
var lab
var folder
var errors=[]
var n=0
func _initialize():
    call_deferred("test")

func check(pass_test:bool,what:String):
    n+=1
    if not pass_test:
        print("FAIL ",what)
        errors.append(what)

func mouse(p:Vector2,key=MOUSE_BUTTON_LEFT,down=true):
    var e=InputEventMouseButton.new()
    e.position=p
    e.global_position=p
    e.button_index=key
    e.pressed=down
    e.button_mask=1<<(key-1) if down else 0
    root.push_input(e,true)
    await process_frame

func move(p:Vector2,delta:Vector2,mask:int):
    var e=InputEventMouseMotion.new()
    e.position=p
    e.global_position=p
    e.relative=delta
    e.button_mask=mask
    root.push_input(e,true)
    await process_frame

func click(key:String):
    var p=lab.controls[key].get_global_rect().get_center()
    await move(p,Vector2.ZERO,0)
    await mouse(p)
    await mouse(p,1,false)

func key(code,shift=false):
    for pressed in [true,false]:
        var e=InputEventKey.new()
        e.keycode=code
        e.physical_keycode=code
        e.shift_pressed=shift
        e.pressed=pressed
        Input.parse_input_event(e)
        await process_frame
    await process_frame

func test():
    folder=OS.get_cmdline_user_args()[0]
    lab=load("res://lab.tscn").instantiate()
    root.add_child(lab)
    for i in 12:await process_frame
    check(lab.frame==20.75 and lab.clip=="run","author frame")
    await click("extend")
    check(lab.frame==3. and abs(lab.parts[1].angles().x-12)<.1,"reach")
    await click("land")
    check(lab.frame==9. and abs(lab.parts[1].angles().x-12)<.1,"support")
    await key(KEY_1)
    check(lab.frame==20.75,"issue")
    await click("prev")
    check(lab.frame==19.75,"prev")
    await click("next")
    check(lab.frame==20.75,"next")
    await key(KEY_RIGHT,true)
    check(lab.frame==21.,"step")
    await mouse(Vector2(960,900))
    await mouse(Vector2(960,900),1,false)
    check(lab.frame==17,"chart")
    await click("play")
    for i in 15:await process_frame
    check(lab.playing and lab.frame!=17.,"playing")
    await key(KEY_SPACE)
    check(not lab.playing,"pause")
    await click("bones")
    check(lab.bones,"bones")
    await click("solo")
    check(lab.solo and not lab.parts[0].visible,"solo")
    await click("solo")
    check(not lab.solo,"restore pair")
    var az=lab.az
    await mouse(Vector2(810,450))
    await move(Vector2(850,460),Vector2(40,10),1)
    await mouse(Vector2(850,460),1,false)
    check(abs(az-lab.az)>.02,"orbit")
    await mouse(Vector2(810,450),MOUSE_BUTTON_WHEEL_UP)
    await mouse(Vector2(810,450),MOUSE_BUTTON_WHEEL_UP,false)
    check(lab.zoom<1.,"zoom")
    await click("reset")
    check(lab.zoom==1. and lab.view==0 and not lab.bones,"reset")
    for j in 5:
        await key(KEY_DOWN)
        check(lab.clip==lab.NAMES.keys()[(j+1)%5],"clip")
    for i in 6:
        lab.controls.camera.select(i)
        lab.controls.camera.item_selected.emit(i)
        await process_frame
        check(lab.view==i,"camera")
    lab.command("solo")
    lab.go(3.)
    for j in [4,5]:
        lab.select_view(j)
        for k in 4:
            lab.az=PI*k/2.
            lab.refresh()
            for s in 2:
                if int(lab.warm)!=s:await key(KEY_L)
                for i in 3:await process_frame
                await RenderingServer.frame_post_draw
                check(root.get_texture().get_image().save_png(folder+"/field-%d-%d-%d.png"%[j,k,s])==OK,"field")
    lab.free()
    if errors:quit(1)
    else:
        print("RESULT PASS UI checks ",n)
        quit()
