extends SceneTree
# Standalone fitting room. All GLBs load from the selected local release.
const PEOPLE=["human_f","human_m","orc_m","orc_f","saive_f","saive_m"]
const TITLES=["Человек  ·  женщина","Человек  ·  мужчина","Орк  ·  мужчина","Орк  ·  женщина","Сайвэ  ·  женщина","Сайвэ  ·  мужчина"]
const CLIPS=["Bend","Turn","Watch","Block","Walk","Climb"]
const ACTIONS=["Сгиб локтя","Поворот кистей","Стойка","Блок","Шаг на месте","Уступ 1 м"]
const VIEWS=["Правая рука","Весь рост","Левая рука","Отдельно","Поле 16 м","Поле 32 м"]
var home=""
var out=""
var figure:Node3D
var holder:Node3D
var anim:AnimationPlayer
var sk:Skeleton3D
var cam:Camera3D
var deck:MeshInstance3D
var plane:MeshInstance3D
var hud:CanvasLayer
var title:Label
var status:Label
var gear=[]
var bases=[]
var sockets=[]
var who=0
var act=0
var mode=0
var clock=0.5
var zoom=1.
var az=-75.
var el=14.
var stopped=false
var equipped=true
var low=false
var loaded=false
var capture=false
var speed=0.55
var boot=true
var neutral=false
var clay=StandardMaterial3D.new()
var records={}
func _initialize():
    launch.call_deferred()
func model(path):
    var doc=GLTFDocument.new()
    var state=GLTFState.new()
    var code=doc.append_from_file(home.path_join(path),state)
    assert(code==OK,path)
    return doc.generate_scene(state,60,false,false)
func brick(pos,dims,tint):
    var ob=MeshInstance3D.new()
    ob.mesh=BoxMesh.new()
    ob.mesh.size=dims
    var m=StandardMaterial3D.new()
    m.albedo_color=Color(tint)
    m.roughness=0.86
    ob.material_override=m
    root.add_child(ob)
    ob.position=pos
    return ob
func panel(pos,dim):
    var b=Panel.new()
    b.position=pos
    b.size=dim
    var st=StyleBoxFlat.new()
    st.bg_color=Color("111e20ec")
    st.border_color=Color("cfad76")
    st.border_width_left=3
    b.add_theme_stylebox_override("panel",st)
    hud.add_child(b)
    return b
func label(b,x,y,sz,color,text):
    var l=Label.new()
    b.add_child(l)
    l.position=Vector2(x,y)
    l.add_theme_font_size_override("font_size",sz)
    l.add_theme_color_override("font_color",Color(color))
    l.text=text
    return l
func launch():
    var args=OS.get_cmdline_user_args()
    home=args[0]
    if args.size()>1:out=args[1]
    capture=out!=""
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("283437")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("d4e5ee")
    env.ambient_light_energy=0.58
    clay.albedo_color=Color('d0bfa5')
    clay.roughness=0.75
    var world=WorldEnvironment.new()
    world.environment=env
    root.add_child(world)
    for it in [[Vector3(-42,-50,0),1.05,"ffebcc"],[Vector3(-22,130,0),0.9,"ffe7bd"],[Vector3(-62,38,0),0.42,"d8e6ff"]]:
        var l=DirectionalLight3D.new()
        l.rotation_degrees=it[0]
        l.light_energy=it[1]
        l.light_color=Color(it[2])
        if it[1]>1.:
            l.shadow_enabled=true
            l.directional_shadow_max_distance=12.
        root.add_child(l)
    plane=brick(Vector3(0,-.8,-1),Vector3(120,1.6,120),"1d2c2d")
    deck=brick(Vector3(0,.5,2.1),Vector3(1.7,1.,2.68),"514634")
    cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    root.add_child(cam)
    cam.current=true
    hud=CanvasLayer.new()
    root.add_child(hud)
    var top=panel(Vector2(24,22),Vector2(490,88))
    title=label(top,17,9,23,"f9e9c9","")
    status=label(top,17,49,16,"dbb97f","")
    var bot=panel(Vector2(24,710),Vector2(1232,69))
    label(bot,18,8,17,"f4e3c9","1–6   Фигура       ← →   Движение       Tab   Камера       Пробел   Пауза       ↑ ↓   По кадру       B   Снять / надеть       L   Детализация")
    label(bot,18,37,15,"b4cac2","M   Материал       Мышь   Поворот и зум        0   Сброс вида        S   Скорость        H   Панели        Esc   Выход                                 УСТЬЕ     /     Е18     ·     ГОНЧАЯ")
    if capture:
        hud.visible=false
        var donor=model('hunter.glb')
        root.add_child(donor)
        deck.visible=false
        for piece in [donor, model('scutes.glb')]:
            if piece!=donor:root.add_child(piece)
            var target=Vector3(0,.64,0) if piece==donor else Vector3(.2,.938,-.35)
            cam.position=target+Vector3(4,1.8,1.9)
            cam.look_at(target)
            cam.size=1.65 if piece==donor else .58
            await process_frame
            await RenderingServer.frame_post_draw
            var tag='hound' if piece==donor else 'scutes'
            root.get_texture().get_image().save_png(out.path_join(tag+'.png'))
            records[tag]=[var_to_str(cam.global_transform),cam.size]
            piece.visible=false
        for i in PEOPLE.size():
            select(i)
            for k in CLIPS.size():
                act=k
                for m in ([0,1,2,3,4,5] if k==0 else [1]):
                    view(m)
                    clock=[.55,.58,.72,.56,.4,.25][k]
                    update_scene()
                    await process_frame
                    await RenderingServer.frame_post_draw
                    var name=PEOPLE[i]+"_"+CLIPS[k]+"_"+str(m)
                    var pic=root.get_texture().get_image()
                    assert(pic.save_png(out.path_join(name+".png"))==OK)
                    records[name]=[var_to_str(cam.global_transform),cam.size,clock,low,var_to_str(gear[0].global_transform)]
            print("FIT_BODY ",PEOPLE[i]," ",sk.get_bone_count()," ",anim.get_animation_list())
        var file=FileAccess.open(out.path_join("cameras.json"),FileAccess.WRITE)
        file.store_string(JSON.stringify(records))
        file.close()
        print("FIT_OK ",records.size())
        quit()
    else:
        select(who)
        view(mode)
        update_scene()
    boot=false
