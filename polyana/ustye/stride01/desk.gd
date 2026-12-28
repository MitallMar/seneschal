extends "res://show.gd"
# Desktop review at the original 2K map resolution.
var pick=OptionButton.new()
var slide=HSlider.new()
var tick=0.
var active=false
var speed=1.
var choice
var plan={}
var az=0.
var el=25.
var zoom=1.
var offset=Vector3.ZERO
var warm=false
var silhouette=false
var close=false
var foot=false
var data_path=""
var controls={}
var cursor
var pins=[]
var checks=0
var notes
var backdrop
var yaw0=0.
var last_role=""
var hold=0.
var framecount=0

func box(bg,stroke):
    var style=StyleBoxFlat.new()
    style.bg_color=Color(bg)
    style.border_color=Color(stroke)
    style.set_border_width_all(1)
    style.set_corner_radius_all(7)
    return style

func mark(id,yes):
    var b=controls[id]
    b.add_theme_stylebox_override("normal",box("64452c","be895b") if yes else box("203037","405258"))
    b.add_theme_color_override("font_color",Color("ffcc8b" if yes else "efe7d5"))

func button(id,x,y,w,txt,fn):
    var b=Button.new()
    b.position=Vector2(x,y)
    b.size=Vector2(w,49)
    b.text=txt
    b.focus_mode=Control.FOCUS_NONE
    b.add_theme_font_size_override("font_size",22)
    b.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
    b.add_theme_stylebox_override("hover",box("32474e","70aaa4"))
    b.add_theme_stylebox_override("pressed",box("795531","ddaa65"))
    b.pressed.connect(fn)
    controls[id]=b
    mark(id,false)
    hud.add_child(b)

func go():
    library={}
    for model in JSON.parse_string(FileAccess.get_file_as_string("res://program.json")):library[model.key]=model
    setup()
    root.content_scale_mode=Window.CONTENT_SCALE_MODE_VIEWPORT
    root.content_scale_size=Vector2i(1920,1080)
    root.content_scale_aspect=Window.CONTENT_SCALE_ASPECT_KEEP
    root.min_size=Vector2i(960,540)
    Engine.max_fps=60
    hud.size=Vector2(1920,1080)
    for node in hud.get_children():node.visible=false
    rect(0,0,1920,159,"0e181df6")
    rect(0,159,1920,1,"44575b")
    rect(0,917,1920,163,"0e181df6")
    rect(0,916,1920,1,"44575b")
    rect(37,23,4,43,"e8b071")
    text(59,12,470,61,33,"f7efdb").text="Косоходы    /    Боковой ход"
    var j=0
    for code in library:
        button(code,570+251*j,19,238,str(j+1)+"   "+library[code].title,form.bind(code))
        j+=1
    button("quit",1716,19,166,"Закрыть",quit)
    button("prev",38,91,60,"‹",next.bind(-1))
    pick.size=Vector2(500,49)
    pick.position=Vector2(110,91)
    pick.fit_to_longest_item=false
    pick.add_theme_font_size_override("font_size",23)
    pick.get_popup().add_theme_font_size_override("font_size",19)
    pick.add_theme_stylebox_override("normal",box("223138","465a5b"))
    pick.focus_mode=Control.FOCUS_NONE
    pick.item_selected.connect(selected)
    hud.add_child(pick)
    button("next",624,91,60,"›",next.bind(1))
    button("close",782,91,160,"Клешня",toggle.bind("close"))
    button("foot",952,91,140,"Опоры",toggle.bind("foot"))
    button("fire",1102,91,140,"Факел",toggle.bind("fire"))
    button("mask",1252,91,145,"Силуэт",toggle.bind("mask"))
    button("16",1407,91,118,"16 м",field.bind(16.))
    button("32",1535,91,118,"32 м",field.bind(32.))
    button("reset",1663,91,219,"Общий вид",home)
    notes=text(42,938,700,54,24,"ffcd8b")
    cursor=text(1520,938,367,54,23,"a8dacd",true)
    slide.position=Vector2(46,990)
    slide.size=Vector2(1830,19)
    slide.step=1.
    slide.focus_mode=Control.FOCUS_NONE
    slide.value_changed.connect(seek)
    hud.add_child(slide)
    button("play",39,1016,139,"Пуск",play)
    button("back",189,1016,82,"−1",step.bind(-1))
    button("ahead",282,1016,82,"+1",step.bind(1))
    button("speed",375,1016,133,"1×",slower)
    button("again",519,1016,156,"С начала",rewind)
    text(750,1010,1130,57,20,"9badaa",true).text="ЛКМ   поворот       ПКМ   сдвиг       Колесо   масштаб       Пробел   пауза       Стрелки   кадр       R   сброс"
    for i in 8:
        var p=MeshInstance3D.new()
        p.mesh=CylinderMesh.new()
        p.mesh.top_radius=.042
        p.mesh.bottom_radius=.052
        p.mesh.height=.008
        var mat=StandardMaterial3D.new()
        mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
        p.material_override=mat
        p.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        scene.add_child(p)
        pins.append(p)
    root.window_input.connect(input_event)
    form("K01")
    process_frame.connect(advance)
    var args=OS.get_cmdline_user_args()
    print("STRIDE READY")
    if args.size()==1:verify(args[0])

