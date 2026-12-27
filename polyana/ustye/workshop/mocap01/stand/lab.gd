extends Control
const Studio=preload("res://studio.gd")
const Ink=preload("res://ink.gd")
const Actor=preload("res://actor.gd")
const N=preload("res://names.gd")
const BG=Color("0c141b")
const CARD=Color("15222d")
const LINE=Color("2a404e")
const TXT=Color("edf4f6")
const MUTED=Color("aac0cb")
const ICE=Color("b8d2ea")
const AMBER=Color("ffb569")
const MINT=Color("5ae0c4")
const ROSE=Color("ff7671")
const GOLD=Color("ffd16a")
const TINT=[ICE,AMBER,MINT]
const SCENES=[
    ["Бег и риг", "run","clean","kin",0,22.,0],
    ["Опора в выпаде","strike","noise3","plate",4,22.,0],
    ["Скрытое запястье","strike","blind","kin",1,12.,4],
    ["Поворот хвоста","leapLeft180","clean","kin",3,17.,0],
    ["Метки вне оси","leapLeft180","tagged","kin",3,17.,0],
    ["Сдвиг времени","leapLeft360","lag","kin",4,15.,0],
    ["После синхронизации","leapLeft360","sync","kin",4,15.,0],
    ["Оборот на 360°","leapLeft360","world","kin",0,61.5,0]]
const SPEEDS=[.1,.25,.5,1.,2.]
const STEP=1./240.
const WIDTH=602.
const X0=68.
const X1=1852.
var index:Dictionary
var book:Dictionary
var series:Dictionary
var actions:Array
var variants:Array
var actors:Array=[]
var overlay:Control
var sheet:Control
var buttons={}
var font:Font
var bold:Font
var mono:Font
var clip="run"
var mode="clean"
var ours="kin"
var methods=["ref","stock","kin"]
var metric=0
var view=0
var zoom=1.
var az=1.83
var pitch=.24
var offset=Vector3.ZERO
var elapsed=0.
var tick=0
var stop=0
var playing=false
var speed=.5
var warm=false
var layer_bones=false
var layer_ref=false
var layer_err=false
var maximized=-1
var drag=""
var loaded=false
var edge=1.
var help_on=false
var mouse_point=Vector2(-1,-1)
var review_on=false
var review:Control
var picker:OptionButton
var content_title=""

func makefont(family:String,w:int=400)->SystemFont:
    var s=SystemFont.new()
    s.font_names=PackedStringArray([family,"Arial"])
    s.font_weight=w
    return s

static func box(fill:Color,radius:int=9,border:Color=Color.TRANSPARENT)->StyleBoxFlat:
    var b=StyleBoxFlat.new()
    b.bg_color=fill
    b.set_corner_radius_all(radius)
    if border.a>0:
        b.set_border_width_all(1)
        b.border_color=border
    b.content_margin_left=15
    b.content_margin_right=15
    return b

func control(id:String,x:float,y:float,w:float,h:float,txt:String,tip:String,options:Array=[])->Button:
    var node:Button
    if options.is_empty():
        node=Button.new()
        node.text=txt
        node.pressed.connect(command.bind(id))
    else:
        var opt=OptionButton.new()
        opt.fit_to_longest_item=false
        opt.clip_text=true
        for item in options:opt.add_item(str(item))
        opt.item_selected.connect(selected.bind(id))
        opt.get_popup().add_theme_font_override("font",font)
        opt.get_popup().add_theme_font_size_override("font_size",19)
        opt.get_popup().add_theme_constant_override("v_separation",10)
        node=opt
    node.name=id
    node.position=Vector2(x,y)
    node.size=Vector2(w,h)
    node.tooltip_text=tip
    node.focus_mode=Control.FOCUS_NONE
    node.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
    node.add_theme_font_override("font",bold if options.is_empty() else font)
    node.add_theme_font_size_override("font_size",19)
    node.add_theme_color_override("font_color",TXT)
    node.add_theme_color_override("font_hover_color",Color.WHITE)
    node.add_theme_color_override("font_pressed_color",MINT)
    node.add_theme_stylebox_override("normal",box(Color("1d2c38"),8,LINE))
    node.add_theme_stylebox_override("hover",box(Color("304656"),8,Color("668998")))
    node.add_theme_stylebox_override("pressed",box(Color("244749"),8,MINT))
    add_child(node)
    buttons[id]=node
    return node

func mark(id:String,active:bool):
    var c=buttons[id]
    c.add_theme_color_override("font_color",MINT if active else TXT)
    c.add_theme_stylebox_override("normal",box(Color("163c3b") if active else Color("1d2c38"),8,
        Color("318578") if active else LINE))

