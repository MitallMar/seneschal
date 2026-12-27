extends SceneTree
# Standalone fitting stage. Rig01 bind matrices in mm, glTF and Godot in m.
const CLIPS = ["Watch","Walk","Block","Climb","Bend","Turn"]
const ACTIONS = ["Стойка","Ходьба","Блок","Уступ","Сгиб","Поворот"]
const VIEWS = ["Пара","Сзади","Правая","Левая","Весь рост","16 м","32 м","Предмет","Изнанка","Профиль"]
var folder
var cast
var person = 0
var action = 0
var view = 0
var shoes = true
var worn = true
var source = false
var low = false
var neutral = false
var solo_body = true
var stopped = false
var active = false
var clock = 0.
var zoom = 1.
var az = 0.
var el = 0.
var hud
var heading
var note
var step_label
var actor
var human
var skeleton
var boot_mesh
var boot
var anim
var gear = []
var sockets = []
var base = []
var transforms = []
var cam
var clay = StandardMaterial3D.new()
var frames = {}
var film_label
var out = ""

class Controls extends Node:
    func _input(event):
        get_tree().handle(event)

func _initialize():
    launch.call_deferred()

func model(path):
    var gltf = GLTFDocument.new()
    var state = GLTFState.new()
    if gltf.append_from_file(folder.path_join(path),state) != OK:
        push_error(path)
        quit(2)
        return null
    return gltf.generate_scene(state,60,false,false)

func label(x,y,size,color):
    var l = Label.new()
    l.position = Vector2(x,y)
    l.add_theme_font_size_override("font_size",size)
    l.add_theme_color_override("font_color",Color(color))
    hud.add_child(l)
    return l

func setup():
    var env = Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color("263338")
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color("d7e4f0")
    env.ambient_light_energy = .66
    var world = WorldEnvironment.new()
    world.environment = env
    root.add_child(world)
    for it in [[Vector3(-37,-34,0),1.16,"ffebce"],[Vector3(-34,148,0),.88,"ffdfb2"],[Vector3(-60,67,0),.42,"d5eaff"]]:
        var l = DirectionalLight3D.new()
        l.rotation_degrees = it[0]
        l.light_color = Color(it[2])
        l.light_energy = it[1]
        l.shadow_enabled = false
        root.add_child(l)
    cam = Camera3D.new()
    cam.projection = Camera3D.PROJECTION_ORTHOGONAL
    root.add_child(cam)
    cam.current = true
    clay.albedo_color = Color("c9beac")
    clay.roughness = .78
    clay.cull_mode = BaseMaterial3D.CULL_DISABLED
    hud = CanvasLayer.new()
    root.add_child(hud)
    for r in [Rect2(0,0,1280,84),Rect2(0,746,1280,54)]:
        var p = ColorRect.new()
        p.position = r.position
        p.size = r.size
        p.color = Color("112027f5")
        hud.add_child(p)
    heading = label(26,9,23,"f8e6bf")
    note = label(28,45,16,"afd2cb")
    step_label = label(1020,28,19,"e3ba77")
    label(26,761,15,"e3daca").text = "1–6   Фигура     ← →   Клип     ↑ ↓   Кадр     Tab   Вид     T   Сапоги     B   Снять     O   Движение     L   Сетка     M   Материал     V   Тело     H   Подписи     Пробел   Пауза"

