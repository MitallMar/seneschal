extends SceneTree
var app
var folder
var errors=[]
var n=0

func _initialize():
    call_deferred("test")

func expect(condition,label):
    n+=1
    if not condition:errors.append(label)

func key(k):
    var e=InputEventKey.new()
    e.physical_keycode=k
    e.keycode=k
    e.pressed=true
    root.push_input(e,true)
    e=e.duplicate()
    e.pressed=false
    root.push_input(e,true)

func mouse(x,y,button=MOUSE_BUTTON_LEFT):
    var e=InputEventMouseButton.new()
    e.position=Vector2(x,y)
    e.button_index=button
    e.pressed=true
    root.push_input(e,true)
    e=e.duplicate()
    e.pressed=false
    root.push_input(e,true)

func shot(tag):
    app.paused=true
    app.update_pose()
    for i in 4:await process_frame
    await RenderingServer.frame_post_draw
    var im=root.get_texture().get_image()
    expect(im.save_png(folder+"/"+tag+".png")==OK,tag)
    print("QA snap ",tag)

func test():
    folder=OS.get_cmdline_user_args()[0]
    app=load("res://lab.tscn").instantiate()
    root.add_child(app)
    for i in 8:await process_frame
    expect(app.mode==0 and app.view==0,"initial")
    app.scrub((.5+13./60.)/app.track.length)
    await shot("home")
    key(KEY_F1)
    await shot("keys")
    key(KEY_F1)
    var a=app.animal.fang()
    mouse(134,154)
    mouse(282,158)
    expect(app.lod=="M" and app.maps=="1k" and a.distance_to(app.animal.fang())<.0005,"same frame hardware")
    key(KEY_T)
    key(KEY_G)
    expect(app.lod=="L" and app.maps=="2k","low")
    key(KEY_G)
    key(KEY_T)
    key(KEY_M)
    expect(app.layer==1,"clay")
    key(KEY_M)
    await shot("shape")
    key(KEY_M)
    mouse(888,1010)
    expect(app.paused and absf(app.timer/app.active_length()-.386)<.01,"seek")
    key(KEY_PERIOD)
    key(KEY_COMMA)
    key(KEY_H)
    expect(not app.ui.visible,"clean")
    key(KEY_H)
    mouse(802,48)
    expect(app.mode==1,"scale")
    await shot("scale")
    key(KEY_X)
    expect(absf(app.field.projected_height()-77.5)<.055,"16")
    await shot("scale16")
    key(KEY_C)
    expect(absf(app.field.projected_height()-34.72)<.055,"32")
    key(KEY_3)
    expect(app.mode==2,"fight")
    for j in 3:
        key(KEY_R)
        app.advance(15.)
        await shot("ready"+str(j))
        expect(app.choice_open and app.paused,"hold")
        var frozen=app.animal.paw(1)
        key(KEY_SPACE)
        expect(app.paused and app.animal.paw(1)==frozen,"indefinite")
        if j==0:mouse(557,854)
        else:key(KEY_W if j==1 else KEY_E)
        expect(not app.paused and not app.choice_open,"unlock")
        app.advance(app.action.contact_time)
        await shot("exchange"+str(j))
        app.advance(1.7)
        expect(app.action.finished and app.action.events==[["contact","pass","cancel"][j]],"outcome "+str(j))
    await shot("end")
    key(KEY_4)
    app.advance(1.3)
    expect(app.team.animals.size()==6,"pack")
    await shot("six")
    key(KEY_RIGHT)
    key(KEY_F)
    app.advance(1.67)
    expect(app.team.animals.size()==24 and app.field.warm,"pack24")
    await shot("many")
    key(KEY_C)
    key(KEY_F)
    await shot("many32")
    key(KEY_1)
    for j in app.named.size():
        app.select_clip(j)
        app.advance(.11)
        expect(app.animal.phase in app.animal.clips,"selection "+str(j))
        if j==5:await shot("transfer")
    key(KEY_RIGHT)
    expect(app.clip_index==0,"cycle")
    mouse(600,313,MOUSE_BUTTON_WHEEL_UP)
    expect(app.span<2.6,"zoom")
    app.free()
    var ok=errors.is_empty()
    print("RESULT ","PASS" if ok else "FAIL"," viewport ",n," ",errors)
    quit(0 if ok else 1)