func _ready():
    font=makefont("Segoe UI")
    bold=makefont("Segoe UI",650)
    mono=makefont("Consolas")
    index=Actor.read_json("res://data/index.json")
    book=Actor.read_json("res://Hound/motion.json")
    actions=N.CLIPS.keys()
    variants=N.CASES.keys()
    for i in 3:
        var area=Studio.new()
        area.position=Vector2(39.+i*620.,272)
        area.size=Vector2(WIDTH,370)
        add_child(area)
        actors.append(area.setup(index,book,TINT[i]))
    overlay=Ink.new()
    overlay.lab=self
    overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    overlay.mouse_filter=Control.MOUSE_FILTER_IGNORE
    add_child(overlay)
    var labels=["Примеры"]
    for j in SCENES.size():
        labels.append("F%d   %s"%[j+2,SCENES[j][0]])
    var jumps=control("presets",1261,22,226,45,"","Открыть контрольные случаи  ·  F2–F9",labels)
    jumps.set_item_disabled(0,true)
    control("review",1502,22,190,45,"Разбор клипа","Сводка и различия с исходником  ·  D")
    control("help",1708,22,171,45,"Управление","Справка и клавиши  ·  F1")
    picker=control("clip",39,111,276,47,"","Выбрать действие  ·  клавиши вверх и вниз",N.CLIPS.values())
    picker.select(actions.find(clip))
    control("case",329,111,340,47,"","Выбрать опыт  ·  клавиша Tab",N.CASES.values())
    control("method",683,111,263,47,"","Переключить правую модель  ·  M",N.METHODS.values())
    control("view",960,111,239,47,"","Общая камера во всех окнах  ·  1–7",N.CAM)
    control("bones",1222,111,133,47,"Кости","Показать скелеты  ·  B")
    control("ghost",1367,111,195,47,"Наложение","Исходная поверхность и пунктир костей поверх двух расчётов  ·  G")
    control("errors",1574,111,179,47,"Отклонения","Цветные метки отклонений центров суставов  ·  E")
    control("reset",1765,111,114,47,"Сброс","Вернуть общий вид  ·  R")
    for i in 3:
        if i>0:control("peak"+str(i),410+i*620,225,101,36,"К пику","Перейти к наибольшему значению выбранной ошибки")
        control("solo"+str(i),520+i*620,225,107,36,"Крупно","Открыть одну модель  ·  двойной щелчок")
    control("play",39,770,139,49,"Пуск","Пуск или пауза  ·  пробел")
    control("prev",192,770,76,49,"−1","Предыдущий кадр  ·  влево")
    control("next",278,770,76,49,"+1","Следующий кадр  ·  вправо")
    control("speed",366,770,133,49,"","Скорость воспроизведения",["0,1×","0,25×","0,5×","1×","2×"]).select(2)
    control("focus",520,770,161,49,"К примеру","Вернуться к контрольной позе  ·  C")
    control("metric",1514,770,365,49,"","Что показывает график",N.METRICS)
    make_help()
    make_review()
    load_case(true)
    loaded=true
    refresh_buttons()
    queue_redraw()

func refresh_buttons():
    buttons["play"].text="Пауза" if playing else "Пуск"
    buttons["play"].add_theme_color_override("font_color",BG)
    buttons["play"].add_theme_color_override("font_hover_color",BG)
    buttons["play"].add_theme_stylebox_override("normal",box(MINT,9))
    buttons["play"].add_theme_stylebox_override("hover",box(Color("92f3db"),9))
    mark("bones",layer_bones)
    mark("ghost",layer_ref)
    mark("errors",layer_err)
    buttons.method.tooltip_text=N.EXPLAIN[ours]+"  ·  M"
    buttons.metric.tooltip_text=N.HINTS[metric]
    for i in variants.size():
        buttons["case"].set_item_disabled(i,not index.cases[variants[i]].has(clip))
    for k in buttons:
        var b=buttons[k]
        b.visible=maximized<0 or k in ["play","prev","next","speed","view","bones","errors","ghost","reset","method"]
        if not b.has_meta("pos"):b.set_meta("pos",b.position)
        b.position=b.get_meta("pos")
        if maximized>=0:
            if k in ["play","prev","next","speed"]:b.position.y=1006.
            if k in ["method","view","bones","ghost","errors","reset"]:b.position.y=21.
        if k.begins_with("solo") or k.begins_with("peak"):
            var j=int(k.right(1))
            b.visible=maximized==-1 or maximized==j
            if maximized>=0:
                b.position=Vector2(1770. if k.begins_with("solo") else 1652.,1013.)
            if k.begins_with("solo"):b.text="Все три" if maximized>=0 else "Крупно"
    for i in 3:
        actors[i].visible=maximized==-1 or maximized==i
        actors[i].position=Vector2(39.+620.*i,272.) if maximized<0 else Vector2.ZERO
        actors[i].size=Vector2(1920,1080) if maximized==i else Vector2(WIDTH,370)
        actors[i].vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS if actors[i].visible else SubViewport.UPDATE_DISABLED
    if loaded:update_pose()

