extends SceneTree
# Standalone fitting room. No import writes into the art library.
const CLIPS = ["Watch","Walk","Climb","Block","Bend","Turn","Grasp","ClimbGear"]
const TITLES = ["Дозор","Походный шаг","Уступ","Блок","Сгиб","Поворот","Обхват · стенд","Уступ · проба корпуса"]
const VIEWS = ["Общий вид","Спина","Лицо","Кисть","Плечо","Игровая камера","Поле 16 м","Поле 32 м"]
var actor
var rig
var anim
var cam
var hud
var title
var subtitle
var feet
var rock
var floor_group
var meshes={}
var clay=StandardMaterial3D.new()
var low=false
var paused_clip=false
var active=false
var az=0.0
var el=0.0
var scale_view=1.0
var clip=0
var view=0
var t=0.0
var speed=.62
var removed=[]
var plain=false
var files={}
var person=0
var capture_mode=false
var out=""
var observations={}
var keylight
var film_title

class Controls extends Node:
    func _input(e):
        get_tree().handle(e)

func _initialize():
    launch.call_deferred()

func label(x,y,size,tint):
    var node=Label.new()
    node.position=Vector2(x,y)
    node.add_theme_font_size_override("font_size",size)
    node.add_theme_color_override("font_color",Color(tint))
    node.add_theme_constant_override("outline_size",5)
    node.add_theme_color_override("font_outline_color",Color("11181cbb"))
    hud.add_child(node)
    return node

func bar(r,color):
    var node=ColorRect.new()
    node.position=r.position
    node.size=r.size
    node.color=Color(color)
    hud.add_child(node)

func stone(group,loc,dims,tint):
    var n=MeshInstance3D.new()
    var m=StandardMaterial3D.new()
    m.albedo_color=Color(tint)
    m.roughness=.84
    n.mesh=BoxMesh.new()
    n.mesh.size=dims
    n.material_override=m
    group.add_child(n)
    n.position=loc
    return n

func setup():
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("202e34")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("ceddf3")
    env.ambient_light_energy=.49
    env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
    env.sky=Sky.new()
    var sky=ProceduralSkyMaterial.new()
    sky.sky_top_color=Color("a7c7da")
    sky.sky_horizon_color=Color("c5c6c1")
    sky.ground_horizon_color=Color("a99b88")
    sky.ground_bottom_color=Color("3b3030")
    env.sky.sky_material=sky
    var world=WorldEnvironment.new()
    world.environment=env
    root.add_child(world)
    for it in [[Vector3(-39,-34,0),.92,"ffe8ca"],[Vector3(-26,124,0),.86,"ffe5c0"],[Vector3(-28,53,0),.33,"b7ddff"]]:
        var l=DirectionalLight3D.new()
        l.rotation_degrees=it[0]
        l.light_color=Color(it[2])
        l.light_energy=it[1]
        l.shadow_enabled=not keylight
        if not keylight:
            keylight=l
            l.directional_shadow_max_distance=13
            l.shadow_bias=.085
            l.shadow_normal_bias=1.6
        root.add_child(l)
    clay.albedo_color=Color("d4cec1")
    clay.roughness=.85
    clay.cull_mode=BaseMaterial3D.CULL_DISABLED
    cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    root.add_child(cam)
    cam.current=true
    rock=Node3D.new()
    root.add_child(rock)
    floor_group=Node3D.new()
    root.add_child(floor_group)
    var base=stone(floor_group,Vector3(0,-.128,0),Vector3(60,.22,60),"192932")
    base.material_override.metallic_specular=0
    base.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    for row in 4:
        for i in 3:
            var x=(i-1)*.566
            stone(rock,Vector3(x,.119+row*.25,2.1),Vector3(.564,.248,2.68),["534d47","5a5148","60574d"][(row+i)%3])
    stone(rock,Vector3(0,.991,2.1),Vector3(1.70,.018,2.68),"756955")
    stone(rock,Vector3(0,.996,.76),Vector3(1.705,.008,.012),"c9a264")
    for j in 9:
        stone(rock,Vector3(.852,.1+j*.1,.842),Vector3(.003,.004,.164 if j==4 else .084),"bfab85")
    hud=CanvasLayer.new()
    root.add_child(hud)
    bar(Rect2(0,0,1440,82),"101f26e0")
    bar(Rect2(0,847,1440,53),"101f26e0")
    title=label(30,10,23,"f9d99b")
    subtitle=label(30,44,16,"c3d6d5")
    label(26,862,15,"e3daca").text="← →   движение      Пробел   пауза      ↑ ↓   кадр      Tab   камера      С   плащ      B   ранец      G   оружие      L   сетка      M   материал      H   подписи      0   сброс"
    feet=label(1228,26,18,"eadabb")
    film_title=Label.new()
    film_title.position=Vector2(36,28)
    film_title.add_theme_font_size_override("font_size",25)
    film_title.add_theme_color_override("font_color",Color("ffe5b5"))
    film_title.add_theme_constant_override("outline_size",6)
    film_title.add_theme_color_override("font_outline_color",Color("0d1d25df"))
    root.add_child(film_title)

