extends Node3D
const CLIPS=["Idle","Watch","Spit","SpitLeft","SpitRight","Cancel","Flinch","Wilt"]
const NAMES=["Покой","Осмотр","Прямо","Влево","Вправо","Отмена","Ранение","Увядание"]
const DEMO=[0,2,1,3,4,5,6,7]
const PIXELS=[150,200,250,300]
const SPANS=[3.62299323,2.70596433,2.16369271,1.80248916]
var sp:Node3D
var ap:AnimationPlayer
var sk:Skeleton3D
var muzzle:int
var cam:Camera3D
var puff
var outlet={}
var cloths=[]
var clip=2
var playing=true
var demo=false
var playlist=0
var effect=true
var f=0.
var rate=1.
var az=38.
var el=23.
var target=Vector3(0,.70,.11)
var span=2.27
var large=-1
var drag=false
var ui:CanvasLayer
var ticks:HSlider
var readout:Label
var status:Label
var controls=[]
var start_btn:Button
var fx_btn:Button
var auto_btn:Button
var clocking=true
var ui_pending=false
var oldsize=Vector2i.ZERO
var auto_dir=""
var kind=""
const INK=Color("#f2e7d2")
const MUTED=Color("#b4c7c1")
const GOLD=Color("#f4bc73")

func _ready():
    var args=OS.get_cmdline_user_args()
    clocking=args.is_empty()
    if not clocking:
        auto_dir=args[0]
        kind=args[1]
    create_stage()
    setup_actor()
    if clocking or kind=="smoke":
        tools()
        sync()
    if not clocking:record.call_deferred()

func light_node(point:Vector3,power:float,color:Color,shadow=false):
    var l=DirectionalLight3D.new()
    add_child(l)
    l.light_energy=power
    l.light_color=color
    l.position=point
    l.look_at(Vector3.ZERO,Vector3.UP)
    l.shadow_enabled=shadow
    l.directional_shadow_max_distance=12.
    l.shadow_bias=.015
    l.shadow_normal_bias=.37
    l.shadow_blur=1.8
    return l

func create_stage():
    get_viewport().msaa_3d=Viewport.MSAA_4X
    cam=Camera3D.new()
    cam.name='M6'
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.near=.04
    cam.far=32.
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("#13201f")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("#bccee0")
    env.ambient_light_energy=.42
    cam.environment=env
    add_child(cam)
    cam.current=true
    var slab=MeshInstance3D.new()
    var plane=PlaneMesh.new()
    plane.size=Vector2(70.,70.)
    var ground=ShaderMaterial.new()
    ground.shader=preload("res://ground.gdshader")
    plane.material=ground
    slab.mesh=plane
    slab.position.y=-.001
    add_child(slab)
    light_node(Vector3(-2,3.8,2.5),1.06,Color("#ffe6d2"),true)
    light_node(Vector3(1.5,2.2,-2.8),.70,Color("#ffdfbc"))
    light_node(Vector3(2,.6,1),.29,Color("#bad6fc"))
    camera_place()
func setup_actor():
    sp=load("res://Spitter.glb").instantiate()
    add_child(sp)
    ap=sp.find_children("*","AnimationPlayer",true,false)[0]
    sk=sp.find_children("*","Skeleton3D",true,false)[0]
    for m in sp.find_children("*","MeshInstance3D",true,false):
        if m.get_blend_shape_count()==4:cloths.append(m)
    muzzle=sk.find_bone('Muzzle')
    ap.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    puff=preload("res://spores.gd").new()
    add_child(puff)
    puff.setup()
    for c in [2,3,4]:
        var samples=[]
        ap.play(CLIPS[c])
        for frame in range(90,106):
            ap.seek(frame/60.,true)
            ap.advance(0)
            samples.append(sk.global_transform*sk.get_bone_global_pose(muzzle))
        outlet[c]=samples
    select(2)
func camera_place():
    var vp=get_viewport().get_visible_rect().size
    if large>=0:
        var ratio=vp.y/448.
        span=SPANS[large]*ratio
        cam.v_offset=-.25*span/vp.y if large==2 else 0.
    else:cam.v_offset=0.
    var a=deg_to_rad(az)
    var e=deg_to_rad(el)
    cam.size=span
    cam.position=target+6.*Vector3(sin(a)*cos(e),sin(e),cos(a)*cos(e))
    cam.look_at(target,Vector3.UP)
