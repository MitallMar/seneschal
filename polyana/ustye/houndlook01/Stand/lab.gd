extends Node
## One clock and one orthographic setup. Worlds are separated to prevent shadow leakage.
const H=preload("res://hound.gd")
const Location=preload("res://field.gd")
const IDS=["O","A","B","C","D","E"]
const NAMES=["Оригинал","Процедурный","Klein · проекция","Гибрид","GameAsset-Tex","GameAsset + маски"]
const KEYS=["0","А","Б","В","Г","Д"]
const SCENES=["Стойка","Шаг и рысь","Разгон и бег","Морда и клыки","Плечо и бок","Разворот и выпад","Дорога"]
const SEQS=[
    ["alert","alert","alert","alert"],
    ["walkIn","walk","walkTrot","trot","trot","trotWalk","walk","walkOut"],
    ["start","run","run","run","run","run","run","run","stop","alert"],
    ["alert","bite","alert","bite","alert"],
    ["walk","walk","walk","walk","walk","walk"],
    ["left90","prepare","strike","right90","prepare","miss","alert"],
    ["alert","start","run","run","run","run","stop","prepare","strike","alert"]]
var panes=[]
var sites=[]
var units=[]
var paths=[]
var cards=[]
var active=[0,1,2,3]
var order=[0,1,2,3]
var focus_id=0
var scene_id=0
var scale_id=0
var clip_idx=-1
var timer=0.
var total=1.
var speed=.75
var orbit=0.
var pitch=0.
var zoom=1.
var paused=false
var control=true
var warm=false
var blind=false
var photo=false
var supersample=1
var header=Label.new()
var readout=Label.new()
var hint=Label.new()
var ui=CanvasLayer.new()
var line=ColorRect.new()
var film_caption=""
var toggle=0
func label(node,x,y,size_px,tint):
    node.position=Vector2(x,y)
    node.add_theme_font_size_override("font_size",size_px)
    node.add_theme_color_override("font_color",Color(tint))
    node.add_theme_color_override("font_shadow_color",Color("10131bf0"))
    node.add_theme_constant_override("shadow_offset_x",1)
    node.add_theme_constant_override("shadow_offset_y",2)
    ui.add_child(node)

func _ready():
    var back=ColorRect.new()
    back.color=Color("11151c")
    back.size=Vector2(1920,1080)
    add_child(back)
    add_child(ui)
    var book=H.data()
    for i in IDS.size():
        if not ResourceLoader.exists("res://Hound/"+IDS[i]+".glb"):break
        var pane=SubViewportContainer.new()
        pane.mouse_filter=Control.MOUSE_FILTER_IGNORE
        add_child(pane)
        var v=SubViewport.new()
        v.own_world_3d=true
        v.size=Vector2i(956,500)
        v.msaa_3d=Viewport.MSAA_2X
        v.render_target_update_mode=SubViewport.UPDATE_ALWAYS
        pane.add_child(v)
        var place=Location.new()
        v.add_child(place)
        place.build()
        var actor=H.new()
        place.add_child(actor)
        actor.setup(IDS[i],"",book)
        actor.contact_shade(true)
        assert(actor.triangles==26792 and actor.clips.size()==25)
        panes.append(pane);sites.append(place);units.append(actor)
        var card=Label.new()
        label(card,0,0,23,"fff4e3")
        var bg=StyleBoxFlat.new()
        bg.bg_color=Color("0c111ad6")
        bg.set_content_margin_all(7)
        bg.content_margin_left=15
        bg.content_margin_right=15
        bg.set_corner_radius_all(7)
        card.add_theme_stylebox_override("normal",bg)
        cards.append(card)
    label(header,32,12,25,"f5c68b")
    label(readout,965,13,22,"d2dbe3")
    readout.size=Vector2(920,36)
    readout.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
    label(hint,30,1035,19,"c9d2db")
    hint.text="0 / 9  сетки     1–6  крупно     Tab  пары     Q / E  сцены     Z / X / C  вид     F  свет     V  темп     Пробел  пауза     ← / →  кадр     PgUp / PgDn  клипы     N  вслепую     H  подписи"
    line.position=Vector2(0,1074)
    line.color=Color("dcaa69")
    ui.add_child(line)
    layout([0,1,2,3])
    select(0)
    print("READY Hound · ",units.size()," looks · 25 clips")

func layout(seq):
    order=seq.duplicate()
    active=order.duplicate()
    if blind and active.size()>1:
        active.shuffle()
        if active==order:active.push_back(active.pop_front())
    for i in units.size():
        var pos=active.find(i)
        var panel=panes[i]
        panel.visible=pos>=0
        cards[i].visible=pos>=0
        var v=panel.get_child(0)
        if pos<0:
            v.render_target_update_mode=SubViewport.UPDATE_DISABLED
            continue
        v.render_target_update_mode=SubViewport.UPDATE_ALWAYS
        var rect=Rect2i(0,58,1920,966)
        if active.size()==4:
            rect=Rect2i(4+958*(pos%2),56+486*int(pos/2.),954,482)
        elif active.size()==2:
            rect=Rect2i(4+958*pos,56,954,968)
        if photo:rect=Rect2i(0,0,1920,1080)
        panel.position=rect.position
        v.size=rect.size*supersample
        panel.size=rect.size*supersample
        panel.scale=Vector2.ONE/float(supersample)
        cards[i].position=panel.position+Vector2(18,16)
        cards[i].text=str(pos+1) if blind else KEYS[i]+"     "+NAMES[i]
    if total>0 and paths.size():apply(timer)