func load_actor():
    if actor:
        actor.free()
    var state=GLTFState.new()
    var gltf=GLTFDocument.new()
    var path=files[person].lod if low else files[person].detail
    if gltf.append_from_file(path,state)!=OK:
        push_error("Could not read "+path)
        quit(2)
        return
    actor=gltf.generate_scene(state,60,false,false)
    root.add_child(actor)
    rig=actor.find_children("*","Skeleton3D",true,false)[0]
    anim=actor.find_children("*","AnimationPlayer",true,false)[0]
    anim.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    for k in CLIPS:
        if k in ["ClimbGear","Grasp"] and not anim.has_animation(k):continue
        assert(anim.has_animation(k))
        anim.get_animation(k).loop_mode=Animation.LOOP_NONE
    if not anim.has_animation(CLIPS[clip]):clip=2
    meshes={}
    for n in actor.find_children("*","MeshInstance3D",true,false):
        var id=str(n.name)
        meshes[id]=n
        n.extra_cull_margin=6
    print("KIT_ACTOR ",rig.get_bone_count()," ",meshes.keys())

func joint(name):
    var i=rig.find_bone(name)
    assert(i>=0)
    return rig.global_transform*rig.get_bone_global_pose(i).origin

func update_pose(settings={}):
    var action=CLIPS[clip]
    if anim.current_animation!=action:
        anim.play(action)
    t=clampf(t,0.,anim.get_animation(action).length)
    anim.seek(t,true)
    anim.advance(0)
    rig.force_update_all_bone_transforms()
    rock.visible=action.begins_with("Climb") and settings.get("ground",true)
    floor_group.visible=settings.get("ground",true)
    for k in meshes:
        var visible=not (clip not in [0,6] and "E21" in removed and k in ["E31","E11"])
        for item in removed:
            if k.begins_with(item):
                visible=false
        meshes[k].visible=visible
        meshes[k].material_override=clay if plain else null
    var aim=joint("Pelvis")
    var size=[2.92,2.92,.74,.78,1.18,20.0,16.,32.][view]
    if clip==6 and view==0:
        aim=joint("Grip.R")
        size=.52
    if view==2: aim=joint("Head")+Vector3(0,-.044,0)
    elif view==3: aim=joint("Hand.L")
    elif view==4: aim=joint("Chest")
    elif view<=1:
        aim+=Vector3(0,.01,0)
        if action.begins_with("Climb"):size=3.45
    var a=deg_to_rad(az+[-23.,154.,-21.,65.,33.,-38.,-38.,-38.][view])
    var e=deg_to_rad(clampf(el+[6.,6.,5.,4.,8.,49.,49.,54.][view],-83,83))
    if settings.has("aim"):
        var v=settings.aim
        aim=Vector3(v[0],v[1],v[2])
    if settings.has("angle"): a=deg_to_rad(settings.angle)
    if settings.has("elevation"): e=deg_to_rad(settings.elevation)
    cam.size=settings.get("size",size)*scale_view
    cam.position=aim+Vector3(sin(a)*cos(e),sin(e),cos(a)*cos(e))*6
    cam.look_at(aim)
    title.text="ДОЗОРНЫЙ ПЕРЕВАЛА     /     "+files[person].name+"      ·      "+TITLES[clip]
    subtitle.text=VIEWS[view]+"    /    "+("Походная сетка" if low else "Подробная сетка")+"    /    "+("Молот и щит в руках" if clip in [0,6] else "Руки свободны")+"    /    "+("Пауза" if paused_clip else str(speed)+" ×")
    feet.text="Кадр  "+str(snapped(t*60,.1))

func _process(dt):
    if active and not paused_clip:
        t=fposmod(t+dt*speed,anim.get_animation(CLIPS[clip]).length)
        update_pose()
    return false

func toggle(parts):
    for k in parts:
        if k in removed:removed.erase(k)
        else:removed.append(k)

