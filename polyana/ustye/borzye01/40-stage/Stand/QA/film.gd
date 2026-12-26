extends SceneTree
var app
var capture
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
    capture.push_input(e,true)
    e=e.duplicate();e.pressed=false;capture.push_input(e,true)

func snap(name):
    for i in 4:await process_frame
    await RenderingServer.frame_post_draw
    var im=capture.get_texture().get_image()
    if im.get_size()!=Vector2i(3840,2160) or im.save_png(folder+"/"+name+".png")!=OK:errors.append(name)

func shot(id:String,mode:int,view:int,offset:float,length:float,speed:float,title:String,warm:=false):
    app.scale_id=view
    app.select_mode(mode)
    app.arena.set_light(warm)
    stamp.position=Vector2(45,966 if id=="road" or id.begins_with("close") else 34)
    stamp.reset_size()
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
        if id=="walk":
            app.arena.look(app.arena.focus,4.52,lerpf(149.,177.,u),lerpf(32.,17.,u))
        elif id=="trot":
            app.arena.look(app.arena.focus,4.39,lerpf(192.,212.,u),28.)
        elif id=="watch":
            app.arena.look(Vector3(0.,.76,-.22),3.97,lerpf(189.,176.,u),18.)
        elif id.begins_with("close"):
            var j=int(id.right(1))
            var lead=[app.source,app.dog,app.flanker][j]
            var y=[.783,1.13,.710][j]
            var span=[1.16,1.83,1.17][j]
            var yaw=lerpf(221.,251.,u)
            app.arena.look(lead.position+Vector3(0.,y,-[.51,.71,.51][j]),span,yaw,24.)
            for unit in [app.source,app.dog,app.flanker]:unit.visible=unit==lead
        elif id=="portrait":
            app.arena.look(Vector3(0.,.61,0.),4.19,lerpf(208.,191.,u),29.)
        elif id=="run":
            app.arena.look(app.arena.focus,4.65,lerpf(189.,214.,smoothstep(0.,1.,u)),lerpf(22.,35.,u))
        elif id=="road":
            app.arena.look(Vector3(-1.,.51,1.91-3.61*smoothstep(2.15,5.1,sec)),13.55-6.10*smoothstep(2.68,6.1,sec),186.,52.)
        var group=[app.dog,app.source,app.flanker]
        var showing=group.filter(func(unit):return unit.visible)
        if showing.size()!=(1 if id.begins_with("close") else 3):errors.append("family "+id)
        for who in group:
            if not who.scale.is_equal_approx(Vector3.ONE) or not who.actor.scale.is_equal_approx(Vector3.ONE):errors.append("scale "+id)
            if not who.visible:continue
            if id.begins_with("close"):
                var tip=app.arena.cam.unproject_position(who.fang())
                if tip.x<60. or tip.x>3780. or tip.y<20. or tip.y>2050.:errors.append("snout "+id)
                continue
            for b in who.skeleton.get_bone_count():
                var q=app.arena.cam.unproject_position(who.skeleton.global_transform*who.skeleton.get_bone_global_pose(b).origin)
                margin=minf(margin,minf(minf(q.x,3840.-q.x),minf(q.y,2160.-q.y)))
        if i==0:
            for j in 6:await process_frame
        await process_frame
        await RenderingServer.frame_post_draw
        var im=capture.get_texture().get_image()
        if im.get_size()!=Vector2i(3840,2160):errors.append("size")
        if trial:
            im.resize(1280,720,Image.INTERPOLATE_LANCZOS)
            if im.save_png(folder+"/%s-%03d.png"%[id,i])!=OK:errors.append(id)
        else:
            if im.save_jpg(folder+"/frames/%05d.jpg"%frames,.97)!=OK:errors.append(id)
            if i==int(count*.4):
                if im.save_png(folder+"/"+id+".png")!=OK:errors.append("poster")
        frames+=1
    print("QA take ",id," ",frames," margin ",roundi(margin))
    if margin<0 and not id.begins_with("close"):errors.append("framing "+id)

func test():
    var args=OS.get_cmdline_user_args()
    folder=args[0]
    trial=args[1]=="proof"
    app=load("res://lab.tscn").instantiate()
    capture=SubViewport.new()
    capture.size=Vector2i(3840,2160)
    capture.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    root.add_child(capture)
    capture.add_child(app)
    app.ui.scale=Vector2(2,2)
    var mirror=TextureRect.new()
    mirror.texture=capture.get_texture()
    mirror.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    mirror.size=Vector2(1920,1080)
    root.add_child(mirror)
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
    if absf(app.arena.projected_height()*.5-77.5)>.06:errors.append("scale16")
    key(KEY_C)
    if absf(app.arena.projected_height()*.5-34.72)>.06:errors.append("scale32")
    key(KEY_Z)
    key(KEY_F)
    if not app.arena.warm:errors.append("light")
    key(KEY_F)
    for k in range(KEY_1,KEY_8+1):
        key(k);key(KEY_SPACE)
        if app.mode!=k-KEY_1:errors.append("mode")
    app.apply(.44)
    await snap("familyUI")
    for k in [KEY_9,KEY_0,KEY_B]:
        key(k);key(KEY_SPACE)
        app.apply(2.2)
        if not app.flanker.visible or not app.source.visible:errors.append("family mode")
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
    captions=CanvasLayer.new();capture.add_child(captions);captions.scale=Vector2(2,2)
    stamp=Label.new();captions.add_child(stamp)
    stamp.position=Vector2(45,34)
    stamp.add_theme_font_size_override("font_size",27)
    stamp.add_theme_color_override("font_color",Color("f9d99d"))
    var box=StyleBoxFlat.new()
    box.bg_color=Color("11181fdf")
    box.set_content_margin_all(16);box.set_corner_radius_all(7)
    stamp.add_theme_stylebox_override("normal",box)
    await shot("portrait",7,0,0.,3.55,.8,"БОРЗЫЕ     /     Гончая     ·     Матёрая     ·     Обходчица")
    await shot("walk",9,0,.26,4.85,1.,"Шаг     /     один масштаб")
    await shot("trot",10,0,.23,4.25,.95,"Рысь     /     тропа")
    await shot("run",0,0,.48,5.,.8,"Погоня     /     общий бег")
    await shot("close0",9,0,1.,2.85,.68,"Гончая     /     щека и оплечья")
    await shot("close1",9,0,1.,2.85,.68,"Матёрая     /     светлый скол")
    await shot("close2",9,0,1.,2.85,.68,"Обходчица     /     узкий корпус")
    await shot("watch",11,0,1.38,3.8,.64,"Общая стойка     /     хватка")
    await shot("road",1,0,.5,6.45,1.,"Перекрытие дороги     /     схема сближения")
    await shot("field16",1,1,1.55,4.95,1.,"Поле 16 м     /     на фланге")
    await shot("field32",1,2,2.1,4.6,1.,"Поле 32 м     /     тёплый свет",true)
    await shot("pack",0,0,.43,4.55,.55,"БОРЗЫЕ     /     общий окрас")
    var fp=FileAccess.open(folder+"/shots.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify({"proof":trial,"frames":frames,"shots":details,"errors":errors,"min_centres":closest},"  "))
    fp.close()
    mirror.free()
    capture.free()
    print("RESULT ","PASS" if not errors else "FAIL"," viewport ",errors)
    quit(0 if not errors else 1)
