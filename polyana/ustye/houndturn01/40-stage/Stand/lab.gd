extends Node3D
const H=preload("res://hound.gd")
const Location=preload("res://field.gd")
const Compass=preload("res://markers.gd")
const Ball=preload("res://target.gd")
const ANGLES=[45,90,180,360]
var cameras=[]
var actors=[]
var arrows=[]
var views=[]
var routes=[]
var pads=[]
var clock=[]
var captions=[]
var meters=[]
var ui=CanvasLayer.new()
var heading=Label.new()
var details=Label.new()
var help=Label.new()
var base=ColorRect.new()
var target
var data
var mode=2
var solo=false
var direction=1
var timer=0.
var total=0.
var pace=0.
var speed=1.
var paused=false
var control=true
var labels=true
var hot=false
var orbit=0.
var zoom=1.
var view=0
var supersample=1
var caption=""
var instructions="1   45°       2   90°       3   180°       4   360°       5   Промах       Tab   Крупно       R   Сторона       V   Темп       X   Вид       G   Дуга       Пробел   Пауза       ← / →   Кадр       H   Скрыть"
func label(l,x,y,sz,c):
    l.position=Vector2(x,y)
    l.add_theme_font_size_override("font_size",sz)
    l.add_theme_color_override("font_color",Color(c))
    l.add_theme_color_override("font_shadow_color",Color("0c0e18ad"))
    l.add_theme_constant_override("shadow_offset_y",2)
    ui.add_child(l)
func _ready():
    data=JSON.parse_string(FileAccess.get_file_as_string("res://Hound/sequence.json"))
    base.color=Color("11171f");base.size=Vector2(1920,1080)
    add_child(base);add_child(ui)
    var book=H.data()
    for i in 2:
        var pane=SubViewportContainer.new()
        pane.mouse_filter=Control.MOUSE_FILTER_IGNORE
        add_child(pane)
        var v=SubViewport.new()
        v.own_world_3d=true;v.size=Vector2i(956,889)*supersample
        v.msaa_3d=Viewport.MSAA_2X;v.render_target_update_mode=SubViewport.UPDATE_ALWAYS
        pane.add_child(v)
        var site=Location.new()
        v.add_child(site);site.build();site.set_cove(true)
        var unit=H.new()
        site.add_child(unit);unit.setup("M","",book)
        unit.contact_shade(false)
        var arc=Compass.new();site.add_child(arc)
        if i==1:
            target=Ball.new();site.add_child(target);target.init(data)
        cameras.append(site);actors.append(unit);arrows.append(arc);views.append(pane)
        var name_label=Label.new()
        label(name_label,32+960*i,72,25,"ffd18d" if i else "d3dfe9")
        captions.append(name_label)
        var counter=Label.new()
        label(counter,650+960*i,74,22,"96dfcc")
        counter.size=Vector2(280,34);counter.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
        clock.append(counter)
        var meter=ColorRect.new();meter.color=Color("ebbb72" if i else "90abbc")
        meter.position=Vector2(6+i*958,1005);ui.add_child(meter);meters.append(meter)
    label(heading,30,11,33,"f7f1e7")
    label(details,757,17,25,"f5cd92")
    details.size=Vector2(1130,40);details.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
    label(help,26,1026,21,"b9c9d9")
    help.text=instructions
    select(mode)
    print("READY Hound turns · ",book.clips.size())
func setup_panels():
    var single=solo or mode==4
    for i in 2:
        var on=not single or i==1
        var pane=views[i];pane.visible=on
        var v=pane.get_child(0)
        v.render_target_update_mode=SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
        var wh=Vector2i(1908 if single else 950,888)
        v.size=wh*supersample
        pane.size=v.size;pane.scale=Vector2.ONE/supersample
        pane.position=Vector2(6+(0 if single else i*958),113)
        captions[i].visible=on;clock[i].visible=on;meters[i].visible=on
        captions[i].position.x=pane.position.x+22
        clock[i].position.x=pane.position.x+wh.x-306
        meters[i].position.x=pane.position.x
func select(id):
    mode=id
    timer=0.;orbit=0.;zoom=1.;pace=0.
    routes=[];pads=[]
    target.visible=mode==4
    var names=[[],[]]
    if mode==4:
        names[1]=data.phases
        names[0]=["alert"]
    else:
        var signword="Left" if direction==1 else "Right"
        var angle=ANGLES[mode]
        names[0]=[signword.to_lower()+str(angle)] if angle!=360 else [signword.to_lower()+"180",signword.to_lower()+"180"]
        names[1]=["leap"+signword+str(angle)]
        if mode==0:
            names[0]=["stepLeft45" if direction==1 else "stepRight45"]
            names[1]=["stepRight45" if direction==1 else "stepLeft45"]
    for i in 2:
        var actor=actors[i]
        for j in range(1,names[i].size()):
            assert(actor.clips[names[i][j-1]].states[1]==actor.clips[names[i][j]].states[0])
        var route=actor.route(names[i])
        routes.append(route)
        pads.append(H.at(Vector3.ZERO))
        cameras[i].set_light(hot)
    total=routes[1].length if solo or mode==4 else maxf(routes[0].length,routes[1].length)
    setup_panels()
    apply(0.)
