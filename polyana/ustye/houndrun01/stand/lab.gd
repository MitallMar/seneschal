extends Control
const Part=preload("res://view.gd")
const Ink=preload("res://ink.gd")
const Actor=preload("res://actor.gd")
const PALE=Color("f1f3f2")
const MUTED=Color("acc3cc")
const MINT=Color("5ae0c4")
const AMBER=Color("ffb569")
const BG=Color("0c151c")
const PANEL=Color("162430")
const LINE=Color("334856")
const NAMES={"run":"Бег","start":"Разгон","stop":"Торможение","trotRun":"Рысь → бег","runTrot":"Бег → рысь"}
const RATES=[.125,.25,.5,1.]
const SIZES=[1.93,1.90,1.00,2.1,16.,32.]
const YAW=[1.83,PI/2,1.68,PI,deg_to_rad(126.),deg_to_rad(126.)]
const PITCH=[.24,.055,.12,.08,deg_to_rad(49.),deg_to_rad(54.)]
var clip="run"
var frame=20.75
var length=34.
var speed=.25
var view=0
var az=1.83
var pitch=.24
var zoom=1.
var shift=Vector3.ZERO
var bones=false
var playing=false
var warm=false
var solo=false
var drag=""
var book:Dictionary
var parts=[]
var chart:Dictionary
var top:Control
var controls={}
var font:Font
var bold:Font
var digits:Font
var ready_for_view=false
var film=""

func typeface(name_k:String,weight:int=400):
    var f=SystemFont.new()
    f.font_names=PackedStringArray([name_k,"Arial"])
    f.font_weight=weight
    return f

func card(c:Color,outline=Color.TRANSPARENT,radius=10):
    var b=StyleBoxFlat.new()
    b.bg_color=c
    b.set_corner_radius_all(radius)
    if outline.a:
        b.set_border_width_all(1)
        b.border_color=outline
    b.content_margin_left=14
    b.content_margin_right=14
    return b

func button(id:String,x:float,y:float,w:float,text:String,items:Array=[]):
    var node
    if items.size():
        node=OptionButton.new()
        node.fit_to_longest_item=false
        for item in items:node.add_item(item)
        node.get_popup().add_theme_font_size_override("font_size",22)
        node.get_popup().add_theme_constant_override("v_separation",12)
        node.item_selected.connect(selected.bind(id))
    else:
        node=Button.new()
        node.text=text
        node.pressed.connect(command.bind(id))
    node.name=id
    node.focus_mode=Control.FOCUS_NONE
    node.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
    node.add_theme_font_override("font",bold)
    node.add_theme_font_size_override("font_size",21)
    node.add_theme_color_override("font_color",PALE)
    node.add_theme_stylebox_override("normal",card(Color("1d2c38"),LINE))
    node.add_theme_stylebox_override("hover",card(Color("314455"),Color("7492a2")))
    node.add_theme_stylebox_override("pressed",card(Color("214446"),MINT))
    node.position=Vector2(x,y)
    node.size=Vector2(w,53)
    node.set_meta("pos",node.position)
    add_child(node)
    controls[id]=node
    return node

func _ready():
    font=typeface("Segoe UI")
    bold=typeface("Segoe UI",650)
    digits=typeface("Consolas")
    book=Actor.data("motion")
    chart=JSON.parse_string(FileAccess.get_file_as_string("res://Hound/angles.json"))
    for i in 2:
        var s=Part.new()
        s.position=Vector2(40+930*i,177)
        s.size=Vector2(910,533)
        add_child(s)
        s.setup({"bones":chart.names,"file":"Original" if i==0 else "Hound"},
            Actor.data("before") if i==0 else book,AMBER if i==0 else MINT)
        parts.append(s)
    top=Ink.new()
    top.lab=self
    top.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    top.mouse_filter=Control.MOUSE_FILTER_IGNORE
    add_child(top)
    button("clip",706,29,235,"",NAMES.values())
    button("camera",957,29,265,"",["Как в MoCap01","Строго сбоку","Правая лапа","Анфас","Поле 16 м","Поле 32 м"])
    button("bones",1238,29,145,"Кости")
    button("solo",1399,29,275,"Только результат")
    button("reset",1690,29,189,"Сброс вида")
    var play=button("play",40,753,152,"Пуск")
    play.add_theme_color_override("font_color",BG)
    play.add_theme_color_override("font_hover_color",BG)
    play.add_theme_stylebox_override("normal",card(MINT))
    play.add_theme_stylebox_override("hover",card(Color("9defd8")))
    button("prev",208,753,70,"−1")
    button("next",290,753,70,"+1")
    button("speed",376,753,146,"",["0,125×","0,25×","0,5×","1×"]).select(1)
    button("problem",1020,753,264,"Кадр 20,75")
    button("extend",1300,753,280,"Вынос · 3")
    button("land",1596,753,283,"Касание · 9")
    ready_for_view=true
    layout()
    refresh()