func load_case(reset_time:bool):
    if not index.cases[mode].has(clip):
        mode="clean"
        buttons["case"].select(0)
    series=Actor.read_json("res://data/"+mode+"/"+clip+".json")
    methods[2]=ours
    stop=series.ref.rows.size()-1
    if reset_time:
        tick=clampi(int(series.focus)*4,0,stop)
        elapsed=tick*STEP
        playing=false
    edge=.001
    for i in 3:
        actors[i].hound.load_track(clip,mode,methods[i])
        for row in series[methods[i]].rows:
            edge=maxf(edge,row[metric])
    content_title=N.CLIPS[clip]+" · "+N.CASES[mode]
    update_pose()
    refresh_buttons()

func selected(i:int,id:String):
    match id:
        "presets":
            if i>0:preset(i-1)
        "clip":
            clip=actions[i]
            load_case(true)
        "case":
            mode=variants[i]
            load_case(false)
        "method":
            ours=N.METHODS.keys()[i]
            load_case(false)
        "metric":
            metric=i
            load_case(false)
        "speed":speed=SPEEDS[i]
        "view":set_view(i)

func preset(i:int):
    var a=SCENES[i]
    maximized=-1
    layer_bones=i==0 or i==2
    layer_ref=i==0
    layer_err=i==0 or i==2
    clip=a[1]
    mode=a[2]
    ours=a[3]
    metric=a[4]
    buttons.clip.select(actions.find(clip))
    buttons["case"].select(variants.find(mode))
    buttons.method.select(N.METHODS.keys().find(ours))
    buttons.metric.select(metric)
    buttons.presets.select(0)
    load_case(true)
    set_view(a[6])
    go(roundi(a[5]*4))

func set_view(i:int):
    view=i
    offset=Vector3.ZERO
    zoom=1.
    az=[1.83,PI/2,PI,PI/2,-1.62,1.62,deg_to_rad(126.),deg_to_rad(126.)][i]
    pitch=[.24,.05,.05,1.562,.11,.11,deg_to_rad(49.),deg_to_rad(54.)][i]
    buttons.view.select(i)
    update_pose()

func command(id:String):
    match id:
        "play":
            if tick==stop and not playing:
                elapsed=0.
                tick=0
            playing=not playing
        "next":go(tick+4)
        "prev":go(tick-4)
        "focus":go(int(series.focus)*4)
        "bones":layer_bones=not layer_bones
        "ghost":layer_ref=not layer_ref
        "errors":layer_err=not layer_err
        "reset":
            maximized=-1
            layer_bones=false
            layer_ref=false
            layer_err=false
            set_view(0)
        "help":toggle_help()
        "review":toggle_review()
        _:
            var i=int(id.right(1))
            if id.begins_with("solo"):
                maximized=i if maximized<0 else -1
            elif id.begins_with("peak"):
                go(int(series[methods[i]].peaks[metric]))
    refresh_buttons()

func go(to:int):
    playing=false
    tick=clampi(to,0,stop)
    elapsed=tick*STEP
    update_pose()
    if buttons.has("play"):buttons.play.text="Пуск"

func update_pose():
    for i in 3:actors[i].sample(tick*.25,layer_ref and i!=0)
    var ref=actors[0]
    var centre:Vector3=ref.root_pos+Vector3.UP*.61
    var span=1.94
    if view==4 or view==5:
        centre=ref.heads[ref.bind_index["CarpusL" if view==4 else "CarpusR"]]
        span=.94
    if view==2:span=1.72
    if view==3:span=2.28
    if view>=6:span=16. if view==6 else 32.
    if maximized>=0 and view<3:span=2.06
    for s in actors:s.place(centre+offset,az,pitch,span*zoom,view>=6)
    overlay.queue_redraw()
    queue_redraw()

func _process(dt):
    if not loaded or not playing or help_on or review_on:return
    elapsed=fmod(elapsed+dt*speed,stop*STEP)
    var now=roundi(elapsed/STEP)
    if tick!=now:
        tick=now
        update_pose()

func jump_option(id:String,step:int):
    var option=buttons[id]
    var n=option.item_count
    var i=option.selected
    for k in n:
        i=posmod(i+step,n)
        if not option.is_item_disabled(i):
            option.select(i)
            selected(i,id)
            return

