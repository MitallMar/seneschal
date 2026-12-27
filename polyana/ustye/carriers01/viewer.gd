extends Node3D
# The imported GLB is stationary. Only this parent supplies travel.
const CLAY=Color("#efbc75")
const COOL=Color("#8fd7cd")
const INK=Color("#111c20")
const PAPER=Color("#f4eddd")
const MUTED=Color("#afc3c4")
var camera:Camera3D
var env:Environment
var key_light:DirectionalLight3D
var rim:DirectionalLight3D
var fire:OmniLight3D
var floor_mesh:MeshInstance3D
var floor_mat:ShaderMaterial
var matte:StandardMaterial3D
var specimen:Node3D
var actor:Node3D
var player:AnimationPlayer
var rig:Skeleton3D
var meshes=[]
var ghost:Node3D
var markers=[]
var title:String
var key:String
var clips:Dictionary
var order:Array
var name_now:String
var moment=0.
var running=true
var follow=0.
var speed=.50
var looping=0
var light_mode=0
var span=0
var yaw=.41
var elevation=.45
var mag=1.
var guides=true
var dots=false
var drift=0.
var sheet={}
var gui:CanvasLayer
var ui:Control
var labels={}
var chips=[]
var buttons={}
var fonts={}
var drag=false
var logdir=""
var options={}
var frame_now=0
var shots=0
var autoplay=true
var chain=[]
var base_x=0.
var base_angle=0.
var lane=Vector2(-1,-1)

func _ready():
    build_stage()
    var args=OS.get_cmdline_user_args()
    var book=JSON.parse_string(FileAccess.get_file_as_string("res://cast.json"))
    sheet=book
    if "--batch" in args:
        logdir=args[args.find("--batch")+1]
        options=JSON.parse_string(FileAccess.get_file_as_string(logdir.path_join("show.json")))
    var first=options.get("key",book.keys()[0])
    if "--key" in args:
        first=args[args.find("--key")+1]
    build_ui()
    choose(first)
    if logdir!="":
        autoplay=false
        if options.has("exercise"):
            exercise.call_deferred()
        else:
            batch.call_deferred()

func build_stage():
    camera=Camera3D.new()
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    camera.near=.04
    camera.far=70.
    add_child(camera)
    camera.current=true
    env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("#bfdbfa")
    camera.environment=env
    key_light=DirectionalLight3D.new()
    key_light.rotation_degrees=Vector3(-53,-39,0)
    key_light.shadow_enabled=true
    key_light.shadow_bias=.015
    key_light.shadow_normal_bias=.92
    key_light.directional_shadow_max_distance=35.
    key_light.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
    add_child(key_light)
    rim=DirectionalLight3D.new()
    rim.rotation_degrees=Vector3(-37,137,0)
    rim.light_color=Color("#b2ccf7")
    add_child(rim)
    fire=OmniLight3D.new()
    fire.light_color=Color("#ffb776")
    fire.omni_range=6.
    fire.light_energy=4.5
    fire.position=Vector3(-1.6,1.9,1.85)
    fire.shadow_enabled=true
    add_child(fire)
    matte=StandardMaterial3D.new()
    matte.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    matte.albedo_color=Color("#16222a")
    floor_mesh=MeshInstance3D.new()
    var plane=PlaneMesh.new()
    plane.size=Vector2(12.,12.)
    plane.subdivide_width=240
    plane.subdivide_depth=240
    floor_mat=ShaderMaterial.new()
    floor_mat.shader=preload("res://floor.gdshader")
    plane.material=floor_mat
    floor_mesh.mesh=plane
    add_child(floor_mesh)
    specimen=Node3D.new()
    add_child(specimen)
    ghost=Node3D.new()
    add_child(ghost)
    for i in 8:
        var patch=MeshInstance3D.new()
        var rim_mesh=TorusMesh.new()
        rim_mesh.inner_radius=.044
        rim_mesh.outer_radius=.063
        rim_mesh.rings=18
        rim_mesh.ring_segments=6
        var mat=matte.duplicate()
        mat.no_depth_test=true
        rim_mesh.material=mat
        patch.mesh=rim_mesh
        ghost.add_child(patch)
        markers.append(patch)