func load_actor():
    if actor:
        actor.free()
    actor = Node3D.new()
    root.add_child(actor)
    var item = cast[person]
    folder = ProjectSettings.globalize_path("res://").path_join(item.key)
    human = model("body.glb" if source else ("boot_motion.glb" if shoes else "bare_motion.glb"))
    actor.add_child(human)
    skeleton = human.find_children("*","Skeleton3D",true,false)[0]
    anim = human.find_children("*","AnimationPlayer",true,false)[0]
    anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    for clip in CLIPS:
        if not anim.has_animation(clip):
            push_error("missing clip "+clip)
            quit(2)
            return
    boot = model("boots.glb")
    actor.add_child(boot)
    boot_mesh = boot.find_children("*","MeshInstance3D",true,false)[0]
    var boot_sk = boot.find_children("*","Skeleton3D",true,false)[0]
    for i in skeleton.get_bone_count():
        if boot_sk.get_bone_name(i) != skeleton.get_bone_name(i):
            push_error("joint order")
            quit(2)
            return
    boot_mesh.skeleton = boot_mesh.get_path_to(skeleton)
    gear = []
    sockets = []
    base = []
    for side in [".R",".L"]:
        var idx = skeleton.find_bone("Shin"+side)
        var a = item.mounts_mm[side]
        var b = Transform3D(Vector3(a[0][0],a[2][0],-a[1][0]),Vector3(a[0][2],a[2][2],-a[1][2]),
                Vector3(-a[0][1],-a[2][1],a[1][1]), Vector3(a[0][3],a[2][3],-a[1][3])*.001)
        sockets.append(idx)
        base.append(skeleton.get_bone_global_rest(idx).affine_inverse()*b)
        var part = model(("boot/" if shoes else "bare/")+("steel_lod.glb" if low else "steel.glb"))
        actor.add_child(part)
        gear.append(part)
    update_pose()

func update_pose():
    var clip = CLIPS[action]
    if anim.current_animation != clip:
        anim.play(clip)
    clock = clampf(clock,0.,anim.get_animation(clip).length)
    anim.seek(clock,true)
    anim.advance(0)
    skeleton.force_update_all_bone_transforms()
    var item = cast[person]
    var single = view in [7,8,9]
    human.visible = not single and solo_body
    boot.visible = not single and shoes and solo_body
    transforms = []
    var focus = []
    for i in 2:
        var tf = skeleton.global_transform*skeleton.get_bone_global_pose(sockets[i])*base[i]
        transforms.append(tf)
        gear[i].visible = (i==1 if single else worn)
        gear[i].transform = Transform3D.IDENTITY if single else tf
        for mesh in gear[i].find_children("*","MeshInstance3D",true,false):
            mesh.material_override = clay if neutral else null
        focus.append(tf*Vector3(0,item.length*.000525,0))
    var target = (focus[0]+focus[1])*.5
    var size = [1.01,1.01,.71,.71,2.88,16.,32.,.54,.54,.54][view]
    if view in [2,3]:
        target = focus[view-2]
    if view in [4,5,6]:
        # A/B share the original camera track even when IK moves the pelvis.
        var index = clampi(roundi(clock*120),0,item.centres[clip].size()-1)
        var center = item.centres[clip][index]
        target = Vector3(center[0],center[1],center[2])
    if single:
        target = Vector3(0,.222,0)
    var a = deg_to_rad(az+[10,178,-58,58,-32,-30,-30,19,183,90][view])
    var e = deg_to_rad(el+[7,4,8,8,9,49,54,10,9,0][view])
    cam.size = size*zoom
    cam.position = target+Vector3(sin(a)*cos(e),sin(e),cos(a)*cos(e))*6.
    cam.look_at(target)
    heading.text = "ДОЗОРНЫЙ    /    EQ14      ·      "+item.title+"      /      "+ACTIONS[action]
    note.text = VIEWS[view]+"    ·    "+("Сапоги" if shoes else "Босиком")+"    ·    "+("Исходный клип" if source else "С ограничениями")+"    ·    "+("Походная" if low else "Подробная")+"    ·    "+("Один материал" if neutral else "Сталь")+"    ·    "+("Отдельно" if single else ("На ногах" if worn else "Снято"))
    step_label.text = ("Пауза" if stopped else "0,55 ×")+"   /   кадр "+str(snapped(clock*60,.1))

func _process(dt):
    if active and not stopped:
        clock = fposmod(clock+dt*.55,anim.get_animation(CLIPS[action]).length)
        update_pose()
    return false