func handle(e):
    if not active:return
    var rebuild=false
    if e is InputEventKey and e.pressed and not e.echo:
        if e.keycode>=KEY_1 and e.keycode<KEY_1+files.size():
            person=e.keycode-KEY_1
            rebuild=true
        match e.keycode:
            KEY_ESCAPE:quit()
            KEY_SPACE:paused_clip=not paused_clip
            KEY_O:
                if anim.has_animation("ClimbGear"):
                    clip=2 if clip==7 else 7
                    t=minf(t,38./60.)
            KEY_F:
                clip=6
                view=0
                t=0.
                az=0.
                el=0.
                scale_view=1.
                removed=[]
            KEY_J:
                clip=2
                t=17./60.
                paused_clip=true
                view=0
                az=-52.
                el=5.
                scale_view=1.
            KEY_RIGHT,KEY_LEFT:
                clip=posmod(clip+(1 if e.keycode==KEY_RIGHT else -1),8 if anim.has_animation("ClimbGear") else 7)
                t=0.
            KEY_UP,KEY_DOWN:
                paused_clip=true
                t+=(.5 if e.keycode==KEY_UP else -.5)/60
            KEY_TAB:
                view=posmod(view+(-1 if e.shift_pressed else 1),8)
                az=0.
                el=0.
                scale_view=1.
            KEY_0:
                view=0
                az=0.
                el=0.
                scale_view=1.
                removed=[]
            KEY_H:hud.visible=not hud.visible
            KEY_C:toggle(["EQ18"])
            KEY_B:toggle(["Harness","E21"])
            KEY_G:toggle(["E11","E31"])
            KEY_A:toggle(["E39"])
            KEY_V:toggle(["E18"])
            KEY_T:toggle(["E16"])
            KEY_M:plain=not plain
            KEY_L:
                low=not low
                rebuild=true
    elif e is InputEventMouseMotion and e.button_mask&MOUSE_BUTTON_MASK_LEFT:
        az-=e.relative.x*.35
        el=clampf(el+e.relative.y*.24,-69,50)
    elif e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
        scale_view=clampf(scale_view*(.86 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1./.86),.21,3.8)
    else:return
    if rebuild:load_actor()
    update_pose()

func snap(row):
    var changed=low!=row.get("low",false) or int(row.get("person",0))!=person
    person=int(row.get("person",0))
    low=row.get("low",false)
    if changed:load_actor()
    clip=CLIPS.find(row.get("clip","Watch"))
    t=row.get("frame",0.)/60.
    view=int(row.get("view",0))
    removed=row.get("hide",[])
    plain=row.get("clay",false)
    hud.visible=row.get("hud",false)
    film_title.text=row.get("title","")
    update_pose(row)
    await process_frame
    await RenderingServer.frame_post_draw
    var img=root.get_texture().get_image()
    var stem=out.path_join(row.id)
    assert(img.save_png(stem+".png")==OK)
    var data={"view":str(cam.transform),"size":cam.size,"time":t,"visible":[]}
    for key in meshes:
        var mesh=meshes[key]
        if mesh.visible:data.visible.append(key)
        if row.get("bake",false):
            var baked=mesh.bake_mesh_from_current_skeleton_pose()
            var file=FileAccess.open(stem+"_"+key+".bin",FileAccess.WRITE)
            for i in baked.get_surface_count():
                var v=baked.surface_get_arrays(i)[Mesh.ARRAY_VERTEX] as PackedVector3Array
                file.store_buffer(v.to_byte_array())
            file.close()
    for name in ["Pelvis","Hand.L","Head","Mantle","ShieldHook","MaulHook"]:
        var p=joint(name)
        data[name]=[p.x,p.y,p.z]
    observations[row.id]=data

func launch():
    root.add_child(Controls.new())
    files=JSON.parse_string(FileAccess.get_file_as_string("res://cast.json"))
    setup()
    load_actor()
    update_pose()
    var args=OS.get_cmdline_user_args()
    if args.size()==0:
        active=true
        return
    if args[0]=="keys":
        active=true
        await process_frame
        for key in [KEY_J,KEY_O,KEY_B,KEY_C,KEY_L,KEY_H]:
            var e=InputEventKey.new()
            e.keycode=key
            e.pressed=true
            root.push_input(e,true)
            await process_frame
        assert(clip==7 and low and paused_clip and not hud.visible and not meshes["E11"].visible and not meshes["EQ18"].visible)
        handle_key_test()
        return
    out=args[0]
    var rows=JSON.parse_string(FileAccess.get_file_as_string(out.path_join("requests.json")))
    for row in rows:
        await snap(row)
    var file=FileAccess.open(out.path_join("observations.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify(observations))
    file.close()
    print("OUTFIT_OK ",observations.size())
    quit()

func handle_key_test():
    for key in [KEY_3,KEY_F,KEY_UP,KEY_M]:
        var e=InputEventKey.new()
        e.keycode=key
        e.pressed=true
        root.push_input(e,true)
        await process_frame
    if person==2 and clip==6 and view==0 and abs(t*60-.5)<.01 and meshes["E11"].visible and plain:
        print("KIT_KEYS_OK")
        quit()
    else:
        push_error("Key test failed")
        quit(2)