func _unhandled_key_input(e):
    if not (e is InputEventKey and e.pressed):return
    var code=e.physical_keycode if e.physical_keycode!=0 else e.keycode
    if review_on:
        if code in [KEY_ESCAPE,KEY_D]:toggle_review()
        return
    if code==KEY_F1 or (code==KEY_ESCAPE and help_on):
        toggle_help()
        return
    if help_on:return
    match code:
        KEY_SPACE:command("play")
        KEY_LEFT:go(tick-(1 if e.shift_pressed else 4))
        KEY_RIGHT:go(tick+(1 if e.shift_pressed else 4))
        KEY_HOME:go(0)
        KEY_END:go(stop)
        KEY_UP:jump_option("clip",-1)
        KEY_DOWN:jump_option("clip",1)
        KEY_TAB:jump_option("case",-1 if e.shift_pressed else 1)
        KEY_M:jump_option("method",1)
        KEY_B:command("bones")
        KEY_G:command("ghost")
        KEY_E:command("errors")
        KEY_R:command("reset")
        KEY_C:command("focus")
        KEY_D:toggle_review()
        KEY_F2,KEY_F3,KEY_F4,KEY_F5,KEY_F6,KEY_F7,KEY_F8,KEY_F9:
            preset(int(code-KEY_F2))
        KEY_L:
            warm=not warm
            for s in actors:s.light_profile(warm)
            queue_redraw()
        KEY_ESCAPE:
            if maximized>=0:command("solo"+str(maximized))
        KEY_1,KEY_2,KEY_3,KEY_4,KEY_5,KEY_6,KEY_7:
            set_view(int(code-KEY_1)+1)

func chart_seek(x:float):
    go(roundi(clampf((x-X0)/(X1-X0),0.,1.)*stop))

func _gui_input(e):
    if help_on or review_on:return
    if e is InputEventMouseButton:
        if not e.pressed:
            drag=""
            return
        if maximized==-1 and e.position.y>=835 and e.position.y<1007 and e.button_index==MOUSE_BUTTON_LEFT:
            drag="chart"
            chart_seek(e.position.x)
            return
        if maximized==-1 and (e.position.y<272 or e.position.y>642):return
        if e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
            zoom=clampf(zoom*(.86 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1.16),.15,3.)
            update_pose()
        elif e.double_click and e.button_index==MOUSE_BUTTON_LEFT:
            command("solo"+str(clampi(int((e.position.x-39)/620.),0,2)))
        elif e.button_index==MOUSE_BUTTON_LEFT:drag="turn"
        elif e.button_index in [MOUSE_BUTTON_RIGHT,MOUSE_BUTTON_MIDDLE]:drag="pan"
    if e is InputEventMouseMotion:
        mouse_point=e.position
        if layer_err or layer_bones:overlay.queue_redraw()
        if not e.button_mask:drag=""
        if drag=="chart":chart_seek(e.position.x)
        if drag=="turn":
            az-=e.relative.x*.007
            pitch=clampf(pitch+e.relative.y*.007,-.44,1.562)
            update_pose()
        if drag=="pan":
            var b=actors[0].cam.basis
            offset+=(b.y*e.relative.y-b.x*e.relative.x)*actors[0].cam.size/actors[0].size.y
            update_pose()

func label_at(surface:Control,x:float,y:float,s:String,pt:int=19,tone:Color=TXT,face:Font=null,w:float=-1.,right=false):
    surface.draw_string(face if face else font,Vector2(x,y),s,HORIZONTAL_ALIGNMENT_RIGHT if right else HORIZONTAL_ALIGNMENT_LEFT,w,pt,tone)

func line_at(surface:Control,x:float,y:float,xx:float,yy:float,c:Color=LINE,width:float=1.):
    surface.draw_line(Vector2(x,y),Vector2(xx,yy),c,width,true)