func closeup():
    large=-1;az=38.;el=23.;span=2.27
    target=Vector3(0.,.70,.11)
    camera_place()
    sync()
func preset(i:int):
    large=i;az=34.;el=49.
    target=Vector3(0.,.70,.03)
    camera_place()
    sync()
func select(i:int):
    clip=i;f=0.
    ap.play(CLIPS[i])
    pose()
    sync()
func duration()->float:
    return round(ap.get_animation(CLIPS[clip]).length*60.)
func pose():
    ap.seek(f/60.,true)
    ap.advance(0)
    if effect and outlet.has(clip):
        puff.display((f-90.)/60.,outlet[clip])
    else:puff.visible=false
func _process(delta):
    if not clocking:return
    var size=get_viewport().size
    if size!=oldsize:
        oldsize=size
        camera_place()
    if not playing:return
    f+=min(delta,.09)*60.*rate
    if f>duration():
        if demo:
            playlist=(playlist+1)%DEMO.size()
            select(DEMO[playlist])
        elif clip==7:
            f=duration()
            playing=false
        else:f=fmod(f,duration())
    pose()
    sync()
func sync():
    if ui==null:return
    for i in controls.size():controls[i].set_pressed_no_signal(i==clip)
    ticks.max_value=duration()
    ticks.set_value_no_signal(f)
    var phase=NAMES[clip]
    if clip in [2,3,4]:
        phase="Прицеливание" if f<75 else "Готов" if f<90 else "Выброс" if f<106 else "Отдача" if f<123 else "Возврат"
    readout.text="%s   ·   %03d / %03d" % [phase,roundi(f)+1,roundi(duration())+1]
    start_btn.text="Пауза" if playing else "Пуск"
    fx_btn.set_pressed_no_signal(effect)
    auto_btn.set_pressed_no_signal(demo)
    status.text="Вращение мышью   ·   Масштаб колесом   ·   H скрывает меню"
func toggle():
    if clip==7 and f>=duration():f=0.
    playing=not playing
    sync()
func jump(value):
    playing=false
    f=clamp(value,0.,duration())
    pose();sync()
func manual(i):
    playing=true;demo=false
    select(i)
func _unhandled_input(event):
    if not clocking:return
    if event is InputEventMouseButton:
        if event.button_index==MOUSE_BUTTON_LEFT:drag=event.pressed
        if event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN] and event.pressed:
            large=-1
            span=clamp(span*(.88 if event.button_index==MOUSE_BUTTON_WHEEL_UP else 1.14),1.35,12.)
            camera_place()
    if event is InputEventMouseMotion and drag and (event.button_mask & MOUSE_BUTTON_MASK_LEFT):
        large=-1
        az-=event.relative.x*.36
        el=clamp(el+event.relative.y*.24,9.,82.)
        camera_place()
    if event is InputEventKey and event.pressed:
        match event.keycode:
            KEY_SPACE:toggle()
            KEY_LEFT:jump(round(f)-1)
            KEY_RIGHT:jump(round(f)+1)
            KEY_H:ui.visible=not ui.visible
            KEY_ESCAPE:get_tree().quit()
            KEY_R:closeup()
            KEY_F:effect=not effect;pose();sync()
            _:
                if event.keycode>=KEY_1 and event.keycode<=KEY_8:manual(event.keycode-KEY_1)
func block(parent,anchors,top,bottom):
    var panel=PanelContainer.new()
    parent.add_child(panel)
    panel.anchor_top=anchors
    panel.anchor_bottom=anchors
    panel.anchor_right=1
    panel.offset_top=top;panel.offset_bottom=bottom
    var box=StyleBoxFlat.new()
    box.bg_color=Color(.038,.076,.075,.94)
    box.content_margin_left=22.;box.content_margin_right=22.
    box.content_margin_top=10.;box.content_margin_bottom=10.
    panel.add_theme_stylebox_override('panel',box)
    return panel
func row(parent):
    var bar=HBoxContainer.new()
    bar.add_theme_constant_override("separation",7)
    parent.add_child(bar)
    return bar