func choose(id):
    key=id
    if actor:
        actor.free()
    var data=sheet[id]
    title=data.title
    actor=load("res://"+key+".glb").instantiate()
    specimen.add_child(actor)
    rig=actor.find_children("*","Skeleton3D",true,false)[0]
    player=actor.find_children("*","AnimationPlayer",true,false)[0]
    player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    meshes=actor.find_children("*","MeshInstance3D",true,false)
    clips=data.clips
    order=data.order
    assert(player.get_animation_list().size()==order.size())
    for name_k in order:
        assert(player.has_animation(name_k))
    lights(0)
    view_reset()
    pick(data.start)

func view_reset():
    yaw=.42
    elevation=.49
    span=0
    mag=1.
    follow=0.
    aim()

func aim():
    var pivot=Vector3(follow,.666,.27)
    var scale_v=sheet[key].camera if sheet.has(key) else 3.2
    var phi=elevation
    if span!=0:
        phi=deg_to_rad(49. if span==16 else 54.)
        scale_v=float(span)*get_viewport().get_visible_rect().size.y/1080.
        pivot=Vector3(follow,.53,.17)
    else:
        scale_v/=mag
    var dir=Vector3(sin(yaw)*cos(phi),sin(phi),cos(yaw)*cos(phi))
    if gui and gui.visible and span==0:
        var upright=dir.cross(Vector3(cos(yaw),0,-sin(yaw)))
        pivot-=upright*.26
        scale_v*=1.13
    camera.size=scale_v
    camera.position=pivot+dir*16.
    camera.look_at(pivot,Vector3.UP)

func lights(i):
    light_mode=i
    var ink=i==2
    var warm=i==1
    env.background_color=Color("#e7e0cc") if ink else Color("#1c282f")
    floor_mesh.visible=not ink
    env.ambient_light_energy=.16 if warm else .39
    key_light.light_energy=.17 if warm else .89
    key_light.light_color=Color("#a8c3f5") if warm else Color("#ffecd5")
    rim.light_energy=.20 if warm else .46
    fire.visible=warm
    for ob in meshes:
        ob.material_override=matte if ink else null

func pick(label,linked=false):
    if not linked:
        chain=[]
        base_x=0.
        base_angle=0.
    name_now=label
    frame_now=0
    moment=0.
    looping=0
    running=true
    player.play(label,0.)
    sample_pose()

func sample_pose():
    var info=clips[name_now]
    moment=clampf(moment,0.,info.duration)
    frame_now=clampi(roundi(moment*120.),0,info.path.size()-1)
    var pos=info.path[frame_now]
    var off=Vector3(base_x+pos[0],pos[1],pos[2])
    if name_now.contains("_Step"):
        off.x+=looping*float(info.path[-1][0])
    specimen.transform=Transform3D(Basis(Vector3.UP,base_angle+pos[3]),off)
    if not player.is_playing() or player.current_animation!=name_now:
        player.play(name_now,0.)
    player.seek(minf(player.get_animation(name_now).length,frame_now/120.),true)
    player.advance(0.)
    follow=off.x
    floor_mesh.position.x=off.x
    floor_mat.set_shader_parameter("travel",off.x)
    aim()
    ghost.visible=dots and gui.visible
    var locked=info.stance[frame_now]
    var feet=sheet[key].feet
    for i in 8:
        var n=feet.keys()[i]
        var p=feet[n].local
        var t=rig.global_transform*rig.get_bone_global_pose(rig.find_bone(n))
        markers[i].global_position=t*Vector3(p[0],p[1],p[2])+Vector3.UP*.009
        markers[i].mesh.material.albedo_color=COOL if locked[i] else CLAY
    floor_mat.set_shader_parameter("grid",1. if guides else 0.)
    floor_mat.set_shader_parameter("strength",0.)
    floor_mat.set_shader_parameter("pit",0.)
    floor_mat.set_shader_parameter("rough",0.)
    var code=name_now.get_slice("_",1)
    lane=Vector2(-1,-1)
    if key=="K04" and not (code.begins_with("Step") or code.begins_with("Brake")):
        var m=info.lanes[frame_now]
        var j=2 if base_angle>1.5 else (4 if base_angle< -1.5 else 0)
        lane=Vector2(m[j],m[j+1])
        floor_mat.set_shader_parameter("half_width",sheet[key].wall)
        floor_mat.set_shader_parameter("gauge",sheet[key].gauge)
    floor_mat.set_shader_parameter("lanes",lane)
    if code in ["Cleave","Bury"]:
        var f=frame_now/4.
        var hammer=sheet[key].hammer
        floor_mat.set_shader_parameter("target",Vector2(hammer[0],-hammer[1]))
        floor_mat.set_shader_parameter("rough",1. if code=="Bury" else 0.)
        var mark=smoothstep(4.,15.,f)*(1.-smoothstep(34.,43.,f))
        floor_mat.set_shader_parameter("strength",mark if guides else 0.)
        var pit=smoothstep(33.,35.,f)*(1.-smoothstep(94.,107.,f)) if code=="Bury" else 0.
        floor_mat.set_shader_parameter("pit",pit)
    refresh()