func _draw():
    draw_rect(Rect2(0,0,1920,1080),BG)
    if not loaded:return
    if maximized>=0:return
    var joint=PackedVector2Array([Vector2(45,53),Vector2(61,32),Vector2(77,59),Vector2(93,39)])
    draw_polyline(joint,MINT,3.8,true)
    for p in joint:
        draw_circle(p,5.6,MINT,true,-1,true)
        draw_circle(p,2.4,BG,true,-1,true)
    label_at(self,113,57,"Гончая",39,TXT,bold)
    line_at(self,277,28,277,64,LINE,2)
    label_at(self,302,53,"Лаборатория движения",25,Color("c4d6df"))
    label_at(self,603,52,"01",22,MINT,mono)
    label_at(self,656,52,("Тёплый свет    /    " if warm else "")+"v10    /    33 движения    /    137 опытов    /    240 Гц",19,MUTED,font,584,true)
    for entry in [[39,"ДВИЖЕНИЕ"],[329,"УСЛОВИЯ ЗАХВАТА"],[683,"РАСЧЁТ СПРАВА"],[960,"КАМЕРА"],[1222,"СРАВНЕНИЕ"]]:
        label_at(self,entry[0],100,entry[1],15,MUTED,bold)
    label_at(self,42,191,N.NOTES[mode],19,ICE)
    label_at(self,900,191,N.EXPLAIN[ours],18,MUTED,font,976,true)
    for i in 3:
        if maximized>=0 and i!=maximized:continue
        var left=actors[i].position.x
        var width=actors[i].size.x
        draw_style_box(box(CARD,14,LINE),Rect2(left,213,width,531))
        draw_circle(Vector2(left+24,243),5.5,TINT[i],true,-1,true)
        label_at(self,left+42,251,["Исходник","Video2Rig",N.METHODS[ours]][i],24,TXT,bold)
        var row=series[methods[i]].rows[tick]
        if i==0:
            label_at(self,left+184,250,"v10  ·  60 Гц",18,ICE)
        var current=format_value(row[metric])
        var what=N.METRICS[metric]
        if i==0 and metric!=4 and metric!=6:
            current=("Кадр %.2f"%(tick*.25)).replace(".",",")
            what="Фаза исходника"
        label_at(self,left+18,670,what,17,MUTED)
        label_at(self,left+17,713,current,30,TINT[i],bold)
        var key=9 if metric!=3 else 10
        var info="Пик  "+format_value(series[methods[i]].rows[int(series[methods[i]].peaks[metric])][metric])
        if i==0 and metric!=4 and metric!=6:info="Проверка передних лап"
        label_at(self,left+236,670,info,17,MUTED,font,width-255,true)
        var text=flag_text(row)
        var alert=int(row[7])|int(row[8])
        var hue=ROSE if alert&3 else (GOLD if alert&4 else Color("afc8cc"))
        if alert==0 and i>0 and metric in [0,3]:
            text="Поворот  ·  " if metric==3 else "Пик суставов  ·  "
            text+=N.bone(index.bones[int(row[key])])
        label_at(self,left+207,709,text,19,hue,bold,width-226,true)
    label_at(self,718,801,"Кадр",19,MUTED)
    label_at(self,785,803,("%06.2f"%(tick*.25)).replace(".",","),25,TXT,mono)
    label_at(self,884,801,"/  %d"%(stop/4),19,MUTED,mono)
    label_at(self,1030,801,("%.3f с"%(tick*STEP)).replace(".",","),19,ICE,mono)
    label_at(self,1211,801,"График  ·  пик по кадру",18,MUTED,font,283,true)
    draw_graph()
    line_at(self,39,1016,1881,1016)
    label_at(self,39,1053,"Вращение — ЛКМ     ·     Сдвиг — ПКМ     ·     Масштаб — колесо     ·     Пауза — пробел     ·     ¼ кадра — Shift + ← / →",18,MUTED)
    draw_circle(Vector2(1445,1046),5,GOLD)
    label_at(self,1461,1053,"Сильный сгиб",18,GOLD)
    draw_circle(Vector2(1637,1046),5,ROSE)
    label_at(self,1653,1053,"Пересечение сетки",18,ROSE)

func flag_text(row:Array)->String:
    var parts=PackedStringArray()
    for i in 2:
        var k=int(row[7+i])
        var item=PackedStringArray()
        if k&4:item.append("сгиб")
        if k&2:item.append("запястье")
        if k&1:item.append("пальцы")
        if k:parts.append(("Л " if i==0 else "П ")+"+".join(item))
    if parts.is_empty():return "Признаков нет"
    return "  ·  ".join(parts)

func format_value(v:float)->String:
    var unit="°" if metric==3 else " мм"
    if v!=0 and v<.01:return "<0,01"+unit
    return (("%.2f"%v) if v<10. else ("%.1f"%v)).replace(".",",")+unit

func graph_x(t:float)->float:
    return lerpf(X0,X1,t/stop)

