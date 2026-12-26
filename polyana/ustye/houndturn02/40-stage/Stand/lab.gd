extends Node3D
const H=preload("res://hound.gd")
const Location=preload("res://field.gd")
var cases=[]
var selected=0
var clip_name=""
var length_sec=1.
var chosen="R"
var sample=0
var title=Label.new()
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

    add_label(title,30,9,33,"f7f1e7")
    add_label(info,774,16,24,"c2cfdd",1116)
    add_label(help,30,1024,21,"c2cfdd")
    cases=JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
    choose(0)
    print("READY HoundTurn02 ",cases.size())
func choose(n,freeze=false,pick=0):
    selected=wrapi(n,0,cases.size())
    var d=cases[selected]
    sample=pick%d.samples.size()
    chosen=d.samples[sample][1]
    clip_name=d.id
    length_sec=actors[0].clips[clip_name].duration
    orbit=0.;tilt=0.;zoom=1.;pace=0.
    title.text="Гончая    /    "+d.title
    tags[0].text="Оригинал" if selected<6 else "Вся фигура"
    tags[1].text="12° и отведение локтей" if selected<6 else ("Правая лапа" if chosen=="R" else "Левая лапа")
    view=0
    paused=freeze
    apply(d.samples[sample][0]/60. if freeze else 0.)
func angle_pair(unit,side):
    var sk=unit.skeleton
    var e=sk.get_bone_global_pose(sk.find_bone("Radius"+side)).origin
    var w=sk.get_bone_global_pose(sk.find_bone("Carpus"+side)).origin
    var p=sk.get_bone_global_pose(sk.find_bone("PawF"+side)).origin
    var tip=unit.to_local(unit.marker("PawF"+side,Vector3(.158 if side=="R" else -.158,.024,-.538)))
    return Vector2(rad_to_deg((w-e).angle_to(p-w)),rad_to_deg((p-w).angle_to(tip-p)))
func apply(t):
    timer=clampf(t,0.,length_sec)
    for act in actors:act.pose(clip_name,timer)
    var a=actors[0]
    var yaw=rad_to_deg(H.path_sample(a.clips[clip_name].root,timer).z)
    var sign_yaw=1. if selected%2==0 else -1.
    var scene_angle=[165.,220.,309.][int(selected/2)]*sign_yaw if selected<6 else yaw+(118. if chosen=="R" else 242.)
    var right=a.marker("PawFR",Vector3(.158,.061,-.438))
    var left=a.marker("PawFL",Vector3(-.158,.061,-.438))
    for i in 2:
        var focus=a.position+Vector3(0.,.65,0.)
        var size_m=2.65
        var phi=scene_angle
        var down=31.
        if selected>=6:
            size_m=2.92
            focus.y=.55
            if i:
                focus=(right if chosen=="R" else left)+Vector3(0,.098,0)
                size_m=.66
                phi=yaw+(106. if chosen=="R" else 254.)
                down=10.
                if clip_name=='fall' and timer>.36:
                    focus=(right if chosen=='R' else left)+Vector3(0,.01,0.)
                    phi=274.;down=49.
        elif view==1:
            focus=(right+left)*.5+Vector3(0,.145,0)
            size_m=1.02
            phi=yaw+sign_yaw*133.
            down=27.
        elif view==2 or view==3:
            focus=(right if view==2 else left)+Vector3(0,.133,0)
            size_m=.73
            phi=yaw+(106. if view==2 else 254.)
            down=12.
        elif view==4:
            size_m=2.54;phi=yaw+90.*sign_yaw;down=8.
        elif view==5:
            phi=197.;down=68.;size_m=2.78
        elif view==6 or view==7:
            phi=196.;down=49. if view==6 else 54.
            size_m=16. if view==6 else 32.
        var site=cameras[i]
        site.set_light(warm)
        site.set_cove(view not in [6,7])
        site.look(focus,size_m*zoom,phi+orbit,clampf(down+tilt,3.,84.))
        var ang_r=angle_pair(actors[i],"R")
        var ang_l=angle_pair(actors[i],"L")
        ang[i]=ang_r.x
        if selected<6:
            nums[i].text="Правая  %.0f°      Левая  %.0f°"%[ang_r.x,ang_l.x]
        elif i==0:nums[i].text="Без изменений      /      "+clip_name
        else:
            var q=ang_r if chosen=="R" else ang_l
            nums[i].text="Запястье  %.0f°      У пальцев  %.0f°"%[q.x,q.y]
        meters[i].size=Vector2(950*timer/length_sec,4)
    var mode=["Разворот","Передние лапы","Правая лапа","Левая лапа","В профиль","Сверху","Поле 16 м","Поле 32 м"][view] if selected<6 else "Проверка движения"
    info.text="%s     /     Кадр %s из %d"%[mode,("%.2f"%(timer*60.)).replace(".00","").replace(".",","),roundi(length_sec*60.)]
    help.text=section if section!="" else "1–3   Угол     R   Сторона     X   Вид     S   Стоп-кадр     Tab   Проверка     PgUp / PgDn   Клип     Пробел   Пауза     ← →   Кадр     V   Темп     Esc   Выход"
func _process(delta):
    if not control or paused:return
    var next_time=timer+minf(delta,.08)*speed
    if next_time>length_sec:
        pace+=delta
        if pace>.48:
            pace=0.;apply(0.)
        else:apply(length_sec)
    else:apply(next_time)
func _input(e):
    if not control:return
    if e is InputEventKey and e.pressed:
        var k=e.physical_keycode if e.physical_keycode else e.keycode
        if k>=KEY_1 and k<=KEY_3:choose((k-KEY_1)*2+(selected%2 if selected<6 else 0))
        if k==KEY_TAB:choose(6 if selected<6 else 0,true)
        if k==KEY_PAGEUP or k==KEY_PAGEDOWN:choose(selected+(-1 if k==KEY_PAGEUP else 1),true)
        if k==KEY_R:
            if selected<6:choose(selected+(-1 if selected%2 else 1))
            else:
                chosen="L" if chosen=="R" else "R"
                tags[1].text="Правая лапа" if chosen=="R" else "Левая лапа"
        if k==KEY_X:
            if selected<6:
                view=(view+1)%8;orbit=0.;tilt=0.;zoom=1.
            else:choose(selected,true,sample+1)
        if k==KEY_S:
            paused=true;timer=cases[selected].samples[sample][0]/60.
            if selected<6:view=1
            orbit=0.;tilt=0.;zoom=1.
        if k==KEY_V:speed=1. if speed==.25 else (.1 if speed==1. else .25)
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
