extends SceneTree
# Input is confined to this standalone viewport.
var lab
var folder
var errors=[]
var n=0
var images=0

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

func click(id:String):
    var b=lab.buttons[id]
    var p=b.position+b.size/2
    await mouse(p)
    await mouse(p,MOUSE_BUTTON_LEFT,false)

func key(code,shift=false):
    for down in [true,false]:
        var event=InputEventKey.new()
        event.keycode=code
        event.physical_keycode=code
        event.shift_pressed=shift
        event.pressed=down
        root.push_input(event,true)
        await process_frame

func move(p:Vector2,delta:Vector2,mask:int):
    var e=InputEventMouseMotion.new()
    e.position=p
    e.global_position=p
    e.relative=delta
    e.button_mask=mask
    root.push_input(e,true)
    await process_frame

func capture(tag:String):
    for i in 4:await process_frame
    await RenderingServer.frame_post_draw
    var im=root.get_texture().get_image()
    check(im.save_png(folder+"/"+tag+".png")==OK,"write "+tag)
    images+=1

func option(id:String,i:int):
    var opt=lab.buttons[id]
    opt.select(i)
    opt.item_selected.emit(i)
    await process_frame

func bounds():
    for k in lab.buttons:
        var a=lab.buttons[k]
        if not a.visible:continue
        check(a.position.x>=0 and a.position.x+a.size.x<=1920 and a.position.y+a.size.y<=1080,"outside "+k)
        for t in lab.buttons:
            var b=lab.buttons[t]
            if t<=k or not b.visible:continue
            check(not a.get_rect().intersects(b.get_rect()),"overlap "+k+" and "+t)

func angles():
    for i in 2:
        var f=lab.fields[i]
        var p=f.heads
        for s in 2:
            var j=11+s*5
            var bend=rad_to_deg((p[j+2]-p[j+1]).angle_to(p[j+3]-p[j+2]))
            var expected=lab.charts[i].angle[roundi(lab.frame*4)][s]
            check(abs(bend-expected)<.01,"wrist "+str([lab.clip,lab.mode,lab.frame,s,i,bend,expected]))

