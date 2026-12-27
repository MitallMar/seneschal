extends SceneTree

var world = Node3D.new()
var camera = Camera3D.new()
var sun = DirectionalLight3D.new()
var rim = DirectionalLight3D.new()
var env = Environment.new()
var floor_mesh = MeshInstance3D.new()
var gauge = Node3D.new()
var disc = MeshInstance3D.new()
var gauge_test = false
var unpainted = StandardMaterial3D.new()
var film_label
var models = {}
var settings
var film = false
var caption
var bottom
var title
var chosen = 0
var move = 0
var view = 0
var held_frame = false
var running_time = 0.
var manual = false
var views = ["hero","profile","front","back","high","field","far","warm","silhouette","lane"]
var views_ru = ["Три четверти","Профиль","Спереди","Сзади","Сверху","16 м","32 м","Факел","Силуэт","Полоса разбега"]
var labels = {"Idle":"Стойка","Walk":"Шаг","TurnL":"Поворот влево","TurnR":"Поворот вправо",
              "Brace":"Упор","Drive":"Разбег","Strike":"Удар и выход","Lift":"Подхват и сброс"}

func _initialize():
    go.call_deferred()

func light():
    var sky=WorldEnvironment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("#54565b")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("#b8c2db")
    env.ambient_light_energy=0.65
    env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
    env.tonemap_exposure=.93
    sky.environment=env
    world.add_child(sky)
    world.add_child(sun)
    sun.position=Vector3(-3.2,6.4,4.6)
    sun.look_at(Vector3.ZERO,Vector3.UP)
    sun.shadow_enabled=true
    sun.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
    sun.directional_shadow_max_distance=30.
    sun.shadow_bias=.1
    sun.shadow_normal_bias=.55
    sun.light_angular_distance=0.
    world.add_child(rim)
    rim.position=Vector3(1.,2.,-4.)
    rim.look_at(Vector3.ZERO,Vector3.UP)
    rim.light_color=Color("#b9dcff")
    world.add_child(camera)
    camera.current=true
    camera.far=46.
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    camera.keep_aspect=Camera3D.KEEP_HEIGHT
    var slab=PlaneMesh.new()
    slab.size=Vector2(170,170)
    floor_mesh.mesh=slab
    floor_mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    floor_mesh.position.y=-.002
    world.add_child(floor_mesh)
    unpainted.albedo_color=Color("#b9b8b2")
    unpainted.roughness=.88
    world.add_child(gauge)
    var disk=CylinderMesh.new()
    disk.radial_segments=96
    disk.height=1.
    disk.top_radius=1.
    disk.bottom_radius=1.
    disc.mesh=disk
    disc.rotation.x=PI*.5
    var coat=ShaderMaterial.new()
    var mark=Shader.new()
    mark.code="""shader_type spatial;
    varying vec2 xy;
    void vertex(){xy=VERTEX.xz;}
    void fragment(){
      float r=length(xy);
      float seam=smoothstep(.479,.494,abs(fract(xy.x*3.1)-.5));
      float rim=step(.876,r)+1.-step(.223,r);
      vec3 board=mix(vec3(.055,.218,.243),vec3(.105,.326,.322),.5+.5*sin(xy.y*52.+sin(xy.x*7.)*3.));
      board*=1.-seam*.5;
      float strip=1.-smoothstep(.043,.056,abs(xy.y+.015));
      board=mix(board,vec3(.87,.75,.48),strip*.8);
      ALBEDO=mix(board,vec3(.78,.565,.291),rim);
      ROUGHNESS=.62;
    }"""
    coat.shader=mark
    disc.material_override=coat
    world.add_child(disc)
    for i in 7:
        var link=MeshInstance3D.new()
        var bar=CylinderMesh.new()
        bar.height=.25
        bar.top_radius=.069
        bar.bottom_radius=.069
        link.mesh=bar
        var paint=StandardMaterial3D.new()
        paint.albedo_color=Color("#e6bc81") if i%2==0 else Color("#412d20")
        link.material_override=paint
        link.position.y=i*.25+.125
        gauge.add_child(link)
    var mat=ShaderMaterial.new()
    var shader=Shader.new()
    shader.code="""shader_type spatial;
    varying vec3 pos;
    void vertex(){pos=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;}
    float hash(vec2 p){return fract(sin(dot(p,vec2(13.13,71.7)))*418.15);}
    void fragment(){
      vec2 p=pos.xz;
      vec2 d=abs(fract(p*0.5+0.5)-0.5)*2.;
      float grid=1.0-smoothstep(0.002,0.010+fwidth(p.x),min(d.x,d.y));
      float dist=length(p-vec2(0.,0.27));
      float line=1.0-smoothstep(0.002,0.008+fwidth(dist),abs(dist-2.09));
      float shade=exp(-0.057*dist*dist);
      float noise=hash(floor(p*143.))*0.008;
      vec3 tint=mix(vec3(0.23,0.265,0.285),vec3(0.426,0.446,0.436),shade);
      ALBEDO=tint+vec3(noise+grid*0.026+line*0.076);
      ROUGHNESS=0.95;
    }"""
    mat.shader=shader
    floor_mesh.material_override=mat