func label(parent,content:String,tint:Color,fs:int,expand=false):
    var t=Label.new()
    t.text=content
    t.add_theme_color_override("font_color",tint)
    t.add_theme_font_size_override("font_size",fs)
    if expand:t.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    parent.add_child(t)
    return t
func button(parent,content:String,callable:Callable,toggleable=false):
    var b=Button.new()
    b.text=content;b.focus_mode=Control.FOCUS_NONE;b.toggle_mode=toggleable
    parent.add_child(b)
    for k in ["normal","pressed","hover","hover_pressed"]:
        var box=StyleBoxFlat.new()
        box.bg_color=Color("#84512a") if "pressed" in k else (Color("#3a5855") if k=="hover" else Color("#223633"))
        box.set_corner_radius_all(5);box.content_margin_left=12.;box.content_margin_right=12.
        box.content_margin_top=6.;box.content_margin_bottom=6.
        b.add_theme_stylebox_override(k,box)
    b.pressed.connect(callable)
    return b
func tools():
    ui=CanvasLayer.new();add_child(ui)
    var top=row(block(ui,0,0,64))
    label(top,"Плевун   /   Венечники",INK,23,true)
    label(top,"Высота в покое",MUTED,15)
    for i in PIXELS.size():button(top,str(PIXELS[i]),preset.bind(i))
    button(top,"Крупно",closeup)
    fx_btn=button(top,"Выброс",func():effect=not effect;pose();sync(),true)
    var container=VBoxContainer.new()
    block(ui,1,-108,0).add_child(container)
    var nav=row(container)
    for i in CLIPS.size():controls.append(button(nav,NAMES[i],manual.bind(i),true))
    label(nav,"",MUTED,15,true)
    auto_btn=button(nav,"Все движения",func():demo=not demo;playlist=0;playing=true;select(0),true)
    start_btn=button(nav,"Пауза",toggle)
    var progress=row(container)
    readout=label(progress,"",GOLD,16);readout.custom_minimum_size.x=238.
    ticks=HSlider.new()
    ticks.focus_mode=Control.FOCUS_NONE
    ticks.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    ticks.size_flags_vertical=Control.SIZE_SHRINK_CENTER
    ticks.step=1.
    ticks.value_changed.connect(jump)
    progress.add_child(ticks)
    button(progress,"¼",func():rate=.25)
    button(progress,"½",func():rate=.5)
    button(progress,"1×",func():rate=1.)
    status=label(progress,"",MUTED,13)
func record():
    for i in 4:await RenderingServer.frame_post_draw
    var jobs=JSON.parse_string(FileAccess.get_file_as_string(auto_dir.path_join('jobs.json')))
    var capture=load("res://godot_capture.gd")
    var report=[]
    var frames=0
    for job in jobs:
        if int(job.px)>=0:preset(int(job.px))
        else:
            large=-1
            az=job.az;el=job.el;span=job.span
            target=Vector3(job.x,job.y,job.z)
            camera_place()
        effect=job.fx
        select(int(job.clip))
        var idx=0
        for tick in job.frames:
            jump(tick)
            for i in 2:await RenderingServer.frame_post_draw
            var file=auto_dir.path_join(job.name+"-%04d.png"%idx)
            var img=get_viewport().get_texture().get_image()
            if tick in [0.,38.,75.,90.,98.,106.,120.,150.,200.] or job.frames.size()<24:
                var meta=capture.snapshot(cam,"M6-2 Stage",job.name,int(tick),tick/60.,
                      {"light":"ground","exposure":1,"post":"off","warmup":2,"lod":0,"clip":CLIPS[clip]},["Spitter"])
                if not capture.save(file,img,meta):push_error("image error");get_tree().quit(4)
            elif img.save_png(file)!=OK:push_error("image error");get_tree().quit(5)
            var tr=sk.global_transform*sk.get_bone_global_pose(muzzle)
            report.append([job.name,idx,clip,tick,[tr.origin.x,tr.origin.y,tr.origin.z],puff.visible])
            idx+=1
            frames+=1
    var file=FileAccess.open(auto_dir.path_join("samples.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify(report))
    file.close()
    print("THEATRE OK ",frames)
    get_tree().quit()