func draw_graph():
    var side=1. if metric==3 else 5.
    var cap=maxf(ceilf(edge/side)*side,.01)
    draw_style_box(box(Color("111e27"),10,LINE),Rect2(39,837,1842,165))
    for j in 9:
        var x=graph_x(stop*j/8.)
        line_at(self,x,853,x,977,Color("233541"))
        label_at(self,x-10,991,("%.1f"%(stop*j/32.)).trim_suffix(".0").replace(".",","),15,MUTED,mono)
    for y in [854,891,928]:
        line_at(self,X0,y,X1,y,Color("233541"))
    if mode in ["one_hidden","blind","swap"]:
        var xx=graph_x((series.focus-3)*4)
        draw_rect(Rect2(xx,853,graph_x((series.focus+3)*4)-xx,118),Color(.81,.55,.26,.115))
    for e in book.clips[clip].get("events",[]):
        if e.name not in ["contact","apex","takeoff","touch"]:continue
        var x=graph_x(e.t*240)
        draw_dashed_line(Vector2(x,854),Vector2(x,973),ICE,1.3,4.)
        var caption={"contact":"контакт","takeoff":"отрыв","apex":"верх","touch":"посадка"}[e.name]
        label_at(self,x+6,873,caption,16,ICE)
    for i in 3:
        var path=PackedVector2Array()
        var rows=series[methods[i]].rows
        var start=0
        var prior=0
        var lane=936+i*12.
        var color=TINT[i]
        draw_rect(Rect2(47,lane,12,7),color)
        draw_rect(Rect2(X0,lane,X1-X0,7),Color("223341"))
        for k in stop+1:
            var x=graph_x(k)
            path.append(Vector2(x,928.-rows[k][metric]*74./cap))
            var f=int(rows[k][7])|int(rows[k][8])
            var hue=2 if f&3 else (1 if f&4 else 0)
            if hue!=prior or k==stop:
                if prior:
                    var x0=graph_x(maxf(start-.5,0.))
                    var x1=graph_x(k-.5 if hue!=prior else k)
                    draw_rect(Rect2(x0,lane,maxf(x1-x0,1),7),ROSE if prior==2 else GOLD)
                if k==stop and hue!=prior and hue:
                    draw_rect(Rect2(graph_x(k-.5),lane,maxf(x-graph_x(k-.5),1),7),ROSE if hue==2 else GOLD)
                start=k
                prior=hue
        if i>0 or metric in [4,6]:
            draw_polyline(path,color,2.7,true)
            draw_circle(path[tick],4.6,color,true,-1,true)
    var x=graph_x(tick)
    line_at(self,x,846,x,975,TXT,1.7)
    draw_colored_polygon(PackedVector2Array([Vector2(x-7,844),Vector2(x+7,844),Vector2(x,853)]),TXT)
    label_at(self,X0+8,873,format_value(cap),15,MUTED,mono)

func stick(ctx,s,points:PackedVector3Array,colour:Color,dashed:bool):
    var xy=s.projected(points)
    var bounds=Rect2(s.position+Vector2(5,5),s.size-Vector2(10,10))
    for j in range(1,32):
        var pa=s.parents[j]
        if pa<=0 or not bounds.has_point(xy[j]) or not bounds.has_point(xy[pa]):continue
        if dashed:
            ctx.draw_dashed_line(xy[pa],xy[j],colour,2.,5.,true,true)
        else:
            ctx.draw_line(xy[pa],xy[j],Color(0,0,0,.7),4.,true)
            ctx.draw_line(xy[pa],xy[j],colour,2.,true)
    for j in range(1,32):
        var p=xy[j]
        if bounds.has_point(p):
            ctx.draw_circle(p,3.8 if not dashed else 2.8,Color("12252d"),true,-1,true)
            ctx.draw_circle(p,2.5 if not dashed else 1.8,colour,true,-1,true)