func layout():
    for k in controls:
        var x=controls[k]
        x.visible=not solo or k in ["camera","bones","solo","reset","play","prev","next","speed","clip"]
        x.position=x.get_meta("pos")
        if solo and k in ["play","prev","next","speed"]:x.position.y=994
    parts[0].visible=not solo
    parts[0].vp.render_target_update_mode=SubViewport.UPDATE_DISABLED if solo else SubViewport.UPDATE_ALWAYS
    parts[1].position=Vector2.ZERO if solo else Vector2(970,177)
    parts[1].size=Vector2(1920,1080) if solo else Vector2(910,533)
    controls.solo.text="Сравнить" if solo else "Только результат"

func refresh():
    if not ready_for_view:return
    var tick=snappedf(frame,.25)
    for s in parts:
        s.hound.clip=clip
        s.sample(tick,false)
    var centre:Vector3=parts[0].root_pos+Vector3.UP*.61
    if view==2:
        var v=parts[1]
        centre=v.heads[v.bind_index["CarpusR"]].lerp(parts[0].heads[v.bind_index["CarpusR"]],.5)
    for s in parts:
        s.place(centre+shift,az,pitch,SIZES[view]*zoom,view>=4)
    controls.play.text="Пауза" if playing else "Пуск"
    controls.bones.add_theme_color_override("font_color",MINT if bones else PALE)
    queue_redraw()
    top.queue_redraw()

func select_view(j:int):
    view=j
    az=YAW[j]
    pitch=PITCH[j]
    zoom=1.
    shift=Vector3.ZERO
    controls.camera.select(j)
    refresh()

func set_clip(id:String):
    clip=id
    controls.clip.select(NAMES.keys().find(clip))
    length=round(book.clips[id].duration*60.)
    frame=0.
    refresh()

func selected(j:int,id:String):
    match id:
        "camera":select_view(j)
        "clip":set_clip(NAMES.keys()[j])
        "speed":speed=RATES[j]

func go(at:float):
    playing=false
    frame=clampf(snappedf(at,.25),0.,length)
    refresh()

func command(id:String):
    match id:
        "bones":bones=not bones
        "solo":
            solo=not solo
            layout()
        "reset":
            bones=false
            solo=false
            layout()
            select_view(0)
        "play":playing=not playing
        "prev":go(frame-1)
        "next":go(frame+1)
        "problem","extend","land":
            set_clip("run")
            go({"problem":20.75,"extend":3.,"land":9.}[id])
    refresh()

func _process(dt):
    if not playing:return
    frame=fmod(frame+dt*60.*speed,length)
    refresh()

func _unhandled_key_input(e):
    if not (e is InputEventKey and e.pressed):return
    var k=e.physical_keycode if e.physical_keycode else e.keycode
    match k:
        KEY_SPACE:command("play")
        KEY_LEFT:go(frame-(.25 if e.shift_pressed else 1.))
        KEY_RIGHT:go(frame+(.25 if e.shift_pressed else 1.))
        KEY_HOME:go(0)
        KEY_END:go(length)
        KEY_B:command("bones")
        KEY_R:command("reset")
        KEY_F:command("solo")
        KEY_ESCAPE:command("reset")
        KEY_1:command("problem")
        KEY_2:command("extend")
        KEY_3:command("land")
        KEY_L:
            warm=not warm
            for s in parts:s.light_profile(warm)
        KEY_UP,KEY_DOWN:
            set_clip(NAMES.keys()[posmod(controls.clip.selected+(1 if k==KEY_DOWN else -1),NAMES.size())])

func _gui_input(e):
    if e is InputEventMouseButton:
        if not e.pressed:
            drag=""
            return
        if not solo and e.position.y>=835 and e.position.y<1000:
            drag="chart"
            go((e.position.x-70.)/1780.*length)
            return
        if not solo and (e.position.y<177. or e.position.y>710.):return
        if e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
            zoom=clampf(zoom*(.86 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1.16),.15,3.)
        elif e.double_click:command("solo")
        elif e.button_index==MOUSE_BUTTON_LEFT:drag="turn"
        elif e.button_index==MOUSE_BUTTON_RIGHT:drag="pan"
        refresh()
    elif e is InputEventMouseMotion:
        if not e.button_mask:drag=""
        if drag=="chart":go((e.position.x-70.)/1780.*length)
        if drag=="turn":
            az-=e.relative.x*.006
            pitch=clampf(pitch+e.relative.y*.006,-.4,1.562)
            refresh()
        if drag=="pan":
            var b=parts[1].cam.basis
            shift+=(b.y*e.relative.y-b.x*e.relative.x)*parts[1].cam.size/parts[1].size.y
            refresh()

func text_at(ctx,x,y,s,pt=20,c=PALE,f=null):
    ctx.draw_string(f if f else font,Vector2(x,y),s,HORIZONTAL_ALIGNMENT_LEFT,-1,pt,c)
func number(x):
    return ("%.1f"%x).replace(".",",")
func timecode():
    return ("%.2f"%snappedf(frame,.25)).replace(".",",")