func form(k):
    choice=null
    load_form(k)
    for code in library:mark(code,k==code)
    pick.clear()
    for i in current.choices.size():
        var c=current.choices[i]
        var pre="Связка   /   " if i<current.family else "Клип   /   "
        pick.add_item(pre+c.label)
    sk.extra_cull_margin=6.
    home()
    selected(0)
    active=false
    update_buttons()

func home():
    close=false
    az=current.view[0]
    el=current.view[1]
    offset=Vector3.ZERO
    zoom=1.
    update_buttons()
    if choice!=null and current.moves.has(choice.parts[0].role):render_pose()

func field(w):
    close=false
    zoom=w/(current.span*1.14)
    el=49 if w==16 else 54
    az=0.
    offset=Vector3.ZERO
    update_buttons()
    render_pose()

func toggle(id):
    if id=="close":
        close=not close
        zoom=1.
        offset=Vector3.ZERO
        el=16. if close else current.view[1]
    if id=="foot":foot=not foot
    if id=="fire":warm=not warm;silhouette=false
    if id=="mask":silhouette=not silhouette
    update_buttons()
    render_pose()

func selected(i):
    pick.select(i)
    choice=current.choices[i]
    tick=0.
    hold=0.
    slide.max_value=choice.ticks
    active=true
    update_buttons()
    render_pose()

func next(n):
    selected(posmod(pick.selected+n,pick.item_count))

func update_buttons():
    controls.play.text="Пауза" if active else "Пуск"
    controls.speed.text=("1×" if speed==1. else "0,5×" if speed==.5 else "0,25×")
    for id in ["close","foot","fire","mask","play"]:mark(id,{"close":close,"foot":foot,"fire":warm and not silhouette,"mask":silhouette,"play":active}[id])

func slower():
    speed=.5 if speed==1. else .25 if speed==.5 else 1.
    update_buttons()

func seek(v):
    tick=clampf(v,0.,choice.ticks)
    active=false
    update_buttons()
    render_pose()

func step(n):
    seek(round(tick/4.)*4.+n*4.)

func play():
    active=not active
    if active and tick>=choice.ticks:tick=0.;hold=0.
    update_buttons()

func rewind():
    seek(0.)
    play()

func input_event(e):
    if e is InputEventKey and e.pressed and not e.echo:
        match e.keycode:
            KEY_SPACE:play()
            KEY_LEFT:step(-1)
            KEY_RIGHT:step(1)
            KEY_R:home()
            KEY_F:toggle("fire")
            KEY_1,KEY_2,KEY_3,KEY_4:form("K0"+str(e.keycode-KEY_1+1))
            KEY_ESCAPE:quit()
    elif e is InputEventMouseButton and e.pressed and e.position.y>160 and e.position.y<915:
        if e.button_index==MOUSE_BUTTON_WHEEL_UP:zoom*=.86
        if e.button_index==MOUSE_BUTTON_WHEEL_DOWN:zoom/=.86
        zoom=clampf(zoom,.15,12.)
        render_pose()
    elif e is InputEventMouseMotion and e.position.y>160 and e.position.y<915:
        if e.button_mask&MOUSE_BUTTON_MASK_LEFT:
            az-=e.relative.x*.29
            el=clampf(el+e.relative.y*.24,1.,89.)
            render_pose()
        elif e.button_mask&MOUSE_BUTTON_MASK_RIGHT:
            offset+=(-camera.basis.x*e.relative.x+camera.basis.y*e.relative.y)*camera.size/1080.
            render_pose()