func paint(ctx):
    if not loaded:return
    for i in 3:
        var s=actors[i]
        if not s.visible:continue
        if layer_ref and i!=0:stick(ctx,s,actors[0].heads,Color("f7fbff"),true)
        if layer_bones:stick(ctx,s,s.heads,TINT[i],false)
        if layer_err and i>0:
            var bounds=Rect2(s.position+Vector2(9,9),s.size-Vector2(18,18))
            var xy=s.projected(s.heads)
            var xy_ref=s.projected(actors[0].heads)
            for k in range(1,32):
                var delta=s.heads[k].distance_to(actors[0].heads[k])
                if not bounds.has_point(xy[k]):continue
                var c=ROSE if delta>.03 else (GOLD if delta>.01 else MINT)
                if bounds.has_point(xy_ref[k]) and delta>.01:
                    ctx.draw_line(xy[k],xy_ref[k],c,2,true)
                ctx.draw_circle(xy[k],4.,Color("101c25"),true,-1,true)
                ctx.draw_circle(xy[k],3.,c,true,-1,true)
        if (layer_bones or layer_err) and not playing and drag=="":
            point_hint(ctx,s,i)
        if layer_err and i==0 and maximized==-1:
            ctx.draw_style_box(box(Color(.035,.075,.105,.87),7),Rect2(s.position+Vector2(12,12),Vector2(361,35)))
            for part in [[27,"до 10 мм",MINT],[135,"10–30 мм",GOLD],[243,"свыше 30 мм",ROSE]]:
                label_at(ctx,s.position.x+part[0],s.position.y+36,part[1],16,part[2],bold)
    if maximized>=0:
        var tone=TINT[maximized]
        var title=["Исходник","Video2Rig",N.METHODS[ours]][maximized]
        ctx.draw_rect(Rect2(0,0,1920,90),Color(.02,.05,.08,.92))
        ctx.draw_rect(Rect2(0,982,1920,98),Color(.02,.05,.08,.92))
        label_at(ctx,40,42,title,24,tone,bold)
        label_at(ctx,40,69,content_title,19,TXT)
        var row=series[methods[maximized]].rows[tick]
        label_at(ctx,540,1037,("Кадр %.2f  /  %d"%[tick*.25,stop/4]).replace(".",","),21,TXT,mono)
        label_at(ctx,832,1037,N.METRICS[metric]+"   "+format_value(row[metric]),21,tone,bold)
        label_at(ctx,1214,1037,flag_text(row),19,TXT,font,414,true)
        line_at(ctx,0,984,1920.*tick/stop,984,tone,4.)

func make_help():
    sheet=ColorRect.new()
    sheet.color=Color(.012,.036,.055,.92)
    sheet.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    sheet.mouse_filter=Control.MOUSE_FILTER_STOP
    add_child(sheet)
    var panel=Panel.new()
    panel.position=Vector2(312,103)
    panel.size=Vector2(1296,874)
    panel.add_theme_stylebox_override("panel",box(CARD,20,LINE))
    sheet.add_child(panel)
    var lines=[
        ["Как сравнивать движения    ·    F2–F9 открывают примеры",""],
        ["Слева — исходная Гончая, в центре — штатный расчёт Video2Rig.",""],
        ["Справа можно пройти от прямого совмещения точек до обратной кинематики и фиксации лап.",""],
        ["Пробел  ·  ←  →  ·  Shift + ←  →","Пуск и пауза, шаг на один кадр и на четверть кадра"],
        ["↑  ↓  ·  Tab  ·  M","Движение, следующий опыт и метод в правом окне"],
        ["B  ·  G  ·  E","Кости, наложение и ошибки. На паузе наведите на сустав"],
        ["1–3  ·  4–5  ·  6–7  ·  L","Ракурсы, лапы, поля 16 и 32 м, смена света"],
        ["ЛКМ  ·  ПКМ  ·  Колесо","Вращать, сдвинуть и приблизить все виды одновременно"],
        ["Двойной щелчок  ·  R","Одна модель во всю ширину и возврат общего вида"],
        ["C  ·  К пику  ·  Щелчок на графике","Контрольная фаза, худший момент выбранной метрики и переход"],
        ["Как читать график     ·     D открывает разбор клипа",""],
        ["Линии показывают максимум в каждый момент. Цвет совпадает с заголовком модели.",""],
        ["Три полосы снизу идут в порядке моделей. Золото — сильный сгиб, красный — пересечение",""],
        ["на участке передней лапы. При совпадении виден красный. Л и П — стороны самой Гончей.",""],
        ["Для 25 дополнительных движений доступна только пара точных видов. Смена клипа вернёт её.",""],
        ["Проекции получены математически. Влияние распознавания изображения здесь не проверяется.",""]]
    for i in lines.size():
        var y=33+i*49
        for j in 2:
            if lines[i][j]=="":continue
            var l=Label.new()
            l.text=lines[i][j]
            l.position=Vector2(42+419*j,y)
            l.add_theme_color_override("font_color",MINT if (i==0 or i==10 or lines[i][1]!="" and j==0) else TXT)
            l.add_theme_font_override("font",bold if i==0 or i==10 else font)
            l.add_theme_font_size_override("font_size",29 if i==0 or i==10 else 22)
            panel.add_child(l)
    var dismiss=Button.new()
    dismiss.text="Закрыть   ·   Esc"
    dismiss.position=Vector2(1062,29)
    dismiss.size=Vector2(190,48)
    dismiss.add_theme_font_size_override("font_size",19)
    dismiss.add_theme_stylebox_override("normal",box(LINE,10))
    dismiss.pressed.connect(toggle_help)
    panel.add_child(dismiss)
    sheet.hide()

func toggle_help():
    help_on=not help_on
    sheet.visible=help_on
    drag=""

