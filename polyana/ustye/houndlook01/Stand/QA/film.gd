extends SceneTree
var app
var capture
var folder
var errors=[]
var frames=0
var details=[]
var request
var cinema=false
var output=Vector2i(1920,1080)
var delta_paw=0.
var delta_pose=0.
var samples=0
const MAIN=[0,1,2,3]
const BONUS=[0,3,4,5]

func _initialize():call_deferred("test")

func key(k):
    var e=InputEventKey.new()
    e.physical_keycode=k;e.keycode=k;e.pressed=true
    capture.push_input(e,true)
    e=e.duplicate();e.pressed=false;capture.push_input(e,true)

func snap(name):
    for i in 5:await process_frame
    await RenderingServer.frame_post_draw
    var im=capture.get_texture().get_image()
    if im.get_size()!=output:errors.append(str(im.get_size()))
    if im.save_png(folder+"/"+name+".png")!=OK:errors.append(name)

func sync_test():
    var master=app.units[app.active[0]]
    var cam=app.sites[app.active[0]].cam
    for i in app.active:
        var actor=app.units[i]
        var lens=app.sites[i].cam
        if actor.phase!=master.phase or absf(actor.local_sec-master.local_sec)>.00001:errors.append("timeline")
        if not actor.transform.is_equal_approx(master.transform) or not lens.transform.is_equal_approx(cam.transform) or not is_equal_approx(cam.size,lens.size):errors.append("framing")
        for j in 4:delta_paw=maxf(delta_paw,master.paw(j).distance_to(actor.paw(j)))
        delta_pose=maxf(delta_pose,master.fang().distance_to(actor.fang()))
        samples+=1

func shot(id:String,group:Array,mode:int,view:int,offset:float,length:float,speed:float,title:String,warm=false):
    if request=="lens" and id not in ["hero","flank","bite","amberbite"]:return
    app.scale_id=view
    app.speed=speed
    app.film_caption=title
    app.layout(group)
    app.select(mode)
    app.light(warm)
    app.hint.text="ГОНЧАЯ     /     M2-1          •          Одинаковые сетка, поза и движение          /          2K     ·     60 Гц" if group==MAIN else "GAMEASSET-TEX     /     10 видов          •          Г — прямая окраска          /          Д — с защитой деталей"
    var count=roundi(length*60.)
    details.append([id,frames,count,title,speed,group])
    if offset+(count-1)*speed/60.>app.total:errors.append("overflow "+id)
    var margin=9999.
    for i in count:
        if not cinema and i not in [0,int(.4*count),int(.67*count),count-1]:continue
        var sec=offset+i*speed/60.
        app.apply(sec)
        sync_test()
        var actor=app.units[0]
        if mode not in [3,4]:
            var cam=app.sites[0].cam
            var bounds=cam.get_viewport().size
            for b in actor.skeleton.get_bone_count():
                var q=cam.unproject_position(actor.skeleton.global_transform*actor.skeleton.get_bone_global_pose(b).origin)
                margin=minf(margin,minf(minf(q.x,bounds.x-q.x),minf(q.y,bounds.y-q.y)))
        app.line.size=Vector2((i+1.)/count*1920.,5.)
        if i==0:
            for j in 6:await process_frame
        await process_frame
        await RenderingServer.frame_post_draw
        var im=capture.get_texture().get_image()
        if im.get_size()!=output:errors.append("frame size");break
        if cinema:
            if im.save_jpg(folder+"/frames/%05d.jpg"%frames,.97)!=OK:errors.append(id)
            if i==int(count*.4):
                if im.save_png(folder+"/"+id+".png")!=OK:errors.append(id)
        else:
            if im.save_png(folder+"/%s-%03d.png"%[id,i])!=OK:errors.append(id)
        frames+=1
    if margin<0:errors.append("bounds "+id)
    print("QA take ",id," ",frames," margin ",roundi(margin))

