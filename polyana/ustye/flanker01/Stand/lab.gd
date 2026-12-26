extends Node3D
## Flanker study. Only the parent follows the exported path. Manual playback is deterministic.
const Actor=preload("res://hound.gd")
const Location=preload("res://field.gd")
var arena
var dog
var source
var route
var companions=[]
var start=Transform3D.IDENTITY
var mode=0
var scale_id=0
var speed=.55
var timer=0.
var paused=false
var control=true
var rotate_view=false
var orbit=0.
var zoom=1.
var ui=CanvasLayer.new()
var heading=Label.new()
var help=Label.new()
var titles=["Обход слева","Обход справа","Две борзые","Шаг и рысь","Поворот и выпад"]
var trace
var marker_on=true

func _ready():
    arena=Location.new()
    add_child(arena)
    arena.build()
    dog=Actor.new()
    arena.add_child(dog)
    dog.setup("F","",Actor.data())
    dog.contact_shade(true)
    source=Actor.new()
    arena.add_child(source)
    source.setup("M","",Actor.data("parent"))
    source.contact_shade(true)
    for i in 3:
        var p=arena.stand_in("radan")
        companions.append(p)
    trace=MeshInstance3D.new()
    arena.add_child(trace)
    trace.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(ui)
    for lbl in [heading,help]:
        ui.add_child(lbl)
        lbl.add_theme_font_size_override("font_size",27 if lbl==heading else 22)
        lbl.add_theme_color_override("font_color",Color("f7ce8c" if lbl==heading else "e5e9e9"))
        var bg=StyleBoxFlat.new()
        bg.bg_color=Color("11181fdf")
        bg.set_content_margin_all(15)
        bg.set_corner_radius_all(8)
        lbl.add_theme_stylebox_override("normal",bg)
    heading.position=Vector2(34,30)
    help.position=Vector2(34,994)
    help.text="1–2   Обход     3   Сравнение     4   Аллюры     5   Выпад      Z / X / C   Камера      ЛКМ   Обзор      F   Свет      Пробел   Пауза      ← / →   Кадр      V   Темп      H   Скрыть"
    select_mode(0)
    print("READY Flanker ",dog.triangles," · ",dog.clips.size())

func select_mode(id):
    mode=id
    var names=[["alert","start","flankLeft","run","stop","prepare","strike","alert"],
               ["alert","start","flankRight","run","stop","prepare","strike","alert"],
               ["run","run","run"],["walkIn","walk","walkTrot","trot","trotRun","run","runTrot","trot","trotWalk","walk","walkOut"],
               ["alert","left90","prepare","miss","right90","hit","alert"]][id]
    route=dog.route(names)
    start=Actor.at(-route.end.origin*.5)
    source.visible=mode==2
    timer=0.
    orbit=0.
    zoom=1.
    paused=false
    if mode<2:draw_trace()
    apply(0.)

func draw_trace():
    var mesh=ImmediateMesh.new()
    var mat=StandardMaterial3D.new()
    mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    mat.albedo_color=Color("f4b062")
    mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
    mat.albedo_color.a=.77
    mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES,mat)
    for seg in route.start:
        if seg[0] not in ["start","run","flankLeft","flankRight","stop"]:continue
        var rows=dog.clips[seg[0]].root
        for i in range(0,rows.size()-2,4):
            var a=start*seg[2]*Vector3(rows[i][1],.008,rows[i][2])
            var b=start*seg[2]*Vector3(rows[i+2][1],.008,rows[i+2][2])
            var r=(b-a).cross(Vector3.UP).normalized()*.022
            for v in [a-r,a+r,b-r,b-r,a+r,b+r]:mesh.surface_add_vertex(v)
    mesh.surface_end()
    mat.cull_mode=BaseMaterial3D.CULL_DISABLED
    trace.mesh=mesh
    var at=start*route.end
    for i in 3:
        var loc=at*Vector3((i-1)*1.24,.0,-1.82-abs(i-1)*1.38)
        companions[i].position.x=loc.x
        companions[i].position.z=loc.z
        companions[i].rotation.y=PI+at.basis.get_euler().y

func apply(t):
    timer=clampf(t,0.,route.length)
    var close=scale_id==0
    var compare=mode==2
    if compare:
        var tick=fposmod(timer,dog.clips.run.duration)
        source.pose("run",tick,Actor.at(Vector3(1.47,0,0)),false)
        dog.pose("run",tick,Actor.at(Vector3(-1.47,0,0)),false)
    else:dog.sample(route,timer,start)
    arena.set_cove(close and mode in [2,4])
    trace.visible=marker_on and not close and mode<2
    for p in companions:p.visible=not close and mode<2
    var aim=Vector3(0,.5,0.)
    var yaw=219.
    var pitch=32.
    var size_m=2.84
    if close:
        if compare:
            size_m=4.04
            yaw=211.
        else:
            aim=dog.position+Vector3(0.,.49,.03)
            if mode<2:
                var a=smoothstep(2.55,4.23,timer)
                yaw=232.+a*76. if mode==0 else 214.-a*76.
                pitch=30.+10.*sin(PI*a)
            elif mode==3:yaw=266.;pitch=14.
    else:
        size_m=16. if scale_id==1 else 32.
        pitch=49. if scale_id==1 else 54.
        yaw=196. if mode==0 else 164.
        if mode<2:aim+=Vector3(1.13 if mode==1 else -1.13,0,0)
    arena.look(aim,size_m*zoom,yaw+orbit,pitch)
    var msg="Слева Гончая, справа Обходчица" if compare else titles[mode]
    heading.text="    ОБХОДЧИЦА     /     M2-2        ·        %s       ·       %s      %d       ·       %.2f×    "%[msg,dog.phase,roundi(dog.local_sec*60.),speed]

func _process(delta):
    if control and not paused:apply(fposmod(timer+minf(delta,.08)*speed,route.length))

func _input(e):
    if not control:return
    if e is InputEventKey and e.pressed:
        var k=e.physical_keycode if e.physical_keycode else e.keycode
        if k>=KEY_1 and k<=KEY_5:select_mode(k-KEY_1)
        if k in [KEY_Z,KEY_X,KEY_C]:
            scale_id=[KEY_Z,KEY_X,KEY_C].find(k)
            zoom=1.;orbit=0.
        if k==KEY_F:arena.set_light(not arena.warm)
        if k==KEY_V:speed=1. if speed<.9 and speed>.3 else (.25 if speed>.9 else .55)
        if k==KEY_H:ui.visible=not ui.visible
        if k==KEY_P:marker_on=not marker_on
        if k==KEY_R:timer=0.
        if k==KEY_SPACE:paused=not paused
        if k in [KEY_RIGHT,KEY_LEFT]:
            paused=true
            timer+=1./60. if k==KEY_RIGHT else -1./60.
        if k==KEY_ESCAPE:get_tree().quit()
        apply(timer)
    if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
        zoom=clampf(zoom*(.92 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1./.92),.48,2.)
        apply(timer)
    if e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
        orbit-=e.relative.x*.3
        apply(timer)