func select(i):
    who=posmod(i,PEOPLE.size())
    if figure:figure.free()
    figure=model(PEOPLE[who]+"/body.glb")
    root.add_child(figure)
    sk=figure.find_children("*","Skeleton3D",true,false)[0]
    anim=figure.find_children("*","AnimationPlayer",true,false)[0]
    anim.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    assert(sk.get_bone_count()==61)
    for k in CLIPS:assert(anim.has_animation(k))
    var spec=JSON.parse_string(FileAccess.get_file_as_string(home.path_join(PEOPLE[who]+"/bind.json")))
    sockets=[]
    bases=[]
    for tag in [".R",".L"]:
        var idx=sk.find_bone("Sleeve"+tag)
        assert(idx>=0)
        sockets.append(idx)
        var a=spec.mounts_m[tag]
        var b=Transform3D(Vector3(a[0][0],a[2][0],-a[1][0]),Vector3(a[0][2],a[2][2],-a[1][2]),Vector3(-a[0][1],-a[2][1],a[1][1]),Vector3(a[0][3],a[2][3],-a[1][3]))
        assert(b.origin.distance_to(sk.get_bone_global_rest(idx).origin)<.0001)
        bases.append(sk.get_bone_global_rest(idx).affine_inverse()*b)
    reload_gear()
    loaded=true
func reload_gear():
    if holder:holder.free()
    holder=Node3D.new()
    root.add_child(holder)
    gear=[]
    var a=model(PEOPLE[who]+"/coat/steel"+("_lod" if low else "")+".glb")
    for node in [a,a.duplicate()]:
        gear.append(node)
        holder.add_child(node)
        for mesh in node.find_children('*','MeshInstance3D',true,false):mesh.material_override=clay if neutral else null
func view(n):
    mode=posmod(n,VIEWS.size())
    az=[-76.,-42.,74.,17.,-30.,-30.][mode]
    el=[12.,8.,12.,16.,49.,54.][mode]
    zoom=1.
    if low!=(mode>=4):
        low=mode>=4
        reload_gear()
func update_scene():
    if not loaded:return
    var name=CLIPS[act]
    if anim.current_animation!=name:anim.play(name)
    var duration=anim.get_animation(name).length
    clock=fposmod(clock,duration)
    anim.seek(clock,true)
    anim.advance(0)
    sk.force_update_all_bone_transforms()
    figure.visible=mode!=3
    plane.visible=mode!=3 and mode not in [0,2]
    deck.visible=act==5 and mode!=3
    for i in 2:
        gear[i].visible=equipped and (mode!=3 or i==0)
        gear[i].global_transform=sk.global_transform*sk.get_bone_global_pose(sockets[i])*bases[i]
    var target=Vector3(0,1.04,0)
    var size=[.48,2.68,.48,.30,16.,32.][mode]
    if mode in [0,2]:
        target=gear[mode/2].global_transform*Vector3(0,.107,0)
    elif mode==3:
        gear[0].transform=Transform3D.IDENTITY
        target=Vector3(0,.112,0)
    elif act==5:
        target=Vector3(0,1.42,.84)
        if mode==1:size=3.45
    var a=deg_to_rad(az)
    var e=deg_to_rad(el)
    cam.size=size*zoom
    cam.position=target+Vector3(sin(a)*cos(e),sin(e),cos(a)*cos(e))*6.
    cam.look_at(target)
    title.text=TITLES[who]+"    /    "+ACTIONS[act]
    status.text=VIEWS[mode]+"     ·     "+("Походная" if low else "Подробная")+"     ·     "+str(roundi(clock*60))+" к.    "+("Пауза" if stopped else str(speed)+"×")
func _process(dt):
    if not boot and not capture:
        if not stopped:clock+=dt*speed
        update_scene()
    return false
func _input(e):
    if boot or capture:return
    if e is InputEventKey and e.pressed:
        match e.keycode:
            KEY_ESCAPE:quit()
            KEY_LEFT,KEY_RIGHT:
                act=posmod(act+(1 if e.keycode==KEY_RIGHT else -1),6)
                clock=0.
                if act>=3:view(1)
            KEY_TAB:view(mode+1)
            KEY_0:view(mode)
            KEY_H:hud.visible=not hud.visible
            KEY_SPACE:stopped=not stopped
            KEY_L:
                low=not low
                reload_gear()
            KEY_S:speed=1. if speed<.9 else .3
            KEY_B:equipped=not equipped
            KEY_M:
                neutral=not neutral
                reload_gear()
            KEY_UP,KEY_DOWN:
                stopped=true
                clock+=(1. if e.keycode==KEY_UP else -1.)/60.
        if e.keycode>=KEY_1 and e.keycode<=KEY_6:select(e.keycode-KEY_1)
    if e is InputEventMouseMotion and e.button_mask:
        az-=e.relative.x*.45
        el=clamp(el+e.relative.y*.38,-80,80)
    if e is InputEventMouseButton and e.pressed:
        if e.button_index==MOUSE_BUTTON_WHEEL_UP:zoom=max(.15,zoom*.86)
        if e.button_index==MOUSE_BUTTON_WHEEL_DOWN:zoom=min(4.,zoom/.86)