func test():
    var args=OS.get_cmdline_user_args()
    folder=args[0]
    request=args[1]
    cinema=request=="movie"
    app=load("res://lab.tscn").instantiate()
    app.paused=true
    if request in ["movie","stills","proof","lens"]:
        output=Vector2i(3840,2160)
        app.supersample=2
    capture=SubViewport.new()
    capture.size=output
    capture.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    root.add_child(capture)
    capture.add_child(app)
    capture.canvas_transform=Transform2D.IDENTITY.scaled(Vector2.ONE*app.supersample)
    app.ui.scale=Vector2.ONE*app.supersample
    app.layout(MAIN)
    for i in 8:await process_frame
    if app.units.size()!=6:errors.append("actors")
    key(KEY_E);app.apply(.56)
    var old=app.units[0].paw(0)
    for i in 6:await process_frame
    if old!=app.units[0].paw(0):errors.append("pause")
    key(KEY_RIGHT)
    if absf(app.timer-.56-1./60.)>.0001:errors.append("next")
    key(KEY_LEFT)
    if absf(app.timer-.56)>.0001:errors.append("back")
    key(KEY_N)
    if not app.blind or app.active==MAIN:errors.append("blind")
    var arrangement=app.active.duplicate()
    key(KEY_N)
    if app.blind or app.active!=arrangement:errors.append("reveal")
    key(KEY_9)
    if app.active!=BONUS:errors.append("group")
    key(KEY_0)
    for i in 6:
        key(KEY_1+i)
        if app.active!=[i]:errors.append("solo")
    key(KEY_TAB)
    if app.active.size()!=2:errors.append("pair")
    key(KEY_F)
    if not app.warm:errors.append("light")
    key(KEY_F)
    key(KEY_0)
    for i in 25:
        key(KEY_PAGEDOWN)
        for group in [MAIN,BONUS]:
            app.layout(group)
            for x in [0.,.25,.5,.75,1.]:
                app.apply(app.total*x)
                sync_test()
    key(KEY_Z)
    app.layout(MAIN)
    app.select(0)
    app.apply(.34)
    await snap("interface")
    print("QA window ",root.size," viewport ",app.panes[0].get_child(0).size)
    app.control=false
    if request=="stills":
        app.ui.visible=true
        for group in [MAIN,BONUS]:
            app.layout(group)
            app.select(0)
            app.apply(1.33)
            app.hint.text="ГОНЧАЯ     /     M2-1          •          Один ракурс, один кадр          /          2K     ·     60 Гц"
            await snap("family" if group==MAIN else "extra")
        app.photo=true
        app.ui.visible=false
        for i in 6:
            app.layout([i])
            app.select(6)
            for view in [1,2]:
                app.scale_id=view
                app.light(view==2)
                app.apply(3.1)
                await snap(("field16" if view==1 else "field32")+app.IDS[i])
    elif request!="ui":
        if cinema:DirAccess.make_dir_absolute(folder+"/frames")
        await shot("hero",MAIN,0,0,.0,4.2,1.,"Окрас и силуэт")
        await shot("walk",MAIN,1,0,.35,4.6,.88,"От шага к рыси")
        await shot("flank",MAIN,4,0,.07,3.8,.57,"Оплечья и направление шерсти")
        await shot("bite",MAIN,3,0,1.12,3.9,.55,"Морда и клыки")
        await shot("run",MAIN,2,0,.43,4.6,.86,"Бег и работа лап")
        await shot("strike",MAIN,5,0,.1,4.85,1.,"Разворот и выпад",true)
        await shot("road",MAIN,6,0,1.63,3.6,.91,"На тропе")
        await shot("field16",MAIN,6,1,1.77,3.0,1.,"Игровая камера")
        await shot("field32",MAIN,6,2,2.77,2.6,1.,"Игровая камера",true)
        await shot("amber",BONUS,0,0,0.,4.4,1.,"Проба GameAsset-Tex")
        await shot("amberwalk",BONUS,1,0,.72,3.45,.95,"Сравнение в профиль")
        await shot("amberbite",BONUS,3,0,1.23,3.45,.6,"Глаза, пасть и лобные пластины")
        await shot("amberrun",BONUS,2,0,.62,3.4,.74,"Опора и движение",true)
        await shot("last",MAIN,0,0,.05,3.,.46,"Исходник и три варианта")
    if delta_paw>.00001 or delta_pose>.00001:errors.append("alignment")
    var fp=FileAccess.open(folder+"/shots.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify({"proof":not cinema,"frames":frames,"shots":details,"errors":errors,"samples":samples,"paw_m":delta_paw,"fang_m":delta_pose},"  "))
    fp.close()
    capture.free()
    print("RESULT ","PASS" if not errors else "FAIL"," viewport ",errors.slice(0,8))
    quit(0 if not errors else 1)
