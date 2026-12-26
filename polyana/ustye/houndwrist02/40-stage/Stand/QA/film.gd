extends SceneTree
var buffer
var app
var frames=[]
var folder
var errors=[]
var stills=false
var output=Vector2i(3840,2160)
func _initialize():call_deferred("test")
func key(k):
    var e=InputEventKey.new()
    e.physical_keycode=k;e.keycode=k;e.pressed=true
    buffer.push_input(e,true)
    e=e.duplicate();e.pressed=false;buffer.push_input(e,true)
func capture(id,view,f,caption,orbit=0.,hot=false):
    app.view=view;app.section=("Вариант с отведением локтей     /     Тот же угол запястий и та же опора" if app.extra and id=="full" else caption);app.orbit=orbit;app.warm=hot
    app.apply(f/60.)
    if not app.cameras[0].cam.global_transform.is_equal_approx(app.cameras[1].cam.global_transform):errors.append("camera")
    if not app.actors[0].global_transform.is_equal_approx(app.actors[1].global_transform):errors.append("path")
    if absf(f-22.25)<.001 and (absf(app.ang[0]-78.856)>.1 or absf(app.ang[1]-12.)>.1):errors.append("angle")
    if app.actors[1].phase!="leapLeft180":errors.append("clip")
    if stills:
        for i in 3:await process_frame
    await process_frame
    await RenderingServer.frame_post_draw
    var img=buffer.get_texture().get_image()
    if img.get_size()!=output:errors.append("resolution")
    if stills:
        img.resize(1600,900,Image.INTERPOLATE_LANCZOS)
        if img.save_png(folder+"/"+id+".png")!=OK:errors.append("shot")
    else:
        if img.save_jpg(folder+"/%05d.jpg"%frames.size(),.975)!=OK:errors.append("write")
    frames.append([id,f,app.ang[0],app.ang[1]])
func test():
    var args=OS.get_cmdline_user_args()
    stills=args[1]=="proof"
    folder=args[0] if stills else args[2]
    buffer=SubViewport.new();buffer.size=output;buffer.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    root.add_child(buffer)
    app=load("res://lab.tscn").instantiate()
    app.supersample=2
    buffer.add_child(app)
    buffer.canvas_transform=Transform2D.IDENTITY.scaled(Vector2(2,2))
    app.ui.scale=Vector2(2,2)
    var mirror=TextureRect.new()
    mirror.texture=buffer.get_texture();mirror.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    mirror.size=Vector2(1920,1080)
    root.add_child(mirror)
    for i in 8:await process_frame
    key(KEY_S)
    if not app.paused or app.view!=1:errors.append("shot key")
    var held=app.actors[1].paw(1)
    for i in 5:await process_frame
    if held!=app.actors[1].paw(1):errors.append("held")
    key(KEY_RIGHT)
    if absf(app.timer*60.-23.25)>.001:errors.append("step")
    key(KEY_LEFT);key(KEY_1)
    key(KEY_E)
    if not app.extra or app.actors[1].level!="Clear":errors.append("elbow key")
    if args[1]!="clear":key(KEY_E)
    if app.actors[0].level!="Original" or app.actors[1].level!=("Clear" if args[1]=="clear" else "Hound"):errors.append("variant")
    app.control=false
    print("QA take ",args[1])
    if stills:
        for spec in [["start",0,0.],["before",0,9.],["jump",0,22.25],["late",0,33.],["end",0,45.],
                     ["shot",1,22.25],["side",2,22.25],["far",3,22.25],["whole",4,22.25],
                     ["fold",2,21.],["top",5,22.25],["field16",6,22.25],["field32",7,22.25]]:
            await capture(spec[0],spec[1],spec[2],"Слева и справа одна фаза. Углы указаны для обоих запястий.")
        await capture("hot",2,21.,"Тёплый свет",0.,true)
        await capture("inner",8,22.25,"Передние лапы",45.)
    else:
        for i in 181:await capture("full",0,i*.25,"Синхронный прыжок     /     Справа изменён только сгиб передних лап в воздухе")
        print("QA full ",frames.size())
        for i in 125:await capture("profile",4,7.+i*.25,"Вид сбоку     /     Камеры поворачиваются вместе с корпусом")
        print("QA profile ",frames.size())
        for i in 101:await capture("paws",1,10.+i*.25,"Камеры следуют за передними лапами     /     Замедление в 4 раза")
        for i in 91:await capture("orbit",8,22.25,"Стоп-кадр     /     От ракурса снимка до профиля",48.1*(1.-smoothstep(0.,90.,float(i))))
        print("QA detail ",frames.size())
        for i in 93:await capture("right",2,10.+i*.25,"Правая лапа вблизи     /     Положение пальцев на ключах сохранено")
        for i in 93:await capture("left",3,10.+i*.25,"Левая лапа вблизи     /     Тот же разворот с другой стороны")
    var fp=FileAccess.open(args[0]+"/shots.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify({"frames":frames,"errors":errors,"proof":stills,"extra":app.extra}))
    fp.close()
    mirror.free();buffer.free()
    print("RESULT ","PASS" if not errors else "FAIL"," samples=",frames.size()," ",errors.slice(0,6))
    quit(0 if not errors else 1)