func handle(e):
    if not active:return
    var rebuild = false
    if e is InputEventKey and e.pressed and not e.echo:
        if e.keycode >= KEY_1 and e.keycode <= KEY_6:
            person = (e.keycode-KEY_1)%cast.size()
            rebuild = true
        match e.keycode:
            KEY_ESCAPE:quit()
            KEY_SPACE:stopped = not stopped
            KEY_LEFT,KEY_RIGHT:
                action = posmod(action+(1 if e.keycode==KEY_RIGHT else -1),CLIPS.size())
                clock = 0
            KEY_UP,KEY_DOWN:
                stopped = true
                clock = snapped(clock,1./60.)+(1./60. if e.keycode==KEY_UP else -1./60.)
            KEY_TAB:
                view = posmod(view+(-1 if e.shift_pressed else 1),VIEWS.size())
                az=0.;el=0.;zoom=1.
                low=view in [5,6]
                rebuild=true
            KEY_T:
                shoes=not shoes
                rebuild=true
            KEY_B:worn=not worn
            KEY_O:
                source=not source
                rebuild=true
            KEY_L:
                low=not low
                rebuild=true
            KEY_V:solo_body=not solo_body
            KEY_M:neutral=not neutral
            KEY_H:hud.visible=not hud.visible
            KEY_0:
                zoom=1.;az=0.;el=0.
    elif e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
        az-=e.relative.x*.35
        el=clampf(el+e.relative.y*.24,-69,28)
    elif e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
        zoom=clampf(zoom*(.86 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1./.86),.35,3.8)
    else:return
    if rebuild:load_actor()
    else:update_pose()

func capture(row):
    var reload = person!=int(row.person) or low!=row.low or shoes!=row.shoes or source!=row.source
    person=int(row.person)
    action=CLIPS.find(row.clip)
    clock=row.frame/60.
    shoes=row.shoes
    view=int(row.view)
    low=row.low
    neutral=row.neutral
    worn=row.worn
    source=row.source
    solo_body=row.get("human",true)
    if reload:load_actor()
    else:update_pose()
    if row.has("title"):
        if not film_label:
            film_label=Label.new()
            film_label.position=Vector2(200,20)
            film_label.size=Vector2(880,42)
            film_label.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
            film_label.add_theme_font_size_override("font_size",24)
            film_label.add_theme_color_override("font_color",Color("ffe5b8"))
            film_label.add_theme_constant_override("outline_size",6)
            film_label.add_theme_color_override("font_outline_color",Color("142026"))
            root.add_child(film_label)
        film_label.text=row.title
    await process_frame
    await RenderingServer.frame_post_draw
    var image=root.get_texture().get_image()
    var stem=out.path_join(row.id)
    if image.save_png(stem+".png")!=OK:
        push_error("capture failed")
        quit(2)
    var sockets_out=[]
    for tf in transforms:
        sockets_out.append([tf.origin.x,tf.origin.y,tf.origin.z])
    if row.get("bake",false):
        var mesh=boot_mesh.bake_mesh_from_current_skeleton_pose()
        var arr=mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array
        var f=FileAccess.open(stem+".bin",FileAccess.WRITE)
        f.store_buffer(arr.to_byte_array())
        f.close()
    frames[row.id]={"camera":str(cam.transform),"size":cam.size,"sockets":sockets_out,"frame":clock*60.,"name":cast[person].key}

func launch():
    cast=JSON.parse_string(FileAccess.get_file_as_string("res://cast.json"))
    root.add_child(Controls.new())
    setup()
    load_actor()
    var args=OS.get_cmdline_user_args()
    if args.size()==0:
        active=true
        return
    if args[0]=="keys":
        active=true
        await process_frame
        for key in [KEY_SPACE,KEY_T,KEY_O,KEY_B,KEY_TAB,KEY_M,KEY_2,KEY_V,KEY_RIGHT,KEY_UP,KEY_L]:
            var e=InputEventKey.new()
            e.keycode=key
            e.pressed=true
            root.push_input(e,true)
            await process_frame
        if stopped and not shoes and not worn and source and neutral and low and not solo_body and view==1 and person==1 and action==1:
            print("EQ14_KEYS_OK")
            quit()
        else:
            push_error("EQ14 key handling "+str([stopped,shoes,worn,source,neutral,low,solo_body,view,person,action]))
            quit(2)
        return
    hud.visible=false
    out=args[0]
    var rows=JSON.parse_string(FileAccess.get_file_as_string(out.path_join("requests.json")))
    for row in rows:
        await capture(row)
    var record=FileAccess.open(out.path_join("observations.json"),FileAccess.WRITE)
    record.store_string(JSON.stringify(frames))
    record.close()
    print("EQ14_ROOM ",frames.size())
    quit()