func load_actor(id, row):
    var actor:Node3D=load("res://"+id+".glb").instantiate()
    var pivot=Node3D.new()
    world.add_child(pivot)
    pivot.add_child(actor)
    var player:AnimationPlayer=actor.find_children("*","AnimationPlayer",true,false)[0]
    player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    for clip in player.get_animation_list():
        player.get_animation(clip).loop_mode=Animation.LOOP_NONE
    var plan=JSON.parse_string(FileAccess.get_file_as_string("res://"+row.plan))
    models[id]={"pivot":pivot,"player":player,"actor":actor,"data":plan,"active":"",
                "body":actor.find_children("*","MeshInstance3D",true,false)[0]}

func pose(id,clip,seconds):
    var item=models[id]
    var pl=item.player
    if item.active!=clip:
        pl.play(clip)
        pl.advance(0.)
        item.active=clip
    var length=pl.get_animation(clip).length
    pl.seek(clampf(seconds,0.,length),true)
    pl.advance(0.)
    var offset=Vector3.ZERO
    var yaw=0.
    if item.data.clips.has(clip):
        var route=item.data.clips[clip].root
        var f=clampf(seconds*item.data.spec.rate.measure,0.,route.size()-1.)
        var a=route[floori(f)]
        var b=route[ceili(f)]
        offset=Vector3(lerpf(a[0],b[0],f-floor(f)),0.,lerpf(a[1],b[1],f-floor(f)))
        yaw=lerpf(a[2],b[2],f-floor(f))
    item.pivot.transform=Transform3D(Basis(Vector3.UP,yaw),offset)
    return offset

func show_frame(take):
    for id in models:
        models[id].pivot.visible=false
        models[id].body.material_override=null
    if film_label:
        film_label.text=take.get("label","")
    var mode=take.view
    disc.visible=mode=="gauge"
    if disc.visible:
        var fixture=models[take.id].data.gauge
        var j=clampi(roundi(take.time*fixture.hz),0,fixture.trace.size()-1)
        var sample=fixture.trace[j]
        disc.scale=Vector3(fixture.radius,fixture.depth,fixture.radius)
        disc.position=Vector3(0.,sample[1],sample[0])
    if take.get("clay",false):
        models[take.id].body.material_override=unpainted
    gauge.visible=mode=="field" or mode=="far"
    var offset=pose(take.id,take.clip,take.time)
    models[take.id].pivot.visible=true
    var aim=Vector3(0.,.77,.27)+offset
    var dir=Vector3(3.55,2.52,4.2)
    var field=2.92
    gauge.position=offset+Vector3(-2.2,0.,1.4)
    if mode=="profile":
        dir=Vector3(6.,1.02,0.)
        field=2.35
    elif mode=="front":
        dir=Vector3(0.,1.72,6.)
        field=2.58
    elif mode=="right":
        dir=Vector3(-6.,1.02,0.)
        field=2.35
    elif mode=="bottom":
        dir=Vector3(0.,-7.,.1)
        field=4.3
    elif mode=="back":
        dir=Vector3(0.,1.7,-6.)
        field=2.54
    elif mode=="high":
        dir=Vector3(0.,7.,1.6)
        field=4.3
    elif mode=="field" or mode=="far":
        dir=Vector3(4.,6.,5.)
        field=16. if mode=="field" else 32.
    elif mode=="lane":
        aim=Vector3(0.,.76,2.25)
        dir=Vector3(7.,3.,1.)
        field=5.1
    elif mode=="face":
        aim=Vector3(0.,.79,1.08)+offset
        dir=Vector3(1.48,1.6,4.)
        field=1.88
    elif mode=="gauge":
        aim=Vector3(0.,.85,1.08)
        dir=Vector3(5.,1.62,2.24)
        field=2.88
    elif mode=="pair":
        var other=take.other
        models[other].pivot.visible=true
        var off2=pose(other,take.get("clip2",take.clip),take.get("time2",take.time))
        dir=Vector3(2.4,2.35,4.)
        aim=Vector3(0.,.8,.22)
        var span=Vector3.UP.cross(dir).normalized()*1.85
        models[take.id].pivot.position-=offset+span
        models[other].pivot.position+=span-off2
        field=4.35
    camera.size=field
    camera.position=aim+dir.normalized()*14.
    camera.look_at(aim,Vector3.UP)
    var warm=mode=="warm"
    var dark=mode=="silhouette"
    sun.light_color=Color("#ffb465") if warm else Color("#ffecd3")
    sun.light_energy=0. if dark else (.78 if warm else .47)
    rim.light_energy=0. if dark else .21
    env.ambient_light_energy=0. if dark else (.22 if warm else .55)
    env.background_color=Color("#efeee9") if dark else Color("#414a53")
    floor_mesh.visible=not dark and mode!="bottom"

