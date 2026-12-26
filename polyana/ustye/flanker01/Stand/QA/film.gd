extends SceneTree
var app
var folder
var errors=[]
var frames=0
var trial=true
var captions
var stamp
var details=[]
func _initialize():
    call_deferred("test")

func key(k):
    var e=InputEventKey.new()
    e.physical_keycode=k;e.keycode=k;e.pressed=true
    root.push_input(e,true)
    e=e.duplicate();e.pressed=false;root.push_input(e,true)

func snap(name):
    for i in 4:await process_frame
    await RenderingServer.frame_post_draw
    var im=root.get_texture().get_image()
    if im.get_size()!=Vector2i(1920,1080) or im.save_png(folder+"/"+name+".png")!=OK:errors.append(name)

func shot(id:String,mode:int,view:int,offset:float,length:float,speed:float,title:String,warm:=false):
    app.scale_id=view
    app.select_mode(mode)
    app.arena.set_light(warm)
    if id=="hero" or id=="mirror":app.arena.set_cove(true)
    stamp.text="  "+title+"   ·   "+str(speed).replace(".",",")+"×  "
    var count=roundi(length*60.)
    details.append([id,frames,count,title,speed])
    for i in count:
        if trial and i not in [0,int(.4*count),int(.62*count),count-1]:continue
        var u=i/float(count)
        var sec=offset+i*speed/60.
        if mode==2:sec=fposmod(sec,app.route.length)
        app.apply(sec)
        if id=="hero" or id=="mirror":
            var key_name="flankRight" if id=="hero" else "flankLeft"
            var actor=app.dog
            actor.pose(key_name,sec)
            var aim=actor.position+Vector3(0.,.50,.0)
            var yaw=rad_to_deg(actor.rotation.y)+(lerpf(193.,223.,u) if id=="hero" else lerpf(257.,237.,u))
            app.arena.look(aim,2.77,yaw,lerpf(38.,46.,u))
        elif id=="profile":
            app.arena.look(app.dog.position+Vector3(0.,.49,.12),2.16,lerpf(259.,283.,u),13.)
        elif id=="family":
            app.arena.look(Vector3(0.,.50,0.),3.8,lerpf(218.,199.,u),28.)
        elif id=="dash":
            app.arena.look(app.dog.position+Vector3(0.,.50,0.),3.19,216.-75.*smoothstep(2.38,4.6,sec),23.)
        if i==0:
            for j in 6:await process_frame
        await process_frame
        await RenderingServer.frame_post_draw
        var im=root.get_texture().get_image()
        if im.get_size()!=Vector2i(1920,1080):errors.append("size")
        if trial:
            if im.save_png(folder+"/%s-%03d.png"%[id,i])!=OK:errors.append(id)
        else:
            if im.save_jpg(folder+"/frames/%05d.jpg"%frames,.97)!=OK:errors.append(id)
            if i==int(count*.4):
                if im.save_png(folder+"/"+id+".png")!=OK:errors.append("poster")
        frames+=1
    print("QA take ",id," ",frames)

func test():
    var args=OS.get_cmdline_user_args()
    folder=args[0]
    trial=args[1]=="proof"
    app=load("res://lab.tscn").instantiate()
    root.add_child(app)
    app.paused=true
    for i in 12:await process_frame
    key(KEY_2);key(KEY_SPACE)
    if not app.paused or app.mode!=1:errors.append("choice")
    var last=app.dog.paw(0)
    for k in 6:await process_frame
    if last!=app.dog.paw(0):errors.append("paused")
    key(KEY_RIGHT)
    if absf(app.timer-1./60.)>.0001:errors.append("step")
    key(KEY_X)
    if absf(app.arena.projected_height()-77.5)>.06:errors.append("scale16")
    key(KEY_C)
    if absf(app.arena.projected_height()-34.72)>.06:errors.append("scale32")
    key(KEY_Z)
    key(KEY_F)
    if not app.arena.warm:errors.append("light")
    key(KEY_3);key(KEY_SPACE)
    app.apply(0.)
    if not app.source.visible:errors.append("source")
    await snap("familyUI")
    for mode in [KEY_1,KEY_2,KEY_4,KEY_5]:
        key(mode);key(KEY_SPACE)
        if app.mode!=mode-KEY_1:errors.append("mode")
    app.control=false
    app.ui.visible=false
    for n in [0,1]:
        app.select_mode(n)
        app.apply(2.56666667+34./60.)
        app.arena.set_light(false)
        app.arena.set_cove(true)
        var centre=app.dog.position+Vector3(0.,.5,0.)
        app.arena.look(centre,2.56,rad_to_deg(app.dog.rotation.y)+(242 if n==0 else 207),43.)
        await snap("curve"+str(n))
    if args[1]=="ui":
        app.free()
        print("RESULT ","PASS" if not errors else "FAIL"," viewport ",errors)
        quit(0 if not errors else 1);return
    if not trial:DirAccess.make_dir_absolute(folder+"/frames")
    captions=CanvasLayer.new();root.add_child(captions)
    stamp=Label.new();captions.add_child(stamp)
    stamp.position=Vector2(45,34)
    stamp.add_theme_font_size_override("font_size",27)
    stamp.add_theme_color_override("font_color",Color("f9d99d"))
    var box=StyleBoxFlat.new()
    box.bg_color=Color("11181fdf")
    box.set_content_margin_all(16);box.set_corner_radius_all(7)
    stamp.add_theme_stylebox_override("normal",box)
    await shot("hero",1,0,0.,4.25,.4,"Обходчица   /   Поворот вправо")
    await shot("family",2,0,0.,3.4,.5,"Гончая слева, Обходчица справа")
    await shot("profile",3,0,2.65,3.8,1.,"Переход с рыси на бег")
    await shot("dash",1,0,1.38,5.6,1.,"По дуге к цели")
    await shot("mirror",0,0,0.,3.4,.5,"Поворот влево",true)
    await shot("near",0,1,1.63,5.54,1.,"Вид сверху   /   16 м")
    await shot("far",1,2,1.63,5.54,1.,"Вид сверху   /   32 м",true)
    var fp=FileAccess.open(folder+"/shots.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify({"fps":60,"frames":frames,"chapters":details,"proof":trial,"errors":errors}))
    fp.close()
    captions.free();app.free()
    print("RESULT ","PASS" if not errors else "FAIL"," film ",frames,errors)
    quit(0 if not errors else 1)
