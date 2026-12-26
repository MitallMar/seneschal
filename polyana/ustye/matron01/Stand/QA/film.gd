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
    stamp.position=Vector2(45,966 if id=="road" else 34)
    stamp.text="  "+title+"   ·   "+str(speed).replace(".",",")+"×  "
    var count=roundi(length*60.)
    details.append([id,frames,count,title,speed])
    if offset+(count-1)*speed/60.>app.route.length:errors.append("overflow "+id)
    var margin=9999.
    for i in count:
        if trial and i not in [0,int(.4*count),int(.62*count),count-1]:continue
        var u=i/float(count)
        var sec=offset+i*speed/60.
        app.apply(sec)
        if id=="pack":app.arena.set_cove(true)
        if id=="field32":
            app.arena.key.light_energy=1.03
            app.arena.env.ambient_light_energy=.55
        if id=="portrait":
            app.arena.look(Vector3(0.,.61,0.),4.19,lerpf(208.,191.,u),29.)
        elif id=="run":
            app.arena.look(app.arena.focus,4.65,lerpf(189.,214.,smoothstep(0.,1.,u)),lerpf(22.,35.,u))
        elif id=="crest":
            app.arena.look(Vector3(0.,.95,.01),3.29,lerpf(248.,211.,u),lerpf(24.,43.,u))
        elif id=="hold":
            app.arena.look(Vector3(-.08,.87,.0),3.41,lerpf(228.,193.,smoothstep(0.,1.,u)),29.)
        elif id=="grip":
            app.arena.look(Vector3(-.69,.84,-.36),1.96,lerpf(177.,158.,u),19.)
        elif id=="counter":
            app.arena.look(Vector3(.08,.98,.05),3.85,159.,45.)
        elif id=="stop":
            app.arena.look(app.dog.position+Vector3(0.,.77,0.),2.79,lerpf(261.,240.,u),17.)
        elif id=="duel":
            app.arena.look(app.arena.focus,3.01,lerpf(231.,246.,u),27.)
        elif id=="road":
            app.arena.look(Vector3(-1.,.51,1.91-3.61*smoothstep(2.15,5.1,sec)),13.55-6.10*smoothstep(2.68,6.1,sec),186.,52.)
        for who in [app.dog,app.source,app.flanker]:
            if not who.visible:continue
            for b in who.skeleton.get_bone_count():
                var q=app.arena.cam.unproject_position(who.skeleton.global_transform*who.skeleton.get_bone_global_pose(b).origin)
                margin=minf(margin,minf(minf(q.x,1920.-q.x),minf(q.y,1080.-q.y)))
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
    print("QA take ",id," ",frames," margin ",roundi(margin))
    if margin<0 and id!="grip":errors.append("framing "+id)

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
    app.apply(5.74)
    var last=[app.dog.paw(0),app.source.paw(2),app.flanker.paw(3)]
    for k in 6:await process_frame
    if last!=[app.dog.paw(0),app.source.paw(2),app.flanker.paw(3)]:errors.append("paused")
    key(KEY_RIGHT)
    if absf(app.timer-5.74-1./60.)>.0001:errors.append("step")
    key(KEY_LEFT)
    if absf(app.timer-5.74)>.0001:errors.append("rewind")
    key(KEY_X)
    if absf(app.arena.projected_height()-77.5)>.06:errors.append("scale16")
    key(KEY_C)
    if absf(app.arena.projected_height()-34.72)>.06:errors.append("scale32")
    key(KEY_Z)
    key(KEY_F)
    if not app.arena.warm:errors.append("light")
    key(KEY_F)
    for k in range(KEY_1,KEY_8+1):
        key(k);key(KEY_SPACE)
        if app.mode!=k-KEY_1:errors.append("mode")
    app.apply(.44)
    await snap("familyUI")
    for i in 33:
        key(KEY_PAGEDOWN)
        app.apply(app.route.length*.5)
        if app.dog.phase!=app.dog.clips.keys()[(i+1)%33]:errors.append("clip")
    app.control=false
    app.ui.visible=false
    for actor in [app.source,app.dog,app.flanker]:
        if not actor.scale.is_equal_approx(Vector3.ONE) or not actor.actor.scale.is_equal_approx(Vector3.ONE):errors.append("scale")
    app.select_mode(1)
    var closest=INF
    for i in 481:
        app.apply(i/60.)
        for pair in [[app.dog,app.source],[app.dog,app.flanker],[app.source,app.flanker]]:
            closest=minf(closest,pair[0].position.distance_to(pair[1].position))
    print("QA closest origins ",closest)
    if closest<1.6:errors.append("spacing")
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
    await shot("portrait",7,0,0.,2.8,.75,"БОРЗЫЕ     /     Гончая     ·     Матёрая     ·     Обходчица")
    await shot("run",0,0,.44,4.8,.75,"Общий бег     /     два темпа")
    await shot("crest",2,0,0.,2.6,.25,"Матёрая     /     светлый скол и оплечья")
    await shot("stop",4,0,1.83,3.6,.5,"Торможение     /     перенос веса вперёд")
    await shot("hold",2,0,0.,7.1,.75,"Поперёк пути     /     разворот, упор и хватка")
    await shot("grip",2,0,2.93,3.8,.4,"Хватка     /     встречное движение головы")
    await shot("counter",3,0,.08,4.55,1.,"Поворот вправо",true)
    await shot("road",1,0,.5,6.45,1.,"Перекрытие дороги     /     схема сближения")
    await shot("field16",1,1,1.55,5.5,1.,"Поле 16 м     /     выход на фланг")
    await shot("field32",1,2,2.1,4.6,1.,"Поле 32 м     /     тёплый свет",true)
    await shot("duel",6,0,0.,4.7,.75,"Выпад, удар и падение")
    await shot("pack",0,0,.43,3.9,.55,"БОРЗЫЕ     /     M2-1     ·     M2-3     ·     M2-2")
    var fp=FileAccess.open(folder+"/shots.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify({"proof":trial,"frames":frames,"shots":details,"errors":errors,"min_centres":closest},"  "))
    fp.close()
    app.free()
    captions.free()
    print("RESULT ","PASS" if not errors else "FAIL"," viewport ",errors)
    quit(0 if not errors else 1)
