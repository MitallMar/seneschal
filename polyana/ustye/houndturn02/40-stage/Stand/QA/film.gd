extends SceneTree
var buffer
var app
var frames=[]
var folder
var errors=[]
var mode=""
var output=Vector2i(3840,2160)
func _initialize():call_deferred("test")
func key(k):
    var e=InputEventKey.new()
    e.physical_keycode=k;e.keycode=k;e.pressed=true
    buffer.push_input(e,true)
    e=e.duplicate();e.pressed=false;buffer.push_input(e,true)
func capture(id,view,f,caption,orbit=0.,hot=false):
    app.view=view;app.section=caption;app.orbit=orbit;app.warm=hot
    app.apply(f/60.)
    if app.selected<6 and not app.cameras[0].cam.global_transform.is_equal_approx(app.cameras[1].cam.global_transform):errors.append("camera")
    if not app.actors[0].global_transform.is_equal_approx(app.actors[1].global_transform):errors.append("path")
    if app.actors[0].phase!=app.clip_name or app.actors[1].phase!=app.clip_name:errors.append("clip")
    if app.selected<6 and absf(f-app.cases[app.selected].samples[0][0])<.001:
        if app.ang[0]<60. or absf(app.ang[1]-12.)>.2:errors.append("angle")
    if mode in ["proof","extra"]:
        for i in 2:await process_frame
    await process_frame
    await RenderingServer.frame_post_draw
    var img=buffer.get_texture().get_image()
    if img.get_size()!=output:errors.append("resolution")
    if mode in ["proof","extra"]:
        img.resize(1600,900,Image.INTERPOLATE_LANCZOS)
        if img.save_jpg(folder+"/"+id+".jpg",.96)!=OK:errors.append("shot")
    else:
        if img.save_jpg(folder+"/%05d.jpg"%frames.size(),.965)!=OK:errors.append("write")
    frames.append([app.clip_name,id,f,app.ang[0],app.ang[1]])
func test():
    var args=OS.get_cmdline_user_args()
    mode=args[1]
    if mode=="audit":output=Vector2i(1920,1080)
    folder=args[0] if mode in ["proof","extra"] else args[2]
    buffer=SubViewport.new();buffer.size=output;buffer.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    root.add_child(buffer)
    app=load("res://lab.tscn").instantiate()
    app.supersample=output.x/1920
    buffer.add_child(app)
    buffer.canvas_transform=Transform2D.IDENTITY.scaled(Vector2.ONE*app.supersample)
    app.ui.scale=Vector2.ONE*app.supersample
    var mirror=TextureRect.new()
    mirror.texture=buffer.get_texture();mirror.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    mirror.size=Vector2(1920,1080)
    root.add_child(mirror)
    for i in 8:await process_frame
    key(KEY_2);key(KEY_R);key(KEY_S)
    if not app.paused or app.view!=1 or app.clip_name!="leapRight180":errors.append("shot key")
    var held=app.actors[1].paw(1)
    for i in 5:await process_frame
    if held!=app.actors[1].paw(1):errors.append("held")
    key(KEY_RIGHT)
    if absf(app.timer*60.-24.)>.001:errors.append("step")
    key(KEY_LEFT);key(KEY_TAB)
    if app.clip_name!="run":errors.append("run")
    key(KEY_PAGEDOWN)
    if app.clip_name!="start":errors.append("change")
    key(KEY_TAB);key(KEY_3);key(KEY_X)
    if app.clip_name!="leapLeft360" or app.view!=1:errors.append("360")
    app.control=false
    print("QA take ",mode)
    for j in app.cases.size():
        var d=app.cases[j]
        app.choose(j,true)
        var n=roundi(app.length_sec*60.)
        var peak=d.samples[0][0]
        if mode=="extra" and d.id=="fall":
            for turn in [0.,45.,-45.,90.]:
                await capture(d.id+str(int(turn)),0,peak,"Правая лапа при падении     /     Дополнительная камера",turn)
        if mode=="proof":
            if j<6:
                await capture(d.id,0,peak,"Углы измерены между предплечьем и пястью   /   Обе версии в одной фазе")
                await capture(d.id+"_paws",1,peak,"Передние лапы   /   Веса и траектория корпуса сохранены")
                await capture(d.id+"_side",2 if j%2==0 else 3,peak,"Наружная лапа   /   Профиль")
                if j==4:
                    await capture("hot",1,peak,"Тёплый свет",0.,true)
                    await capture("field16",6,peak,"Поле 16 м")
                    await capture("field32",7,peak,"Поле 32 м")
            else:
                for i in d.samples.size():
                    app.choose(j,true,i)
                    var text="Проверка контура лапы"
                    if d.samples[i][2]=="cross":text="Проверка пересечения треугольников"
                    if d.samples[i][2]=="ratio":text="Проверка сжатия поверхности"
                    await capture(d.id+"_"+str(i),0,d.samples[i][0],text+"    /    Оба вида показывают один и тот же кадр")
        if mode=="jumps" and j<6:
            for i in n*2+1:await capture("full",0,i*.5,"Одинаковая камера и фаза     /     Веса и положение опор сохранены")
            for i in range(16,n*2-15):await capture("close",1,i*.5,"Камеры следуют за передними лапами     /     Углы указаны для обоих запястий")
            print("QA ",d.id," ",frames.size())
        if mode=="audit" and j>=6 and j<=16:
            for i in n*2+1:await capture("inspect",0,i*.5,"Проверка прежних движений     /     Слева общий план, справа та же фаза крупно")
            print("QA ",d.id," ",frames.size())
    var fp=FileAccess.open(args[0]+"/shots.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify({"frames":frames,"errors":errors,"mode":mode}))
    fp.close()
    mirror.free();buffer.free()
    print("RESULT ","PASS" if not errors else "FAIL"," samples=",frames.size()," ",errors.slice(0,6))
    quit(0 if not errors else 1)
