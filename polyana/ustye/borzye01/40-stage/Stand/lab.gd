extends Node3D
## The three actors keep the bind dimensions in their GLBs. Only their parents travel.
const Actor=preload("res://hound.gd")
const Location=preload("res://field.gd")
var arena
var dog
var source
var flanker
var people=[]
var mode=0
var single=0
var route
var scale_id=0
var speed=1.
var timer=0.
var paused=false
var control=true
var orbit=0.
var zoom=1.
var ui=CanvasLayer.new()
var heading=Label.new()
var help=Label.new()
var routes=[]
var starts=[]
var delays=[]
var titles=["Общий бег","Перекрытие дороги","Захват слева","Захват справа","Торможение","Смена аллюра","Выпад и падение","В одном масштабе","Отдельное движение","Общий шаг","Общая рысь","Стая настороже"]
func animal(id,chapter):
    var actor=Actor.new()
    arena.add_child(actor)
    actor.setup(id,"",Actor.data(chapter))
    actor.contact_shade(true)
    return actor
func _ready():
    arena=Location.new()
    add_child(arena)
    arena.build()
    dog=animal("T","motion")
    source=animal("M","parent")
    flanker=animal("F","flanker")
    for i in 3:
        var p=arena.stand_in("radan")
        people.append(p)
        p.position.x=[-1.22,.19,-.33][i]
        p.position.z=[-1.34,-2.62,-3.86][i]
        p.rotation.y=PI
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
    help.text="1–8   Сцены     9   Шаг     0   Рысь     B   Укус     PgUp / PgDn   Клипы     Z / X / C   Вид     F   Свет     Пробел   Пауза     ← / →   Кадр     V   Темп     H   Скрыть"
    select_mode(0)
    print("READY Borzye ",dog.triangles," · ",dog.clips.size())

func plan(actor,names,pos,delay=0.):
    for i in range(1,names.size()):
        assert(actor.clips[names[i-1]].states[1]==actor.clips[names[i]].states[0])
    routes.append(actor.route(names))
    starts.append(Actor.at(pos))
    delays.append(delay)

func select_mode(id):
    mode=id
    timer=0.
    orbit=0.
    zoom=1.
    paused=false
    routes.clear()
    starts.clear()
    delays.clear()
    var pack=id in [0,1,7,9,10,11]
    dog.visible=true
    source.visible=pack
    flanker.visible=pack
    for p in people:p.visible=id==1
    match mode:
        0:
            plan(dog,["run","run","run","run","run","run"],Vector3(0,0,9.7))
            plan(source,["run","run","run","run","run","run","run","run","run","run"],Vector3(1.94,0,10.7))
            plan(flanker,["run","run","run","run","run","run","run","run","run","run","run"],Vector3(-1.99,0,12.),-.21)
        1:
            plan(dog,["start","stop","blockLeft","watchLeft","pinLeft","releaseLeft","alert"],Vector3(0.,0.,3.957951))
            plan(source,["alert","start","run","run","run","stop","left90","prepare","strike","alert","alert"],Vector3(2.55,0,7.26))
            plan(flanker,["alert","start","run","flankRight","stop","prepare","strike","alert","alert"],Vector3(-7.93,0,4.49),.68)
        2,3:
            var turn="Left" if mode==2 else "Right"
            plan(dog,["block"+turn,"watch"+turn,"pin"+turn,"release"+turn,"alert"],Vector3.ZERO)
        4:plan(dog,["start","run","run","stop","alert"],Vector3(0,0,5.5))
        5:plan(dog,["walkIn","walk","walkTrot","trot","trotRun","run","runTrot","trot","trotWalk","walk","walkOut"],Vector3(0,0,11.))
        6:plan(dog,["prepare","strike","hit","fall"],Vector3(0,0,.8))
        7:
            plan(dog,["alert","alert"],Vector3(0,0,0))
            plan(source,["alert","alert","alert"],Vector3(1.94,0,-.2))
            plan(flanker,["alert","alert","alert"],Vector3(-1.99,0,.14),-.45)
        9,10:
            var gait="walk" if id==9 else "trot"
            var first=[];var second=[]
            for j in 6:first.append(gait)
            for j in 10:second.append(gait)
            var half=4.4 if id==9 else 6.7
            plan(dog,first,Vector3(0.,0.,half-.31))
            plan(source,second,Vector3(2.07,0.,half+.19),-.08)
            plan(flanker,second,Vector3(-2.10,0.,half+.56),-.29)
        11:
            plan(dog,["alert","bite","alert","bite"],Vector3.ZERO)
            plan(source,["alert","bite","alert","bite","alert"],Vector3(1.94,0.,0.),.65)
            plan(flanker,["alert","bite","alert","bite","alert"],Vector3(-1.99,0.,.08),.34)
        _:plan(dog,[dog.clips.keys()[single]],Vector3.ZERO)
    route=routes[0]
    apply(0.)