func point_hint(ctx,s,i:int):
    if not Rect2(s.position,s.size).has_point(mouse_point):return
    var xy=s.projected(s.heads)
    var closest=18.
    var actual=-1
    for j in range(1,32):
        var dist=xy[j].distance_to(mouse_point)
        if dist<closest:
            closest=dist
            actual=j
    if actual<1:return
    var ref=actors[0]
    var bone=index.bones[actual]
    var pos=s.heads[actual].distance_to(ref.heads[actual])*1000
    var rotations=[]
    for lane in [s,ref]:
        var sk=lane.hound.sk
        var g=sk.global_transform*sk.get_bone_global_pose(sk.find_bone(bone))
        rotations.append(g.basis.get_rotation_quaternion())
    var angle=rad_to_deg(rotations[0].angle_to(rotations[1]))
    var x=clampf(mouse_point.x+15,s.position.x+7,s.position.x+s.size.x-336)
    var y=mouse_point.y-86 if mouse_point.y>s.position.y+100 else mouse_point.y+15
    ctx.draw_circle(xy[actual],8.,TINT[i],false,1.8,true)
    ctx.draw_style_box(box(Color(.036,.073,.105,.95),8),Rect2(x,y,328,72))
    label_at(ctx,x+12,y+27,N.bone(bone)+"  /  "+bone,17,TINT[i],bold)
    label_at(ctx,x+12,y+55,("%.2f мм     %.2f°"%[pos,angle]).replace(".",","),18,TXT,mono)

func make_review():
    review=ColorRect.new()
    review.color=Color(.012,.036,.055,.92)
    review.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    review.mouse_filter=Control.MOUSE_FILTER_STOP
    add_child(review)
    review.draw.connect(paint_review)
    for j in 3:
        var b=Button.new()
        b.text=["Сбой у Video2Rig","Сбой справа","Закрыть   ·   Esc"][j]
        b.size=Vector2(268,50)
        b.position=Vector2([374,665,1326][j],878)
        b.name="Action"+str(j)
        b.add_theme_font_size_override("font_size",19)
        b.add_theme_stylebox_override("normal",box(LINE,9))
        b.pressed.connect(review_action.bind(j))
        review.add_child(b)
    review.hide()

func first_added(i:int):
    var rows=series[methods[i]].rows
    for k in rows.size():
        for side in [7,8]:
            if int(rows[k][side]) & ~int(series.ref.rows[k][side]):return k
    return -1

func toggle_review():
    review_on=not review_on
    review.visible=review_on
    drag=""
    if review_on:
        for j in 2:
            review.get_child(j).disabled=first_added(j+1)<0
        review.queue_redraw()

func review_action(j:int):
    toggle_review()
    if j<2:
        maximized=-1
        go(first_added(j+1))
        refresh_buttons()

func paint_review():
    review.draw_style_box(box(CARD,20,LINE),Rect2(297,117,1326,846))
    label_at(review,342,178,"Разбор клипа",34,TXT,bold)
    label_at(review,343,219,content_title+"    /    "+str(stop+1)+" поз при 240 Гц    /    обе передние лапы",22,MUTED)
    var headings=["Исходник","Video2Rig",N.METHODS[ours]]
    for i in 3:
        label_at(review,798+262*i,281,headings[i],22,TINT[i],bold,247,true)
    var fields=["Сильный сгиб","Пересечение сетки","Хотя бы один признак","Сохранилось","Появилось","Исчезло",
        "Пик ошибки ориентиров","Пик ошибки поворота","Уход метки опоры","Зазор подошвы"]
    var units=[" мм","°"," мм"," мм"]
    for j in fields.size():
        var y=332+44*j
        if j in [0,3,6]:line_at(review,342,y-33,1571,y-33,LINE,2)
        label_at(review,342,y,fields[j],21,TXT)
        for i in 3:
            var item=series[methods[i]]
            var f=item.flags
            var text=""
            if j<6:
                text=str(int([f.present.bend,f.present.cross,f.present.total,
                    f.kept.total,f.new.total,f.gone.total][j]))
                if i==0 and j>=3:text="—"
            else:
                var k=[0,3,4,6][j-6]
                text=("%.2f"%item.rows[int(item.peaks[k])][k]).replace(".",",")+units[j-6]
                if i==0 and j<=7:text="—"
            label_at(review,798+262*i,y,text,22,TINT[i],mono,247,true)
    label_at(review,342,793,"Считаем каждую лапу в каждой фазе. При смене типа один отсчёт может попасть в несколько строк.",20,MUTED)
    label_at(review,342,827,"Сдвиг и зазор измерены для всех четырёх лап на исходных интервалах опоры. Кнопки ведут к первому новому признаку.",19,MUTED)