func capture(path):
    film=true
    # Windows Snap or remote-session resizing must never change the comparison camera.
    var viewport=SubViewport.new()
    viewport.size=Vector2i(1280,720)
    viewport.msaa_3d=Viewport.MSAA_2X
    viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    viewport.own_world_3d=true
    root.add_child(viewport)
    world.reparent(viewport)
    camera.make_current()
    var hud=CanvasLayer.new()
    viewport.add_child(hud)
    film_label=font_label(hud,22,Color("#fff2df"))
    film_label.position=Vector2(24,16)
    var takes=JSON.parse_string(FileAccess.get_file_as_string(path))
    var count=0
    for take in takes:
        show_frame(take)
        if count==0:
            for i in 4:
                await process_frame
        await RenderingServer.frame_post_draw
        var img=viewport.get_texture().get_image()
        if img.get_size()!=viewport.size:
            push_error("Capture resolution changed")
            quit(2)
            return
        var dst=path.get_base_dir().path_join(take.file)
        var code=img.save_jpg(dst,.96) if dst.ends_with(".jpg") else img.save_png(dst)
        if code!=OK:
            quit(2)
            return
        count+=1
        await process_frame
    print("CREATURE_CAPTURE_OK ",count)
    quit()

func font_label(parent,size,color):
    var label=Label.new()
    label.add_theme_font_size_override("font_size",size)
    label.add_theme_color_override("font_color",color)
    label.add_theme_color_override("font_shadow_color",Color(0,0,0,.7))
    label.add_theme_constant_override("shadow_offset_x",1)
    label.add_theme_constant_override("shadow_offset_y",2)
    parent.add_child(label)
    return label

func controls():
    var hud=CanvasLayer.new()
    root.add_child(hud)
    title=font_label(hud,27,Color("#fff0cf"))
    title.position=Vector2(28,16)
    caption=font_label(hud,18,Color("#eeeeea"))
    caption.position=Vector2(29,55)
    bottom=font_label(hud,16,Color("#f8f6f0"))
    bottom.position=Vector2(28,675)
    bottom.text="1–3   Модель     ←  →   Движение     Tab   Камера     V   Щит     Пробел   Пауза     ,  .   Кадр     R   Повтор     Esc   Выход"
    if models.size()!=3:
        bottom.text=("1–2   Модель      " if models.size()==2 else "")+"←  →   Движение     Tab   Камера     Пробел   Пауза     ,  .   Кадр     R   Повтор     Esc   Выход"
    manual=true

func _process(dt):
    if manual:
        var id=models.keys()[chosen]
        var item=models[id]
        var clip=item.data.clips.keys()[move]
        var duration=item.data.clips[clip].duration
        if not held_frame:
            running_time=fmod(running_time+dt,duration)
        show_frame({"id":id,"clip":clip,"time":running_time,"view":"gauge" if gauge_test else views[view]})
        title.text=settings.models[id].title
        caption.text="%s   /   %s   ·   %.2f / %.2f с" % [labels.get(clip,clip),"Щит на направляющей" if gauge_test else views_ru[view],running_time,duration]
    return false

func key_event(event):
    if not manual or not event is InputEventKey or not event.pressed or event.echo:
        return
    var k=event.keycode
    if k==KEY_V and models.has("scoop") and models.scoop.data.has("gauge"):
        gauge_test=not gauge_test
        chosen=models.keys().find("scoop")
        move=models.scoop.data.clips.keys().find("Lift")
        running_time=0.
        return
    if k in [KEY_LEFT,KEY_RIGHT,KEY_TAB] or (k>=KEY_1 and k<=KEY_9):
        gauge_test=false
    if k==KEY_ESCAPE:
        quit()
    elif k>=KEY_1 and k<=KEY_9 and k-KEY_1<models.size():
        chosen=k-KEY_1
        move=0
        running_time=0.
    elif k in [KEY_LEFT,KEY_RIGHT]:
        move=posmod(move+(1 if k==KEY_RIGHT else -1),models.values()[chosen].data.clips.size())
        running_time=0.
    elif k==KEY_SPACE:
        held_frame=not held_frame
    elif k==KEY_TAB:
        view=(view+1)%views.size()
    elif k in [KEY_COMMA,KEY_PERIOD]:
        held_frame=true
        var item=models.values()[chosen].data
        running_time=clampf(running_time+(1 if k==KEY_PERIOD else -1)/float(item.spec.rate.bake),0.,item.clips.values()[move].duration)
    elif k==KEY_R:
        running_time=0.

func go():
    root.add_child(world)
    light()
    settings=JSON.parse_string(FileAccess.get_file_as_string("res://config.json"))
    for id in settings.models:
        load_actor(id,settings.models[id])
    var args=OS.get_cmdline_user_args()
    if args.size():
        await capture(args[0])
    else:
        root.window_input.connect(key_event)
        controls()