func _process(delta):
    if not autoplay or not running or not player:
        return
    var duration=clips[name_now].duration
    moment+=minf(delta,.08)*speed
    if moment>duration:
        if not chain.is_empty():
            advance_link()
            return
        if name_now.contains("_Step") or name_now.ends_with("Idle") or name_now.ends_with("Hold"):
            if name_now.contains("_Step"):
                looping+=1
            moment-=duration
        elif name_now.contains("Brake") or name_now.contains("Turn") or name_now.ends_with("Open") or name_now.ends_with("Close"):
            running=false
            moment=duration
        else:
            moment-=duration
    sample_pose()

func style(color,border=Color.TRANSPARENT,rad=6):
    var box=StyleBoxFlat.new()
    box.bg_color=color
    box.border_color=border
    box.set_border_width_all(1)
    box.set_corner_radius_all(rad)
    return box

func face(size,font="regular"):
    if not fonts.has(font):
        var f=SystemFont.new()
        f.font_names=PackedStringArray(["Georgia","Times New Roman"]) if font=="title" else PackedStringArray(["Segoe UI","Arial"])
        f.font_weight=600 if font=="bold" else 400
        fonts[font]=f
    var props=LabelSettings.new()
    props.font=fonts[font]
    props.font_size=size
    return props

func tag(label,x,y,w,h,size,font,color,align=HORIZONTAL_ALIGNMENT_LEFT):
    var q=Label.new()
    var settings=face(size,font)
    settings.font_color=color
    q.label_settings=settings
    q.position=Vector2(x,y)
    q.size=Vector2(w,h)
    q.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
    q.horizontal_alignment=align
    q.mouse_filter=Control.MOUSE_FILTER_IGNORE
    ui.add_child(q)
    labels[label]=q

func box(x,y,w,h):
    var panel=Panel.new()
    panel.position=Vector2(x,y)
    panel.size=Vector2(w,h)
    panel.mouse_filter=Control.MOUSE_FILTER_IGNORE
    panel.add_theme_stylebox_override("panel",style(Color("101d23e8"),Color("35494eed"),10))
    ui.add_child(panel)
    return panel

func button(id,text,x,y,w,h,fn):
    var q=Button.new()
    q.text=text
    q.position=Vector2(x,y)
    q.size=Vector2(w,h)
    q.focus_mode=Control.FOCUS_NONE
    q.add_theme_font_override("font",fonts["bold"])
    q.add_theme_font_size_override("font_size",15)
    q.add_theme_color_override("font_color",PAPER)
    q.add_theme_stylebox_override("normal",style(Color("1d3037"),Color("33484e")))
    q.add_theme_stylebox_override("hover",style(Color("33505a"),COOL))
    q.add_theme_stylebox_override("pressed",style(Color("454237"),CLAY))
    q.pressed.connect(fn)
    ui.add_child(q)
    buttons[id]=q
    return q