func select(idx,individual=-1):
    scene_id=idx
    clip_idx=individual
    paths=[]
    var seq=SEQS[scene_id] if individual<0 else [units[0].clips.keys()[individual]]
    for j in range(1,seq.size()):
        assert(units[0].clips[seq[j-1]].states[1]==units[0].clips[seq[j]].states[0])
    for unit in units:paths.append(unit.route(seq))
    total=paths[0].length
    orbit=0.;zoom=1.;pitch=0.
    apply(0.)

func light(on):
    warm=on
    for place in sites:place.set_light(on)

func apply(t):
    timer=clampf(t,0.,total)
    var close=scale_id==0
    var street=scene_id==6 or not close
    var m=1.91
    var yaw=227.
    var degrees=29.
    var target=Vector3(0.,.56,0.)
    var first=units[active[0]]
    var offset=H.at(-paths[0].end.origin*.5)
    for i in active:units[i].sample(paths[i],timer,offset)
    var origin=first.position
    if clip_idx<0:
        match scene_id:
            0:
                yaw=212.+50.*smoothstep(0.,5.4,t)
                degrees=31.-12.*smoothstep(0.,5.4,t)
            1:
                yaw=261.;degrees=13.;m=1.76
            2:
                yaw=237.+25.*smoothstep(.5,4.7,t);degrees=24.;m=1.93
            3:
                target=first.marker("Head",Vector3(0.,.735,-.816))-origin
                yaw=216.+28.*smoothstep(.5,4.3,t)
                degrees=15.;m=.746
            4:
                target=Vector3(0.,.769,-.084)
                yaw=265.;degrees=22.;m=.846
            5:
                yaw=193.;degrees=39.;m=2.19
            6:
                yaw=205.;degrees=32.;m=2.61
    if active.size()==2 and close:
        m*=1.33 if scene_id==3 else 1.48
    if not close:
        target=Vector3(0.,.48,0.)
        m=16. if scale_id==1 else 32.
        yaw=196.;degrees=49. if scale_id==1 else 54.
    for i in active:
        var place=sites[i]
        place.set_cove(not street)
        place.look(origin+target,m*zoom,yaw+orbit,clampf(degrees+pitch,4.,84.))
    var title=SCENES[scene_id] if clip_idx<0 else "Отдельный клип"
    header.text="ГОНЧАЯ     /     "+(film_caption if film_caption!="" else title)
    var field=["близко","поле 16 м","поле 32 м"][scale_id]
    var sky="тёплый свет" if warm else "дневной свет"
    readout.text="%s     ·     %s     ·     %.2f×     ·     %s   %02d    "%[field,sky,speed,first.phase,roundi(first.local_sec*60.)]
    readout.text=readout.text.replace(".",",")
    line.size=Vector2(timer/total*1920.,6.)

func _process(delta):
    if control and not paused:apply(fposmod(timer+minf(delta,.08)*speed,total))

func _input(e):
    if not control:return
    if e is InputEventKey and e.pressed:
        var k=e.physical_keycode if e.physical_keycode else e.keycode
        if k==KEY_0:layout([0,1,2,3])
        if k==KEY_9 and units.size()>=6:layout([0,3,4,5])
        if k>=KEY_1 and k<=KEY_6 and k-KEY_1<units.size():
            focus_id=k-KEY_1
            layout([focus_id])
        if k==KEY_TAB:
            var pairs=[[0,1],[0,2],[0,3],[2,3]]
            if units.size()>4:pairs.append_array([[0,4],[2,4],[3,4]])
            if units.size()>5:pairs.append_array([[0,5],[4,5],[3,5]])
            layout(pairs[toggle%pairs.size()]);toggle+=1
        if k in [KEY_Q,KEY_E]:select(posmod(scene_id+(1 if k==KEY_E else -1),SCENES.size()))
        if k in [KEY_PAGEUP,KEY_PAGEDOWN]:
            select(0,posmod(clip_idx+(1 if k==KEY_PAGEDOWN else -1),25))
        if k in [KEY_Z,KEY_X,KEY_C]:
            scale_id=[KEY_Z,KEY_X,KEY_C].find(k)
            orbit=0.;zoom=1.;pitch=0.
        if k==KEY_N:
            if active.size()>1:
                blind=not blind
                layout(order if blind else active)
        if k==KEY_H:ui.visible=not ui.visible
        if k==KEY_F:light(not warm)
        if k==KEY_V:speed=1. if speed==.75 else (.25 if speed==1. else .75)
        if k==KEY_SPACE:paused=not paused
        if k==KEY_R:timer=0.
        if k in [KEY_LEFT,KEY_RIGHT]:
            paused=true
            timer+=1./60. if k==KEY_RIGHT else -1./60.
        if k==KEY_ESCAPE:get_tree().quit()
        apply(timer)
    if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
        zoom=clampf(zoom*(.92 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1./.92),.46,2.)
        apply(timer)
    if e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
        orbit-=e.relative.x*.3
        pitch+=e.relative.y*.16
        apply(timer)