func label_phase(act,t):
    if t>=act.duration-.0001:return "Готова"
    if not act.events.size() or act.events[0].name!="takeoff":return "Шаг"
    var message="Подсед"
    for ev in act.events:
        if t>=ev.t-.00001:
            message={"takeoff":"В воздухе","apex":"В воздухе","touch":"Посадка","planted":"Упор","ready":"Готова"}[ev.name]
    return message
func act_phase(t):
    if t<data.start[1]:return "Прицеливание"
    if t<data.miss:return "Выпад"
    if t<data.start[2]:return "Промах"
    if t<data.start[3]:return "Разворот 180°"
    if t<data.start[4]:return "Новый прицел"
    if t<data.contact-.00001:return "Повторная атака"
    if t<data.contact+.41:return "Касание"
    return "Выход"
func number(v):return ("%.2f"%v).replace(".",",")
func apply(t):
    timer=clampf(t,0.,total)
    var turn=mode!=4
    var angle=ANGLES[mode] if turn else 180
    var side="влево" if direction==1 else "вправо"
    var large=mode==4 or solo
    heading.text=("ГОНЧАЯ     /     "+(str(angle)+"°" if turn else "Повторная атака"))
    details.text=(caption if caption!="" else ("Разворот "+side if turn else "Одна подвижная мишень"))+"       ·       "+number(speed)+"×"
    for i in 2:
        if not views[i].visible:continue
        var act=actors[i];var place=cameras[i];var route=routes[i]
        var now=minf(timer,route.length)
        act.sample(route,now,pads[i])
        var s=-direction if mode==0 and i==1 else direction
        var heading_angle=H.path_sample(act.clips[act.phase].root,act.local_sec).z
        if mode==3 and i==0 and now>=route.start[1][1]:heading_angle+=s*PI
        arrows[i].visible=labels and turn
        if turn:
            arrows[i].position=act.position
            arrows[i].show_angle(heading_angle,s*deg_to_rad(angle))
        act.contact_shade(false)
        var ratio=now/route.length
        meters[i].size=Vector2((1908 if large else 950)*ratio,5)
        var text=""
        var action="Готова" if now>=route.length-.0001 else "Шаг"
        if turn:
            if mode==0:
                text="Доворот на лапах "+("влево" if s==1 else "вправо")
            elif i==0:
                text="Переступание" if mode!=3 else "Переступание  ·  2 × 180°"
            else:
                text="Прыжок с разворотом"
                action=label_phase(act.clips[act.phase],now)
            captions[i].text=text+"     /     "+number(route.length)+" с"
            clock[i].text=action+"     "+number(now)
        else:
            target.sample(now)
            captions[i].text=act_phase(now)
            clock[i].text=number(now)+"   /   "+number(route.length)+" с"
        var yaw=[220.,184.,263.,194.][view]
        var pitch=[31.,72.,13.,52.][view]
        var size_m=3.10 if not large else 2.45
        var focus=Vector3(0.,.61,-.12)
        if turn:
            if solo:
                focus=act.position+Vector3(0.,.68,0.)
                size_m=[2.45,3.05,2.38,2.9][view]
            elif view==1:
                size_m=3.67
            if view==2:focus.y=.73
        else:
            focus=Vector3(-.38,.55,-.52)
            yaw=[265.,269.,252.,196.][view]
            pitch=[40.,77.,22.,49.][view]
            size_m=[3.17,3.54,2.96,16.][view]
            if view==2:
                focus=act.position.lerp(target.ball.position,.26)+Vector3(0.,.64,0.)
                size_m=2.28
        place.set_cove(view!=3)
        place.look(focus,size_m*zoom,yaw+orbit,pitch)
func _process(delta):
    if not control or paused:return
    var t=timer+minf(delta,.08)*speed
    if t>total:
        pace+=delta
        if pace>.68:
            pace=0.;apply(0.)
        else:apply(total)
    else:
        pace=0.;apply(t)
func _input(e):
    if not control:return
    if e is InputEventKey and e.pressed:
        var k=e.physical_keycode if e.physical_keycode else e.keycode
        if k>=KEY_1 and k<=KEY_5:
            view=0;solo=false;paused=false;select(k-KEY_1)
        if k==KEY_TAB and mode not in [0,4]:solo=not solo;select(mode)
        if k==KEY_R and mode!=4:direction*=-1;select(mode)
        if k==KEY_X:view=(view+1)%4;orbit=0.;zoom=1.
        if k==KEY_V:speed=.4 if speed==1. else (.2 if speed==.4 else 1.)
        if k==KEY_F:
            hot=not hot
            for site in cameras:site.set_light(hot)
        if k==KEY_G:labels=not labels
        if k==KEY_H:ui.visible=not ui.visible
        if k==KEY_SPACE:paused=not paused
        if k in [KEY_LEFT,KEY_RIGHT]:
            paused=true
            timer+=1./60. if k==KEY_RIGHT else -1./60.
        if k==KEY_ESCAPE:get_tree().quit()
        apply(timer)
    if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
        zoom=clampf(zoom*(.92 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1./.92),.54,2.5)
        apply(timer)
    if e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
        orbit-=e.relative.x*.3
        apply(timer)