func build_ui():
    gui=CanvasLayer.new()
    add_child(gui)
    ui=Control.new()
    ui.size=Vector2(1440,900)
    ui.mouse_filter=Control.MOUSE_FILTER_IGNORE
    gui.add_child(ui)
    box(24,22,412,95)
    tag("series",46,31,340,26,13,"bold",COOL)
    tag("animal",44,56,303,49,35,"title",PAPER)
    tag("code",337,63,76,37,21,"title",CLAY,HORIZONTAL_ALIGNMENT_RIGHT)
    box(933,22,483,95)
    tag("state",958,35,426,35,23,"bold",PAPER)
    tag("cue",958,71,428,30,16,"regular",MUTED)
    box(24,717,1392,161)
    tag("clock",50,770,210,41,17,"bold",CLAY)
    tag("feet",1146,770,238,41,16,"regular",COOL,HORIZONTAL_ALIGNMENT_RIGHT)
    tag("help",52,823,720,36,14,"regular",MUTED)
    labels.help.text="Пробел   Пауза       ← →   Кадр       Shift   Четверть       Мышь   Вращать"
    var slider=HSlider.new()
    slider.name="Time"
    slider.position=Vector2(265,780)
    slider.size=Vector2(877,25)
    slider.step=1.
    slider.focus_mode=Control.FOCUS_NONE
    slider.value_changed.connect(func(v): seek_tick(roundi(v)))
    slider.add_theme_stylebox_override("grabber_area",style(CLAY,Color.TRANSPARENT,3))
    slider.add_theme_stylebox_override("slider",style(Color("40535a"),Color.TRANSPARENT,3))
    ui.add_child(slider)
    for i in range(10):
        var index=i
        var btn=button(str(i),"",0,733,110,35,func():pick(order[index]))
        chips.append(btn)
    button("chain","Связка",641,821,119,39,begin_link)
    button("play","Пауза",771,821,92,39,toggle)
    button("speed","½×",873,821,75,39,tempo)
    button("view","Вблизи",958,821,98,39,field)
    button("light","День",1066,821,89,39,light_next)
    button("feet","Опоры",1165,821,92,39,func():dots=not dots;sample_pose())
    button("switch","Сменить",1267,821,117,39,switch)
    resize_ui()
    get_viewport().size_changed.connect(resize_ui)

func resize_ui():
    var vp=get_viewport().get_visible_rect().size
    var f=min(vp.x/1440.,vp.y/900.)
    ui.scale=Vector2(f,f)
    ui.position=(vp-ui.size*f)*.5
    aim()

func begin_link():
    var lead="L" if name_now.ends_with("L") else "R"
    view_reset()
    if key=="K03":
        var end="Cleave" if name_now.ends_with("Cleave") else "Bury"
        pick(key+"_Step"+lead)
        chain=["Step"+lead,"Brake"+lead,end,"Idle","end"]
    else:
        yaw=0.
        elevation=.96
        pick(key+"_Close")
        chain=["Hold","Turn"+lead,"Open","Idle","end"]

func advance_link():
    var next=chain.pop_front()
    if next=="end":
        running=false
        moment=clips[name_now].duration
        sample_pose()
        return
    var last=clips[name_now].path[-1]
    base_x+=float(last[0])
    base_angle+=float(last[3])
    pick(key+"_"+next,true)

func switch():
    var keys=sheet.keys()
    if keys.size()==1:
        yaw+=PI*.5
        aim()
    else:
        choose(keys[(keys.find(key)+1)%keys.size()])

func seek_tick(j):
    running=false
    moment=clampf(j/120.,0.,clips[name_now].duration)
    sample_pose()

func toggle():
    running=not running
    if moment>=float(clips[name_now].duration)-.00001:moment=0.
    sample_pose()

func tempo():
    speed=.5 if speed==1. else (.25 if speed==.5 else 1.)
    refresh()

func field():
    span={0:16,16:32,32:0}[span]
    aim()
    refresh()

func light_next():
    lights((light_mode+1)%3)
    refresh()