func _draw():
    if not ready_for_view:return
    draw_rect(Rect2(0,0,1920,1080),BG)
    if solo:return
    text_at(self,40,52,"Гончая",38,PALE,bold)
    text_at(self,220,50,"Правая передняя лапа",27,MINT,bold)
    text_at(self,42,84,"Сгиб запястья   /   0° — звенья на одной прямой",20,MUTED)
    for i in 2:
        var x=40+i*930
        var accent=parts[i].accent
        var numbers=parts[i].angles()
        draw_style_box(card(PANEL,LINE,14),Rect2(x,111,910,602))
        draw_circle(Vector2(x+29,145),6.,accent)
        text_at(self,x+49,154,"Исходник v10" if i==0 else "Новый вынос",25,PALE,bold)
        text_at(self,x+337,153,"Плечо — лапа  "+number(numbers.y)+" см",21,MUTED)
        text_at(self,x+717,153,"Сгиб",21,MUTED)
        text_at(self,x+784,155,number(numbers.x)+"°",30,accent,bold)
    if not film.is_empty():
        text_at(self,808,62,film,30,PALE,bold)
        text_at(self,1562,62,"Кадр  "+timecode(),29,PALE,digits)
        text_at(self,40,787,"Угол сгиба правого запястья за цикл",24,PALE,bold)
        text_at(self,1507,787,"■    Лапа на земле",22,MINT,bold)
        graph()
        text_at(self,42,1040,"Левая передняя лапа, темп бега и точки опоры сохранены.",22,MUTED)
        return
    text_at(self,572,789,"Кадр  "+timecode()+"  /  "+str(int(length)),26,PALE,digits)
    text_at(self,876,787,"60 Гц",20,MUTED)
    graph()
    text_at(self,42,1042,"Пробел — пауза     ·     1–3 — фазы бега     ·     Shift + ← / → — ¼ кадра     ·     F — крупно     ·     ЛКМ — вращение     ·     Колесо — масштаб",20,MUTED)
    text_at(self,1650,1042,"▰   Лапа на земле",21,MINT,bold)

func graph():
    draw_style_box(card(PANEL,LINE),Rect2(40,834,1840,158))
    for phase in book.clips[clip].contacts.FR:
        var u=phase[0]*60./length
        var w=(phase[1]-phase[0])*60./length
        draw_rect(Rect2(70+u*1780,850,w*1780,107),Color(.15,.55,.49,.21))
    for y in [854,904,954]:
        draw_line(Vector2(70,y),Vector2(1850,y),LINE,1.)
    for j in 9:
        var x=70+j/8.*1780
        text_at(self,x-10,980,number(length*j/8.),16,MUTED,digits)
    for i in 2:
        var arc=PackedVector2Array()
        var values=chart[clip][i]
        for j in values.size():
            arc.append(Vector2(70.+1780.*j/(values.size()-1),954.-values[j]*1.18))
        draw_polyline(arc,parts[i].accent,3.,true)
        draw_circle(arc[roundi(frame*4)],5,parts[i].accent,true,-1,true)
    var here=70.+1780.*snappedf(frame,.25)/length
    draw_line(Vector2(here,842),Vector2(here,963),PALE,2,true)
    for level in [0,40,80]:text_at(self,10,960-level*1.18,str(level)+"°",15,MUTED,digits)

func paint(ctx):
    if not ready_for_view:return
    for s in parts:
        if not s.visible:continue
        if bones:
            var points=s.projected(s.heads)
            var rect=Rect2(s.position+Vector2(8,8),s.size-Vector2(16,16))
            var line=[]
            for name_k in ["ScapR","ArmR","RadiusR","CarpusR","PawFR"]:
                line.append(points[s.bind_index[name_k]])
            var tip=s.hound.body.marker("PawFR",Vector3(.158,.024,-.538))
            line.append(s.position+s.cam.unproject_position(tip))
            for i in range(1,line.size()):
                if rect.has_point(line[i-1]) and rect.has_point(line[i]):
                    ctx.draw_line(line[i-1],line[i],Color(.025,.05,.06,.95),7,true)
                    ctx.draw_line(line[i-1],line[i],s.accent,3,true)
            for i in line.size():
                if rect.has_point(line[i]):
                    ctx.draw_circle(line[i],8. if i==3 else 6.,BG,true,-1,true)
                    ctx.draw_circle(line[i],6. if i==3 else 4.,s.accent,true,-1,true)
    if solo:
        ctx.draw_rect(Rect2(0,0,1920,104),Color(.03,.07,.095,.95))
        ctx.draw_rect(Rect2(0,970,1920,110),Color(.03,.07,.095,.95))
        text_at(ctx,41,68,"Правый вынос    /    "+number(parts[1].angles().x)+"°",32,MINT,bold)
        text_at(ctx,584,1031,"Кадр  "+timecode(),25,PALE,digits)
        text_at(ctx,1050,1031,"Пробел — пауза    ·    Стрелки — по кадрам    ·    F — сравнить",22,MUTED)
