extends Node3D
const H=preload("res://hound.gd")
const Location=preload("res://field.gd")
const CLIP="leapLeft180"
const VIEW=["Разворот","Как на снимке","Правая лапа","Левая лапа","В профиль","Сверху","Поле 16 м","Поле 32 м","Облёт"]
var cameras=[]
var actors=[]
var meters=[]
var tags=[]
var nums=[]
var ui=CanvasLayer.new()
var info=Label.new()
var help=Label.new()
var section=""
var supersample=1
var timer=0.
var paused=false
var control=true
var view=0
var orbit=0.
var tilt=0.
var zoom=1.
var pace=0.
var speed=.25
var warm=false
var alternate
var extra=false
var ang=[0.,0.]
func add_label(l,x,y,sz,c,width=0):
    l.position=Vector2(x,y)
    l.add_theme_font_size_override("font_size",sz)
    l.add_theme_color_override("font_color",Color(c))
    l.add_theme_color_override("font_shadow_color",Color("0c0e18ad"))
    l.add_theme_constant_override("shadow_offset_y",2)
    if width:
        l.size=Vector2(width,40)
        l.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
    ui.add_child(l)

func _ready():
    var base=ColorRect.new()
    base.color=Color("101720");base.size=Vector2(1920,1080)
    add_child(base);add_child(ui)
    var book=H.data()
    for i in 2:
        var pane=SubViewportContainer.new()
        pane.mouse_filter=Control.MOUSE_FILTER_IGNORE
        add_child(pane)
        var v=SubViewport.new()
        v.own_world_3d=true;v.size=Vector2i(950,888)*supersample
        v.msaa_3d=Viewport.MSAA_2X;v.render_target_update_mode=SubViewport.UPDATE_ALWAYS
        pane.add_child(v)
        pane.position=Vector2(6+i*958,113);pane.size=v.size;pane.scale=Vector2.ONE/supersample
        var site=Location.new()
        v.add_child(site);site.build();site.set_cove(true)
        var unit=H.new()
        site.add_child(unit);unit.setup("Hound" if i else "Original","",book)
        unit.contact_shade(false)
        if i==1:
            alternate=H.new()
            site.add_child(alternate);alternate.setup("Clear","",book)
            alternate.visible=false
        cameras.append(site);actors.append(unit)
        var tag=Label.new()
        var color="7eebd4" if i else "ffc485"
        add_label(tag,32+958*i,66,26,color)
        tag.text="Проба 12°" if i else "Исходный разворот"
        tags.append(tag)
        var num=Label.new()
        add_label(num,364+958*i,68,23,"ced9e7",566)
        nums.append(num)
        var meter=ColorRect.new()
        meter.color=Color(color);meter.position=Vector2(6+i*958,1005)
        ui.add_child(meter);meters.append(meter)
    var title=Label.new()
    add_label(title,30,9,33,"f7f1e7")
    title.text="Гончая    /    Прыжок на 180° влево"
    add_label(info,774,16,24,"c2cfdd",1116)
    add_label(help,30,1024,22,"c2cfdd")
    apply(0.)
    print("READY Wrist12 / ",book.clips.size())
func switch_elbow():
    var current=actors[1]
    current.visible=false
    alternate.visible=true
    actors[1]=alternate
    alternate=current
    extra=not extra
    tags[1].text="12°  +  отведение локтей" if extra else "Проба 12°"
    apply(timer)
func wrist_angle(unit,side):
    var sk=unit.skeleton
    var e=sk.get_bone_global_pose(sk.find_bone("Radius"+side)).origin
    var w=sk.get_bone_global_pose(sk.find_bone("Carpus"+side)).origin
    var p=sk.get_bone_global_pose(sk.find_bone("PawF"+side)).origin
    return rad_to_deg((w-e).angle_to(p-w))
func apply(t):
    timer=clampf(t,0.,.75)
    for act in actors:act.pose(CLIP,timer)
    var act0=actors[0]
    var yaw=rad_to_deg(H.path_sample(act0.clips[CLIP].root,timer).z)
    var focus=act0.position+Vector3(0.,.65,0.)
    var size_m=2.57
    var phi=220.
    var down=31.
    var right=act0.marker("PawFR",Vector3(.158,.061,-.438))
    var left=act0.marker("PawFL",Vector3(-.158,.061,-.438))
    if view==1:
        focus=right.lerp(left,.40)+Vector3(0,.15,0)
        size_m=1.04
    elif view==2 or view==3:
        focus=(right if view==2 else left)+Vector3(0,.133,0)
        size_m=.72
        phi=yaw+(106. if view==2 else 254.)
        down=12.
    elif view==4:
        size_m=2.49;phi=yaw+90.;down=8.
    elif view==5:
        phi=197.;down=68.;size_m=2.78
    elif view==6 or view==7:
        phi=196.;down=49. if view==6 else 54.
        size_m=16. if view==6 else 32.
    elif view==8:
        focus=right.lerp(left,.44)+Vector3(0,.165,0)
        size_m=1.01
        phi=yaw+90.;down=10.+21.*clampf(orbit/48.1,0.,1.)
    for i in 2:
        var site=cameras[i]
        site.set_light(warm)
        site.set_cove(view not in [6,7])
        site.look(focus,size_m*zoom,phi+orbit,clampf(down+tilt,3.,84.))
        var a=wrist_angle(actors[i],"R")
        var b=wrist_angle(actors[i],"L")
        ang[i]=a
        nums[i].text="Правая  %.0f°      Левая  %.0f°"%[a,b]
        meters[i].size=Vector2(950*timer/.75,4)
    info.text="%s     /     Кадр %s из 45"%[VIEW[view],("%.2f"%(timer*60.)).replace(".00","").replace(".",",")]
    help.text=section if section!="" else "1–8   Вид     S   Снимок     E   Локти     Пробел   Пауза     ← →   Кадр     V   Темп     Мышь   Поворот и масштаб     F   Свет     Esc   Выход"
func _process(delta):
    if not control or paused:return
    var next_time=timer+minf(delta,.08)*speed
    if next_time>.75:
        pace+=delta
        if pace>.48:
            pace=0.;apply(0.)
        else:apply(.75)
    else:apply(next_time)
func _input(e):
    if not control:return
    if e is InputEventKey and e.pressed:
        var k=e.physical_keycode if e.physical_keycode else e.keycode
        if k>=KEY_1 and k<=KEY_8:
            view=k-KEY_1;orbit=0.;tilt=0.;zoom=1.
        if k==KEY_S:
            view=1;timer=22.25/60.;paused=true;orbit=0.;tilt=0.;zoom=1.
        if k==KEY_V:speed=1. if speed==.25 else (.1 if speed==1. else .25)
        if k==KEY_E:switch_elbow()
        if k==KEY_F:warm=not warm
        if k==KEY_SPACE:paused=not paused
        if k in [KEY_LEFT,KEY_RIGHT]:
            paused=true
            timer+=(.25 if e.shift_pressed else 1.)*(1. if k==KEY_RIGHT else -1.)/60.
        if k==KEY_ESCAPE:get_tree().quit()
        apply(timer)
    if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
        zoom=clampf(zoom*(.92 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1./.92),.48,2.1)
        apply(timer)
    if e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
        orbit-=e.relative.x*.3;tilt+=e.relative.y*.24
        apply(timer)