func apply(t):
    timer=clampf(t,0.,route.length)
    for i in routes.size():
        var actor=[dog,source,flanker][i]
        actor.sample(routes[i],clampf(timer-delays[i],0.,routes[i].length),starts[i])
    var close=scale_id==0
    var aim=dog.position+Vector3(0.,.77,0.)
    var size_m=3.66
    var yaw=222.
    var pitch=32.
    if mode in [0,7,9,10,11]:
        aim=(source.position+flanker.position+dog.position)/3.+Vector3(0.,.6,0.)
        size_m=4.33
        yaw=198.
        pitch=30.
    elif mode==1:
        aim=Vector3(-1.,.51,1.91-3.61*smoothstep(2.15,5.1,timer))
        yaw=185.
        size_m=13.5-6.1*smoothstep(2.3,5.8,timer)
        pitch=52.
    elif mode==2 or mode==3:
        yaw=247. if mode==2 else 113.
        aim+=Vector3(-.12 if mode==2 else .12,0.,-.04)
    elif mode==4 or mode==5:
        yaw=259.
        pitch=16.
    elif mode==6:
        aim.y-=.43*smoothstep(2.73,3.55,timer)
    if not close:
        size_m=16. if scale_id==1 else 32.
        pitch=49. if scale_id==1 else 54.
        yaw=192.
    arena.set_cove(close and mode not in [0,1,10])
    arena.look(aim,size_m*zoom,yaw+orbit,pitch)
    heading.text="    БОРЗЫЕ     /     %s      ·      Матёрая     %s     %d      ·      %.2f×    "%[titles[mode],dog.phase,roundi(dog.local_sec*60.),speed]

func _process(delta):
    if control and not paused:apply(fposmod(timer+minf(delta,.08)*speed,route.length))

func _input(e):
    if not control:return
    if e is InputEventKey and e.pressed:
        var k=e.physical_keycode if e.physical_keycode else e.keycode
        if k>=KEY_1 and k<=KEY_8:select_mode(k-KEY_1)
        if k==KEY_9:select_mode(9)
        if k==KEY_0:select_mode(10)
        if k==KEY_B:select_mode(11)
        if k in [KEY_Z,KEY_X,KEY_C]:
            scale_id=[KEY_Z,KEY_X,KEY_C].find(k)
            zoom=1.;orbit=0.
        if k==KEY_F:arena.set_light(not arena.warm)
        if k==KEY_V:speed=1. if speed<.9 and speed>.3 else (.25 if speed>.9 else .55)
        if k==KEY_H:ui.visible=not ui.visible
        if k in [KEY_PAGEUP,KEY_PAGEDOWN]:
            single=posmod(single+(1 if k==KEY_PAGEDOWN else -1),dog.clips.size())
            select_mode(8)
        if k==KEY_R:timer=0.
        if k==KEY_SPACE:paused=not paused
        if k in [KEY_RIGHT,KEY_LEFT]:
            paused=true
            timer+=1./60. if k==KEY_RIGHT else -1./60.
        if k==KEY_ESCAPE:get_tree().quit()
        apply(clampf(timer,0.,route.length))
    if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
        zoom=clampf(zoom*(.92 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1./.92),.48,2.)
        apply(clampf(timer,0.,route.length))
    if e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
        orbit-=e.relative.x*.3
        apply(clampf(timer,0.,route.length))