func render_pose():
    var point=choice.parts[0]
    for part in choice.parts:
        if part.start<=tick:point=part
    var m=current.moves[point.role]
    var t=roundi(tick-point.start)
    lights("mask" if silhouette else "fire" if warm else "day")
    pose(point.role,t,point.base)
    var at=Vector3(0.,current.view[2],current.view[3])
    var width=current.span*1.14
    var rig=sk.get_node(sk.skeleton)
    if close:
        var side="L" if point.role=="Nip" else "R"
        var bone=rig.find_bone("palm."+side)
        var ref=Vector3(-.395,.145,.59) if tag=="K01" else Vector3(-.543,.736,.433) if tag=="K02" else Vector3(-.916,1.26,1.25) if tag=="K03" else Vector3(-.66,.58,1.57)
        if side=="L":ref=Vector3(.4,.2,.57)
        at=rig.global_transform*(rig.get_bone_global_pose(bone)*(rig.get_bone_global_rest(bone).affine_inverse()*ref))-actor.global_position
        width=.99 if tag=="K01" or tag=="K02" else 1.65 if tag=="K03" else 2.26
    at+=offset
    look(width*zoom,az,el,[at.x,at.y,at.z])
    var n=0
    var j=0
    for k in m.contacts:
        var down=false
        for period in m.contacts[k]:
            if t/120.>=period[0]-.000001 and t/120.<=period[1]+.000001:down=true
        if down:n+=1
        var ring=pins[j]
        ring.visible=foot and not silhouette
        if ring.visible:
            var v=current.feet[k]
            var pt=rig.global_transform*(rig.get_bone_global_pose(rig.find_bone(k))*Vector3(v[0],v[1],v[2]))
            ring.position=Vector3(pt.x,.005,pt.z)
            ring.material_override.albedo_color=Color("82e3bf" if down else "f29556")
        j+=1
    notes.text=m.label+"     /     "+str(n)+" опор"
    cursor.text=("%.2f / %.2f с"%[tick/120.,choice.ticks/120.]).replace(".",",")
    slide.set_value_no_signal(tick)
    last_role=point.role

func advance():
    if active:
        var dt=minf(.1,root.get_process_delta_time())
        tick=minf(choice.ticks,tick+dt*120.*speed)
        if tick==choice.ticks:
            hold+=dt
            if hold>.55:tick=0.;hold=0.
        render_pose()

func verify(dst):
    var total=0
    for k in library:
        form(k)
        for i in current.choices.size():
            selected(i)
            for f in [0.,.44,1.]:
                seek(f*choice.ticks)
                assert(player.has_animation(clip) and current.moves.has(last_role))
            total+=1
        selected(0)
        seek(.52*choice.ticks)
        toggle("foot")
        for j in 4:await RenderingServer.frame_post_draw
        assert(root.get_texture().get_image().save_png(dst.path_join(k+".png"))==OK)
        toggle("foot")
        for option in ["fire","mask","close"]:toggle(option);toggle(option)
        step(1)
        home()
    form("K01")
    await process_frame
    await click_button("play")
    for i in 4:await process_frame
    assert(active and tick>0.)
    await click_button("play")
    var held=tick
    await process_frame
    assert(not active and held==tick)
    await click_button("ahead")
    assert(tick>held)
    await click_button("K02")
    assert(tag=="K02" and not active)
    await click_button("foot")
    assert(foot and pins[0].visible)
    await click_button("16")
    assert(abs(camera.size-16.)<.001)
    await click_button("reset")
    await click_button("next")
    assert(pick.selected==1 and active)
    print("DESK ",total)
    quit()

func click_button(id):
    var at=controls[id].get_global_rect().get_center()
    for pressed in [true,false]:
        var e=InputEventMouseButton.new()
        e.position=at
        e.global_position=at
        e.button_index=MOUSE_BUTTON_LEFT
        e.pressed=pressed
        root.push_input(e,true)
        await process_frame
    await process_frame
