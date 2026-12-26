extends Node
const H=preload("res://hound.gd")
const Location=preload("res://field.gd")
const IDS=["O","C","X"]
const NAMES=["0     Оригинал","В     Чистый гибрид","В+     Новая смесь"]
const SHOTS=[
    ["Общий вид","Оплечья",["alert","alert","alert"],4.6,.84,.05],
    ["Шаг и рысь","Оплечья",["walkIn","walk","walkTrot","trot","trot","trotWalk","walk","walkOut"],5.4,.85,.39],
    ["Хватка","Морда и шея",["alert","bite","alert","bite","alert"],4.4,.55,1.05],
    ["Бег","Плечо на опоре",["start","run","run","run","run","run","run","run","stop"],4.8,.82,.59],
    ["Поворот и выпад","Морда",["left90","prepare","strike","right90","prepare","miss","alert"],5.6,.85,.06],
    ["На тропе","Верхний ракурс",["start","run","run","run","run","run","run","stop","alert"],4.4,1.,.15],
    ["Стойка","Граница рога и шкуры",["alert","alert","alert"],4.,.6,.03]]
var supersample=1
var control=true
var paused=false
var timer=0.
var mode=0
var pace=1.
var warm=false
var orbit=0.
var zoom=1.
var auto_next=true
var actors=[]
var sites=[]
var panes=[]
var route
var ui=CanvasLayer.new()
var title=Label.new()
var right=Label.new()
var help=Label.new()
var bar=ColorRect.new()
func label(lbl,x,y,px,color):
    lbl.position=Vector2(x,y)
    lbl.add_theme_font_size_override("font_size",px)
    lbl.add_theme_color_override("font_color",Color(color))
    ui.add_child(lbl)
func _ready():
    var fill=ColorRect.new()
    fill.color=Color("11151b");fill.size=Vector2(1920,1080)
    add_child(fill)
    var book=H.data()
    for i in 6:
        var pane=SubViewportContainer.new()
        pane.mouse_filter=Control.MOUSE_FILTER_IGNORE
        pane.position=Vector2(6+(i%3)*638,110 if i<3 else 670)
        add_child(pane)
        var v=SubViewport.new()
        v.own_world_3d=true
        v.size=Vector2i(632,554 if i<3 else 350)*supersample
        v.msaa_3d=Viewport.MSAA_2X
        v.render_target_update_mode=SubViewport.UPDATE_ALWAYS
        pane.add_child(v)
        pane.size=v.size;pane.scale=Vector2.ONE/supersample
        var place=Location.new()
        v.add_child(place)
        place.build()
        var actor=H.new()
        place.add_child(actor)
        actor.setup(IDS[i%3],"",book)
        actor.contact_shade(i<3)
        assert(actor.triangles==26792 and actor.clips.size()==25)
        actors.append(actor);sites.append(place);panes.append(pane)
    add_child(ui)
    label(title,24,12,25,"ffd293")
    label(right,804,14,22,"c8d3df")
    right.size=Vector2(1090,33)
    right.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
    for i in 3:
        var card=Label.new()
        card.text=NAMES[i]
        label(card,6+638*i,60,27,"ffd293" if i==2 else "eef2f5")
        card.size=Vector2(632,42)
        card.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    label(help,26,1032,21,"d7dfe7")
    help.text="1–7   сцена      Пробел   пауза      ← / →   кадр      F   свет      V   темп      ЛКМ   поворот      Колесо   деталь      R   сброс      Tab   повтор сцены      Esc   выход"
    ui.add_child(bar)
    bar.color=Color("deb681");bar.position=Vector2(0,1074)
    select(0)
    print("READY Hound Mix · 0 / В / В+")
func select(id):
    mode=id
    pace=SHOTS[id][4]
    warm=id==4 or id==6
    orbit=0.;zoom=1.
    route=actors[0].route(SHOTS[id][2])
    for place in sites:place.set_light(warm)
    apply(0.)
func apply(sec):
    var shot=SHOTS[mode]
    timer=clampf(sec,0.,shot[3])
    var t=timer*pace+shot[5]
    var f=timer/shot[3]
    if t>route.length:t=fposmod(t,route.length)
    var base=H.at(-route.end.origin*.5)
    for animal in actors:animal.sample(route,t,base)
    var dog=actors[0]
    var yaw=222.+f*26.
    var pitch=32.-f*9.
    var span=2.18
    var centre=dog.position+Vector3(0.,.54,0.)
    var close=dog.marker("Chest",Vector3(-.12,.91,-.326))
    var az=239.+f*18.
    var tilt=27.
    var mag=.794
    match mode:
        1:
            yaw=261.;pitch=14.;span=2.47
            az=248.;tilt=19.;mag=.822
        2:
            yaw=215.+f*17.;pitch=25.;span=2.16
            close=dog.marker("Head",Vector3(-.034,.747,-.802))
            az=215.+f*38.;tilt=13.;mag=.57
        3:
            yaw=234.+f*28.;pitch=14.;span=2.83
            az=252.;tilt=21.;mag=1.02
        4:
            yaw=206.;pitch=34.;span=2.63
            close=dog.marker("Head",Vector3(-.022,.731,-.8))
            az=rad_to_deg(dog.rotation.y)+229.;tilt=17.;mag=.694
        5:
            yaw=202.-f*36.;pitch=40.;span=2.77
            az=222.;tilt=56.;mag=1.77
            close=dog.position+Vector3(0.,.72,-.16)
        6:
            yaw=207.+f*19.;pitch=38.;span=2.2
            az=231.+f*21.;tilt=39.;mag=.79
    for i in 6:
        var site=sites[i]
        site.set_cove(mode!=5 or i>=3)
        if i<3:site.look(centre,span,yaw+orbit,pitch)
        else:site.look(close,mag*zoom,az+orbit,tilt)
    title.text="ГОНЧАЯ     /     "+shot[0]
    var light="тёплый свет" if warm else "дневной свет"
    right.text=("Крупно   ·   "+shot[1]+"         /         "+light+"        /        %.2f×"%pace).replace(".",",")
    bar.size=Vector2(1920*f,6.)
func _process(delta):
    if not control or paused:return
    var t=timer+minf(delta,.08)
    if t>=SHOTS[mode][3]:
        if auto_next:select((mode+1)%SHOTS.size())
        else:apply(0.)
    else:apply(t)
func _input(e):
    if not control:return
    if e is InputEventKey and e.pressed:
        var k=e.physical_keycode if e.physical_keycode else e.keycode
        if k>=KEY_1 and k<=KEY_7:select(k-KEY_1)
        if k==KEY_TAB:
            auto_next=not auto_next
            help.text=help.text.split("    •")[0]+("    •    Повтор" if not auto_next else "")
        if k==KEY_F:
            warm=not warm
            for site in sites:site.set_light(warm)
        if k==KEY_R:select(mode)
        if k==KEY_V:pace=.25 if pace>.5 and pace<1. else (1. if pace<.5 else .5)
        if k==KEY_SPACE:paused=not paused
        if k in [KEY_LEFT,KEY_RIGHT]:
            paused=true
            timer+=(1. if k==KEY_RIGHT else -1.)/(60.*pace)
        if k==KEY_ESCAPE:get_tree().quit()
        apply(timer)
    if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
        zoom=clampf(zoom*(.92 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1./.92),.54,1.7)
        apply(timer)
    if e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
        orbit-=e.relative.x*.3
        apply(timer)
