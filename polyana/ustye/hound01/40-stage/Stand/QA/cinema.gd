extends SceneTree
## Deterministic recordings of the same rigs, cameras and reactions as the study.
## No interpolation between captured images. Every frame is posed and rendered anew.
const Location=preload("res://field.gd")
const Actor=preload("res://hound.gd")
const Meeting=preload("res://exchange.gd")
const Group=preload("res://pack.gd")
const FPS=60
var field
var dog
var elder
var guard
var archive
var duel
var run
var strides
var travel
var pack
var timeline=[]
var folder
var args
var layer
var title
var theme
var words=""
var small=""
var shown=true
var hero
var simple
var drawn=0
var failed=0
var manifest=[]
var film=""
var sample_mode=false
var frame_sec=0.

func _initialize():
    call_deferred("setup")

func setup():
    args=OS.get_cmdline_user_args()
    folder=args[0]
    sample_mode=args[1]=="proof"
    field=Location.new()
    root.add_child(field)
    field.build()
    dog=Actor.new()
    field.add_child(dog)
    var data=Actor.data()
    dog.setup("H","4k",data)
    dog.contact_shade(true)
    duel=Meeting.new().build(field,dog)
    guard=duel.guard.actor
    elder=Actor.new()
    field.add_child(elder)
    elder.setup("E","",Actor.data("mature"))
    var clay=StandardMaterial3D.new()
    clay.albedo_color=Color("85828a")
    clay.roughness=.74
    elder.override_paint(clay)
    elder.contact_shade(true)
    archive=field.stand_in("hound")
    archive.position.x=2.2
    hero=field.stand_in("radan")
    hero.position.x=-2.
    simple=Actor.new()
    field.add_child(simple)
    simple.setup("M","2k",data)
    simple.contact_shade(true)
    pack=Group.new()
    field.add_child(pack)
    pack.make(24,"M","2k",data,true)
    run=dog.route(["alert","start","run","run","run","stop","prepare","miss","alert"])
    strides=dog.route(["walkIn","walk","walkTrot","trot","trotRun","run","run","runTrot","trot","trotWalk","walk","walkOut"])
    travel=dog.route(["left90","right180","left90","hit","fall"])
    layer=Control.new()
    layer.mouse_filter=Control.MOUSE_FILTER_IGNORE
    root.add_child(layer)
    layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    title=SystemFont.new()
    title.font_names=PackedStringArray(["Georgia","Cambria","Times New Roman"])
    theme=SystemFont.new()
    theme.font_names=PackedStringArray(["Segoe UI","Arial"])
    theme.font_weight=600
    layer.draw.connect(caption)
    for k in 14:await process_frame
    for id in args.slice(2):
        await record(id)
    var file=FileAccess.open(folder+"/cinema.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(manifest,"\t"))
    file.close()
    field.free()
    layer.free()
    print("RESULT ","PASS" if failed==0 else "FAIL"," cinema ",drawn)
    quit(0 if failed==0 else 1)

func caption():
    if not shown or words.is_empty():return
    var w=maxf(title.get_string_size(words,HORIZONTAL_ALIGNMENT_LEFT,-1,42).x,theme.get_string_size(small,HORIZONTAL_ALIGNMENT_LEFT,-1,21).x)
    var r=Rect2(0,0,w+122,144)
    for i in 40:
        layer.draw_rect(Rect2(i*r.size.x/40.,0,r.size.x/40.+.9,r.size.y),Color(.033,.050,.065,.80*(1.-smoothstep(27.,40.,i))))
    layer.draw_rect(Rect2(47,32,3,81),Color("e9ab5c"))
    layer.draw_string(theme,Vector2(70,57),small,HORIZONTAL_ALIGNMENT_LEFT,-1,21,Color("f1bd77"))
    layer.draw_string(title,Vector2(68,109),words,HORIZONTAL_ALIGNMENT_LEFT,-1,42,Color("fff3dc"))

func add(scene,seconds,headline="",legend=""):
    timeline.append([scene,int(round(seconds*FPS)),headline,legend])

func record(id):
    film=id
    timeline=[]
    match id:
        "portrait":
            add("portrait",4.4,"Гончая","Д О Л Я   И С К А Т Е Л Я     /     Б О Р З Ы Е")
            add("mouth",3.1,"Укус с места","Д В И Ж Е Н И Е     /     0,5 ×")
            add("gait",strides.length,"Шаг, рысь и бег","П Е Р Е Х О Д Ы     /     1 ×")
            add("charge",run.length-.4,"Погоня","П Р О М А Х     /     1 ×")
            add("leap",4.3,"Бросок","К Р У П Н Ы Й   П Л А Н     /     0,35 ×")
            add("turn",travel.length+.52,"Разворот и падение","Р Е А К Ц И И     /     1 ×")
        "decisions":
            add("stand",4.,"Одна мерка","А Р Х И В     /     Г О Н Ч А Я     /     Б О Е Ц")
            for key in ["strike","miss","interrupt"]:
                var text={"strike":"Встретить щитом","miss":"Уйти с линии","interrupt":"Сорвать атаку"}[key]
                add("branch_"+key,1.56+dog.clips[key].duration/.46,text,"Р Е Ш Е Н И Е     /     0,46 ×")
            add("near",6.9,"Сухая развилка","О Х В А Т    1 6   М     /     1 ×")
            add("far",6.9,"Выход в сторону","О Х В А Т    3 2   М     /     1 ×")
            add("many",6.1,"Стая","2 4   Г О Н Ч И Е     /     1 ×")
        "family":
            add("family_run",3.4,"Один ритм","Г О Н Ч А Я    И    М А Т Ё Р А Я     /     0,5 ×")
            add("family_bite",3.5,"Укус","М А Т Ё Р А Я     /     Б Е З   О К Р А С К И")
        "loop":
            add("loop",6.8)
        _:
            push_error("No such film "+id)
            failed+=1
            return
    var dir=folder+"/"+film
    if DirAccess.make_dir_absolute(dir)!=OK:
        failed+=1
        return
    var idx=0
    var marks=[]
    for section in timeline:
        var scene=section[0]
        words=section[2]
        small=section[3]
        marks.append([idx,scene,section[1],words])
        setup_take(scene)
        for i in section[1]:
            if sample_mode and i not in [0,int(.22*section[1]),int(.48*section[1]),int(.69*section[1]),section[1]-1]:continue
            frame_sec=i/float(FPS)
            layer.queue_redraw()
            pose(scene,frame_sec,i/float(section[1]))
            if i==0:
                for j in 6:await process_frame
            else:await process_frame
            await RenderingServer.frame_post_draw
            var image=root.get_texture().get_image()
            if image.get_size()!=Vector2i(1920,1080):failed+=1
            var base=dir+("/%s-%03d"%[scene,i] if sample_mode else "/%05d"%idx)
            if image.save_jpg(base+".jpg",.977)!=OK:failed+=1
            if not sample_mode and (i==int(section[1]*.48) or (i==130 and scene.begins_with("branch_"))) and film!="loop":
                if image.save_png(folder+"/"+scene+("_contact" if i==130 else "")+".png")!=OK:failed+=1
            idx+=1
            drawn+=1
        print("QA take ",scene," ",idx)
    manifest.append({"film":film,"frames":idx,"fps":FPS,"chapters":marks,"sample":sample_mode})
    print("PASS movie ",film," ",idx)

func setup_take(scene):
    field.set_cove(scene in ["portrait","mouth","leap","loop","family_run","family_bite"])
    field.set_light(scene in ["turn","far"])
    dog.visible=scene not in ["near","far","many"]
    archive.visible=scene=="stand"
    hero.visible=archive.visible
    simple.visible=scene in ["near","far"]
    elder.visible=scene.begins_with("family")
    pack.visible=scene=="many"
    guard.visible=scene.begins_with("branch_") or simple.visible
    if guard.visible:
        duel.dog=simple if simple.visible else dog
        duel.reset(simple.visible)
    field.cam.keep_aspect=Camera3D.KEEP_HEIGHT

func pose(scene,t,u):
    var aim=Vector3(0.,.54,0.)
    match scene:
        "portrait":
            dog.pose("alert",fposmod(t*.82,1.8))
            field.look(aim,lerpf(2.33,2.14,u),lerpf(144.,252.,smoothstep(.0,1.,u)),lerpf(19.,33.,u))
        "mouth":
            dog.pose("bite",clampf(t*.5-.34,0.,dog.clips.bite.duration))
            field.look(dog.marker("Head",Vector3(0.,.75,-.91)) +Vector3(0.,-.046,.08),1.08,lerpf(231.,256.,u),13.)
        "gait":
            dog.sample(strides,t)
            field.look(aim+dog.position,2.37,lerpf(285.,243.,u),17.)
        "charge":
            dog.sample(run,t)
            field.look(aim+dog.position,3.54,lerpf(202.,264.,u),lerpf(32.,23.,u))
        "leap":
            dog.sample(dog.route(["prepare","strike"]),t*.35)
            field.look(aim+dog.position,2.26,lerpf(211.,246.,u),lerpf(31.,39.,u))
        "turn":
            dog.sample(travel,t)
            field.look(aim,3.14,lerpf(245.,202.,u),27.)
        "stand":
            dog.pose("alert",fposmod(t,1.8))
            field.look(Vector3(.08,.72,0.),4.34,lerpf(201.,172.,u),24.)
        "many":
            pack.apply(t)
            field.look(Vector3(0.,.55,0.),16.,lerpf(184.,253.,u),49.)
        "near","far":
            var sec=t
            if t>duel.hold_at:
                if duel.branch=="hold":
                    duel.seek(duel.hold_at)
                    duel.choose("strike" if scene=="near" else "miss")
            duel.seek(sec)
            field.look(Vector3(0.,.55,2.45),16. if scene=="near" else 32.,227.)
        "family_run","family_bite":
            var key="run" if scene=="family_run" else "bite"
            var sec=fposmod(t*.5,dog.clips.run.duration) if key=="run" else clampf(t*.5-.39,0.,dog.clips.bite.duration)
            dog.pose(key,sec,Actor.at(Vector3(-1.75,0.,0.)),false)
            elder.pose(key,sec,Actor.at(Vector3(1.38,0.,0.)),false)
            field.look(Vector3(0.,.78,0.),3.93,lerpf(219.,202.,u),24.)
        "loop":
            dog.pose("run",fposmod(t*.5,dog.clips.run.duration),Transform3D.IDENTITY,false)
            field.look(aim,2.25,231.+18.*sin(u*TAU),31.+6.*cos(u*TAU))
        _:
            var answer=scene.trim_prefix("branch_")
            var hold=130./FPS-duel.contact_time/.46
            if t<hold:
                duel.seek(minf(.5,t*.46))
            else:
                if duel.branch=="hold":
                    duel.seek(duel.hold_at)
                    duel.choose(answer)
                duel.seek(duel.hold_at+(t-hold)*.46)
            field.look(Vector3(.12,.72,-1.12),3.24,lerpf(282.,269.,u),18.)