func refresh():
    if not gui.visible:
        return
    var info=clips[name_now]
    var word=info.description
    for mark in info.cues:
        if float(mark[0])<=frame_now/4.:
            word=mark[1]
    labels.state.text=info.caption
    labels.cue.text=word
    if key=="K04" and lane.x>0:
        var sizes=info.lanes[frame_now]
        labels.cue.text=("Щель %.0f мм     ·     Боковая полоса %.0f см"%[sizes[6]*1000,maxf(lane.x,lane.y)*100])
        labels.cue.label_settings.font_color=COOL if maxf(lane.x,lane.y)>=.60 else MUTED
    else:
        labels.cue.label_settings.font_color=MUTED
    labels.series.text="ДОЛЯ ИСКАТЕЛЯ     /     КОСОХОДЫ"
    labels.animal.text=title
    labels.code.text=key
    labels.clock.text=("%.2f с    ·    %.2f к."%[frame_now/120.,frame_now/4.]).replace(".",",").replace("к,","к.")
    labels.feet.text="Опоры  %d / 8     ·     120 Гц"%info.stance[frame_now].count(true)
    var slider=ui.get_node("Time")
    slider.set_value_no_signal(0)
    slider.max_value=info.path.size()-1
    slider.set_value_no_signal(frame_now)
    var width=roundi(1348./order.size())
    for i in chips.size():
        var btn=chips[i]
        btn.visible=i<order.size()
        if not btn.visible:
            continue
        btn.position.x=48+i*width
        btn.size.x=width-9
        btn.text=str((i+1)%10)+"   "+clips[order[i]].title
        var active=order[i]==name_now
        btn.add_theme_color_override("font_color",CLAY if active else PAPER)
        btn.add_theme_stylebox_override("normal",style(Color("43392b"),Color("987854")) if active else style(Color("1d3037"),Color("33484e")))
    buttons.play.text="Пауза" if running else "Пуск"
    buttons.speed.text={1.:"1×",.5:"½×",.25:"¼×"}[speed]
    buttons.light.text=["День","Огонь","Силуэт"][light_mode]
    buttons.view.text="Вблизи" if span==0 else str(span)+" м"
    buttons.switch.text="Другой вид" if sheet.size()>1 else "Ракурс"
    buttons.feet.add_theme_color_override("font_color",COOL if dots else PAPER)

func _unhandled_input(e):
    if e is InputEventMouseButton:
        if e.button_index==MOUSE_BUTTON_LEFT:
            drag=e.pressed
        if e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
            span=0
            mag=clampf(mag*(1.125 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1./1.125),.61,3.8)
            aim()
            refresh()
    if e is InputEventMouseMotion and drag:
        if e.button_mask&MOUSE_BUTTON_MASK_LEFT:
            yaw-=e.relative.x*.008
            elevation=clampf(elevation+e.relative.y*.008,.035,1.52)
            aim()
        else:drag=false
    if e is InputEventKey and e.pressed:
        var k=e.keycode
        if k in [KEY_LEFT,KEY_RIGHT]:
            seek_tick(frame_now+(-1 if k==KEY_LEFT else 1)*(1 if e.shift_pressed else 4))
        elif not e.echo:
            if k>=KEY_0 and k<=KEY_9:
                var n=(k-KEY_0+9)%10
                if n<order.size():pick(order[n])
            match k:
                KEY_TAB: switch()
                KEY_P: begin_link()
                KEY_SPACE:toggle()
                KEY_R: view_reset();pick(name_now)
                KEY_HOME:seek_tick(0)
                KEY_END:seek_tick(clips[name_now].path.size()-1)
                KEY_F:light_next()
                KEY_V:tempo()
                KEY_C:field()
                KEY_Q:yaw-=PI*.5;aim()
                KEY_E:yaw+=PI*.5;aim()
                KEY_H:gui.visible=not gui.visible;sample_pose()
                KEY_G:guides=not guides;sample_pose()
                KEY_O:dots=not dots;sample_pose()
                KEY_ESCAPE:get_tree().quit()