func test():
    folder=OS.get_cmdline_user_args()[0]
    lab=load("res://lab.tscn").instantiate()
    root.add_child(lab)
    for i in 6:await process_frame
    check(lab.frame==20.75 and not lab.playing and lab.ver=="v10","initial")
    check(lab.fields[0].vp.size.x>100 and lab.fields[1].vp.size.y>100,"viewports")
    angles()
    bounds()
    await capture("first")
    await click("v11")
    check(lab.ver=="v11" and lab.versions==["v11","v11"],"version")
    angles()
    await capture("new")
    await key(KEY_TAB)
    check(lab.layout==1 and lab.versions==["v10","v11"],"two captures")
    angles()
    await key(KEY_2)
    check(lab.frame==3.,"reach")
    await capture("reach")
    await key(KEY_TAB)
    check(lab.layout==2 and lab.methods==["ref","ref"],"two references")
    angles()
    await key(KEY_TAB)
    check(lab.methods[0]=="stock" and lab.methods[1]==lab.method,"two methods")
    await key(KEY_TAB)
    await key(KEY_3)
    check(lab.frame==9.,"touch")
    await key(KEY_RIGHT,true)
    check(lab.frame==9.25,"quarter")
    angles()
    await click("prev")
    check(lab.frame==8.25,"frame step")
    await click("next")
    await click("play")
    var start=lab.anim_steps
    for i in 8:await process_frame
    check(lab.playing and lab.anim_steps>=start+6 and lab.frame!=9.25,"play")
    await key(KEY_SPACE)
    check(not lab.playing,"pause")
    await key(KEY_HOME)
    await key(KEY_LEFT)
    check(lab.frame==0.,"clamp low")
    await key(KEY_END)
    await key(KEY_RIGHT)
    check(lab.frame==lab.last,"clamp high")
    angles()
    await key(KEY_SPACE)
    check(lab.frame<lab.last,"wrap")
    await key(KEY_SPACE)
    var centre=lab.PLOT.get_center()
    await mouse(centre)
    check(abs(lab.frame-17.)<.1,"scrub")
    await move(centre+Vector2(5000,0),Vector2(5000,0),1)
    await mouse(centre,MOUSE_BUTTON_LEFT,false)
    check(lab.frame==lab.last and lab.drag=="","drag end")
    var p=Vector2(563,513)
    var before=lab.az
    await mouse(p)
    await move(p+Vector2(100,20),Vector2(100,20),1)
    await mouse(p,MOUSE_BUTTON_LEFT,false)
    check(before!=lab.az,"orbit")
    await mouse(p,MOUSE_BUTTON_RIGHT)
    await move(p+Vector2(52,21),Vector2(52,21),2)
    await mouse(p,MOUSE_BUTTON_RIGHT,false)
    check(lab.pan.length()>.01,"pan")
    var scale=lab.span
    await mouse(p,MOUSE_BUTTON_WHEEL_UP)
    await mouse(p,MOUSE_BUTTON_WHEEL_UP,false)
    check(lab.span<scale,"zoom")
    await click("reset")
    check(lab.pan==Vector3.ZERO and lab.camera_id==0 and lab.span==1.75,"reset")
    await click("f1")
    await click("leg")
    check(lab.side==0,"left")
    await click("f2")
    check(lab.side==1,"right")
    await click("film")
    check(lab.inputs and lab.film.textures.size()==3 and lab.film.frame_idx==3,"film")
    await capture("pixels")
    await key(KEY_B)
    check(not lab.film.markers,"unannotated")
    await capture("raw")
    await key(KEY_B)
    await key(KEY_T)
    check(lab.film.ideal,"truth")
    await key(KEY_ESCAPE)
    check(not lab.inputs,"back")
    await key(KEY_H)
    check(lab.help and not lab.playing,"help")
    await capture("help")
    await key(KEY_ESCAPE)
    await key(KEY_P)
    check(lab.charts[1].err[roundi(lab.frame*4)]==lab.charts[1].err.max(),"peak")
    await key(KEY_G)
    check(lab.ghost and lab.fields[1].ghost.visible,"ghost")
    await key(KEY_G)
    await key(KEY_B)
    check(not lab.bones,"hide bones")
    for cam in lab.Menu.ANGLES.size():
        await option("camera",cam)
        check(lab.fields[1].cam.size>0. and lab.camera_id==cam,"camera")
        for light in 2:
            if lab.warm!=bool(light):await key(KEY_T)
            check(lab.fields[0].cam.environment.ambient_light_energy>0.,"light")
            if cam in [1,5,6,7]:await capture("camera-%d-%d"%[cam,light])
    await key(KEY_R)
    await key(KEY_T)
    await key(KEY_B)
    for c in lab.Menu.NAMES.size():
        await option("clip",c)
        check(not lab.playing and lab.clip==lab.Menu.NAMES.keys()[c],"clip")
        lab.go(lab.last*.5)
        for m in lab.Menu.MODES.size():
            await option("mode",m)
            check(lab.mode==lab.Menu.MODES.keys()[m],"mode")
            check(lab.buttons.method.item_count==lab.method_keys.size(),"compatible")
            for k in lab.method_keys.size():
                var opt=lab.buttons.method
                opt.select(k)
                opt.item_selected.emit(k)
                check(lab.fields[1].hound.method==lab.method_keys[k],"method")
                angles()
            if c==4 and m==0:await capture("turn")
        await key(KEY_I)
        check(lab.film.frame_idx==roundi(lab.frame) and lab.film.textures[0].get_width()==448,"nearest shutter")
        await option("mode",2)
        check(lab.film.textures[0].get_width()==365 and lab.film.panels==3,"budget")
        await key(KEY_I)
    bounds()
    await key(KEY_1)
    check(lab.clip=="run" and lab.frame==20.75 and lab.side==1,"preset")
    await key(KEY_V)
    check(lab.ver=="v10","switch back")
    for i in lab.Menu.SPEEDS.size():
        await option("rate",i)
        check(lab.speed==i,"speed")
    for k in range(4,9):
        await key(KEY_F4+k-4)
        angles()
        if k==5:check(lab.clip=="leapLeft360" and lab.method=="stock","turn failure")
        if k==6:check(int(lab.charts[1].flags[35][1])&3!=0,"new contact")
        if k==7:check(int(lab.charts[1].flags[35][1])==0,"third view contact")
        if k==8:check(lab.mode=="trio" and lab.method=="edge" and lab.layout==1,"export preset")
        await capture("f%d"%k)
    print("RESULT ", "PASS" if errors.is_empty() else "FAIL", " checks=",n," screenshots=",images)
    lab.free()
    quit(0 if errors.is_empty() else 1)