func batch():
    var cams={}
    for job in options.jobs:
        if job.key!=key:choose(job.key)
        if name_now!=job.clip:pick(job.clip)
        gui.visible=job.ui
        guides=job.grid
        lights(int(job.light))
        span=int(job.span)
        yaw=deg_to_rad(job.yaw)
        elevation=deg_to_rad(job.elevation)
        mag=job.scale
        seek_tick(int(job.tick))
        if options.has("film"):
            for node in ui.get_children():
                if node is Control and node.position.y>700:node.visible=false
            labels.series.text="КОСОХОДЫ    /    "+str(job.rate)+"    ·    "+("%.2f"%moment).replace(".",",")+" с"
        await get_tree().process_frame
        await RenderingServer.frame_post_draw
        var xf=camera.global_transform
        cams[job.file]=[xf.origin.x,xf.origin.y,xf.origin.z,xf.basis.z.x,xf.basis.z.y,xf.basis.z.z,camera.size]
        var image=get_viewport().get_texture().get_image()
        if image.save_png(logdir.path_join(job.file))!=OK:
            push_error("Could not save frame")
            get_tree().quit(1)
            return
        shots+=1
    var file=FileAccess.open(logdir.path_join("cameras.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify(cams,"",false,true))
    file.close()
    print("SHOTS OK ",shots)
    get_tree().quit()

func press(k,shift=false):
    for down in [true,false]:
        var event=InputEventKey.new()
        event.keycode=k
        event.shift_pressed=shift
        event.pressed=down
        get_viewport().push_input(event,true)
        await get_tree().process_frame

func click_control(control,ratio=.5):
    var rect=control.get_global_rect()
    var pos=rect.position+rect.size*Vector2(ratio,.5)
    var hover=InputEventMouseMotion.new()
    hover.position=pos
    get_viewport().push_input(hover,true)
    await get_tree().process_frame
    for down in [true,false]:
        var event=InputEventMouseButton.new()
        event.button_index=MOUSE_BUTTON_LEFT
        event.pressed=down
        event.position=pos
        get_viewport().push_input(event,true)
        await get_tree().process_frame

func exercise():
    await get_tree().process_frame
    await get_tree().process_frame
    var checks=0
    var first=key
    for target in sheet:
        if key!=target:choose(target)
        assert(title==sheet[target].title)
        for i in order.size():
            await click_control(chips[i])
            assert(name_now==order[i])
            await press(KEY_END)
            assert(frame_now==clips[name_now].path.size()-1)
            await press(KEY_HOME)
            await press(KEY_RIGHT,true)
            assert(frame_now==1)
            await press(KEY_RIGHT)
            assert(frame_now==5)
            await press(KEY_LEFT)
            assert(frame_now==1)
            await click_control(ui.get_node("Time"),.5)
            assert(abs(frame_now/(clips[name_now].path.size()-1.)-.5)<.04)
            print("SEEK ",player.current_animation," assigned ",player.assigned_animation," expected ",name_now," ",player.current_animation_position," vs ",frame_now/120.)
            assert(player.current_animation==name_now and absf(player.current_animation_position-frame_now/120.)<.0001)
            await click_control(buttons.play)
            assert(running)
            await press(KEY_SPACE)
            assert(not running)
            checks+=1
        await press(KEY_C)
        assert(span==16)
        await click_control(buttons.view)
        assert(span==32)
        await press(KEY_R)
        await press(KEY_O)
        assert(ghost.visible)
        await press(KEY_O)
        await click_control(buttons.light)
        assert(light_mode==1)
        await press(KEY_F)
        assert(light_mode==2)
        await press(KEY_F)
        await press(KEY_V)
        assert(speed==.25)
        await press(KEY_V)
        await press(KEY_V)
        await press(KEY_H)
        assert(not gui.visible)
        await press(KEY_H)
        for side in ["R","L"]:
            pick(key+"_Step"+side)
            await click_control(buttons.chain)
            assert(chain.size()==5)
            while not chain.is_empty():
                seek_tick(clips[name_now].path.size()-1)
                var previous=rig.global_transform*rig.get_bone_global_pose(rig.find_bone("palm.R"))
                advance_link()
                var current=rig.global_transform*rig.get_bone_global_pose(rig.find_bone("palm.R"))
                assert(current.origin.distance_to(previous.origin)<.001)
                assert(current.basis.z.distance_to(previous.basis.z)<.001)
            if key=="K04":
                assert(absf(absf(base_angle)-PI*.5)<.0001)
                assert(maxf(lane.x,lane.y)>.60)
            else:
                assert(absf(absf(base_x)-.52*(2.+4./15.))<.0001)
        print("EXERCISED ",key," ",order.size())
    if sheet.size()>1:
        await click_control(buttons.switch)
        assert(first==key)
    print("UI OK ",checks)
    get_tree().quit()
