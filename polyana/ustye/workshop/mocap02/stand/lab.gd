extends Control
const Actor=preload("res://actor.gd")
const Studio=preload("res://studio.gd")
const Menu=preload("res://menu02.gd")
const Film=preload("res://film.gd")
const Ink=preload("res://ink.gd")
const BG=Color("10181e")
const PLATE=Color("18252e")
const LINE=Color("344650")
const TXT=Color("f1f1e9")
const HINT=Color("a7b9c3")
const AMBER=Color("ffc67a")
const MINT=Color("65debf")
const BAD=Color("ff7c73")
const TINT=[AMBER,MINT]
const PLOT=Rect2(295,795,1566,109)
const TOP=192
const VIEW_H=535
var font=Menu.font("Segoe UI")
var bold=Menu.font("Segoe UI",650)
var mono=Menu.font("Consolas")
var lib
var books={}
var tracks={}
var assessment={}
var clip="run"
var mode="pair"
var method="edge"
var ver="v10"
var layout=1
var frame=20.75
var last=34.
var speed=1
var playing=false
var camera_id=0
var az=PI/2
var pitch=.10
var span=1.75
var pan=Vector3.ZERO
var bones=true
var ghost=false
var warm=false
var inputs=false
var help=false
var side=1
var fields=[]
var versions=[]
var methods=[]
var charts=[]
var method_keys=[]
var buttons={}
var film
var ink
var drag=""
var anim_steps=0

func make_button(id:String,x:float,y:float,w:float,txt:String,tip:String,options:Array=[]):
    var node:Button
    if options.is_empty():
        node=Button.new()
        node.text=txt
        node.pressed.connect(command.bind(id))
    else:
        var opt=OptionButton.new()
        opt.fit_to_longest_item=false
        for item in options:opt.add_item(item)
        opt.item_selected.connect(selected.bind(id))
        opt.get_popup().add_theme_font_override("font",font)
        opt.get_popup().add_theme_font_size_override("font_size",20)
        opt.get_popup().add_theme_constant_override("v_separation",12)
        node=opt
    node.name=id
    node.position=Vector2(x,y)
    node.size=Vector2(w,46)
    node.focus_mode=Control.FOCUS_NONE
    node.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
    node.tooltip_text=tip
    node.add_theme_font_override("font",bold if options.is_empty() else font)
    node.add_theme_font_size_override("font_size",20)
    node.add_theme_color_override("font_color",TXT)
    node.add_theme_color_override("font_hover_color",Color.WHITE)
    node.add_theme_color_override("font_pressed_color",MINT)
    node.add_theme_stylebox_override("normal",Menu.box(PLATE,7,LINE))
    node.add_theme_stylebox_override("hover",Menu.box(Color("304656"),7,Color("668998")))
    node.add_theme_stylebox_override("pressed",Menu.box(Color("234849"),7,MINT))
    add_child(node)
    buttons[id]=node

func mark(id:String,active:bool):
    var node=buttons[id]
    node.add_theme_stylebox_override("normal",Menu.box(Color("203e3e") if active else PLATE,7,MINT if active else LINE))
    node.add_theme_color_override("font_color",MINT if active else TXT)

func _ready():
    lib=Actor.read_json("res://data/index.json")
    assessment=Actor.read_json("res://data/flags.json")
    for v in lib:books[v]=Actor.read_json("res://Hound/"+v+".json")
    for i in 2:fields.append(null)
    film=Film.new()
    film.position=Vector2(24,TOP)
    film.size=Vector2(1872,VIEW_H)
    add_child(film)
    ink=Ink.new()
    ink.lab=self
    ink.mouse_filter=Control.MOUSE_FILTER_IGNORE
    ink.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    add_child(ink)
    make_button("v10",365,21,89,"v10","Прежний вынос")
    make_button("v11",460,21,89,"v11","Правка правой лапы")
    make_button("clip",567,21,259,"","Исходное движение",Menu.NAMES.values())
    make_button("layout",842,21,268,"","Кого сравнить",Menu.LAYOUTS)
    make_button("camera",1126,21,204,"","Ракурс двух камер",Menu.ANGLES)
    make_button("bones",1346,21,133,"Кости","B  Показать цепь передней лапы")
    make_button("film",1495,21,247,"Входные кадры","I  Снимки камер и измерения сети")
    make_button("help",1758,21,138,"Справка","H  Управление и обозначения")
    make_button("play",25,953,140,"Пуск","Пробел")
    make_button("prev",177,953,77,"−1","Стрелка влево, с Shift — четверть кадра")
    make_button("next",266,953,77,"+1","Стрелка вправо, с Shift — четверть кадра")
    make_button("rate",355,953,108,"","Темп",Menu.LEGENDS)
    make_button("leg",477,953,170,"Лапа R","L  Сменить анатомическую сторону")
    make_button("f1",680,953,221,"1   Сгиб  20,75","Кадр, отмеченный автором")
    make_button("f2",913,953,204,"2   Вынос  3","Перед касанием")
    make_button("f3",1129,953,216,"3   Касание  9","Первое касание справа")
    make_button("peak",1380,953,246,"Пик ошибки","Наибольшее отклонение центра сустава справа")
    make_button("reset",1638,953,258,"Вернуть ракурс","R  Отменить поворот, сдвиг и масштаб")
    make_button("mode",1196,110,321,"","Камеры и доступные измерения",Menu.MODES.values())
    make_button("method",1530,110,350,"","Метод восстановления",Menu.METHODS.values())
    refresh()

func refresh():
    last=float(books[ver].clips[clip].root.size()-1)
    frame=clampf(frame,0.,last)
    var ids=lib[ver].cases[mode][clip].offset
    method_keys.clear()
    buttons.method.clear()
    for key in Menu.METHODS:
        if ids.has(key):
            method_keys.append(key)
            buttons.method.add_item(Menu.METHODS[key])
    if not method in method_keys:method="joint"
    versions=["v10","v11"] if layout in [1,2] else [ver,ver]
    methods=["ref",method]
    if layout==1:methods=[method,method]
    if layout==2:methods=["ref","ref"]
    if layout==3:methods=["stock" if method!="stock" else "joint",method]
    charts.clear()
    for i in 2:
        var v=versions[i]
        if fields[i]==null or fields[i].hound.ver!=v:
            if fields[i]!=null:fields[i].queue_free()
            var f=Studio.new()
            add_child(f)
            move_child(f,0)
            f.position=Vector2(24+946*i,TOP)
            f.size=Vector2(926,VIEW_H)
            f.setup(lib[v],books[v],TINT[i])
            fields[i]=f
        var f=fields[i]
        f.hound.load_track(clip,mode,methods[i])
        f.light_profile(warm)
        var code=v+"/"+clip
        if not tracks.has(code):
            tracks[code]=Actor.read_json("res://data/"+code+".json")
        charts.append(tracks[code].ref if methods[i]=="ref" else tracks[code][mode][methods[i]])
    refresh_controls()
    update_pose()

func refresh_controls():
    mark("bones",bones if not inputs else film.markers)
    buttons.bones.text="Метки" if inputs else "Кости"
    mark("film",inputs)
    buttons.film.text="К моделям" if inputs else "Входные кадры"
    mark("help",help)
    for v in ["v10","v11"]:mark(v,v==ver and (layout not in [1,2] or inputs))
    buttons.play.text="Пауза" if playing else "Пуск"
    buttons.play.add_theme_stylebox_override("normal",Menu.box(MINT))
    buttons.play.add_theme_stylebox_override("hover",Menu.box(Color("9aefd9")))
    buttons.play.add_theme_color_override("font_color",BG)
    buttons.play.add_theme_color_override("font_hover_color",BG)
    buttons.leg.text="Лапа R" if side==1 else "Лапа L"
    buttons.layout.select(layout)
    buttons.mode.select(Menu.MODES.keys().find(mode))
    buttons.clip.select(Menu.NAMES.keys().find(clip))
    buttons.method.select(method_keys.find(method))
    buttons.rate.select(speed)
    buttons.camera.set_item_text(5,"Крупно R" if side==1 else "Крупно L")
    buttons.camera.select(camera_id)
    buttons.method.disabled=layout==2
    for b in ["f1","f2","f3"]:buttons[b].visible=clip=="run"
    buttons.peak.disabled=layout==2
    buttons.camera.disabled=inputs
    buttons.reset.disabled=inputs
    film.visible=inputs
    for f in fields:f.visible=not inputs
    ink.queue_redraw()
    queue_redraw()

func selected(i:int,id:String):
    match id:
        "camera":set_camera(i)
        "rate":speed=i
        "layout":layout=i
        "method":method=method_keys[i]
        "mode":mode=Menu.MODES.keys()[i]
        "clip":
            clip=Menu.NAMES.keys()[i]
            frame=20.75 if clip=="run" else 0.
            playing=false
    help=false
    refresh()

func set_camera(i:int):
    camera_id=i
    pan=Vector3.ZERO
    az=deg_to_rad([90.,128.,-90.,180.,90.,90.,125.,125.][i])
    pitch=deg_to_rad([5.,12.,5.,8.,88.,5.,43.,43.][i])
    span=[1.75,1.94,1.75,1.98,1.8,.99,16.,32.][i]

func command(id:String):
    if id!="help":help=false
    match id:
        "v10","v11":
            ver=id
            if layout in [1,2]:layout=0
        "film":inputs=not inputs
        "bones":
            if inputs:film.markers=not film.markers
            else:bones=not bones
        "help":
            help=not help
            playing=false
        "play":
            if frame>=last:frame=0.
            playing=not playing
            if not playing:frame=roundf(frame*4.)*.25
        "prev","next":
            go(frame+(-1 if id=="prev" else 1))
            return
        "leg":side=1-side
        "reset":set_camera(0)
        "f1","f2","f3":
            if clip!="run":
                clip="run"
                refresh()
            side=1
            go({"f1":20.75,"f2":3.,"f3":9.}[id])
            return
        "peak":
            if layout!=2:
                var e=charts[1].err
                go(e.find(e.max())*.25)
            return
    refresh()

func go(f:float):
    playing=false
    frame=clampf(f,0.,last)
    refresh_controls()
    update_pose()

func update_pose():
    if inputs:film.setup(ver,clip,mode,frame)
    for f in fields:f.sample(frame,ghost and f==fields[1] and methods[1]!="ref")
    var centre=fields[0].root_pos+Vector3(0,.66,0)
    if clip.begins_with("leap"):
        centre.y=maxf(.66,fields[0].heads[1].y-.13)
    if camera_id==5:
        centre=Vector3.ZERO
        var root_id=16 if side==1 else 11
        for f in fields:
            centre+=(f.heads[root_id]+f.heads[root_id+3])*.25
    var angle=az+PI if camera_id==5 and side==0 else az
    for f in fields:f.place(centre+pan,angle,pitch,span,camera_id>=6)
    ink.queue_redraw()
    queue_redraw()

func advance(dt:float):
    if not playing:return
    var u=frame+dt*60.*Menu.SPEEDS[speed]
    frame=fposmod(u,last) if u>last else u
    anim_steps+=1
    update_pose()

func _process(dt):
    advance(minf(.1,dt))

func example(k:int):
    inputs=false
    help=false
    ghost=false
    playing=false
    side=1
    bones=true
    layout=0
    ver="v11"
    mode="pair"
    method="edge"
    clip="run"
    frame=20.75
    set_camera(0)
    match k:
        4:layout=1
        5:
            clip="leapLeft360"
            frame=27.5
            method="stock"
            bones=false
            set_camera(1)
        6,7:
            frame=8.75
            mode="pair" if k==6 else "budget"
            set_camera(5)
        8:
            layout=1
            mode="trio"
            frame=3.
    refresh()

func _input(e):
    if e is InputEventKey and e.pressed:
        if e.echo and not e.keycode in [KEY_LEFT,KEY_RIGHT]:return
        match e.keycode:
            KEY_SPACE:command("play")
            KEY_F4:example(4)
            KEY_F5:example(5)
            KEY_F6:example(6)
            KEY_F7:example(7)
            KEY_F8:example(8)
            KEY_1:command("f1")
            KEY_2:command("f2")
            KEY_3:command("f3")
            KEY_LEFT:go(frame-(.25 if e.shift_pressed else 1.))
            KEY_RIGHT:go(frame+(.25 if e.shift_pressed else 1.))
            KEY_HOME:go(0)
            KEY_END:go(last)
            KEY_B:command("bones")
            KEY_I:command("film")
            KEY_L:command("leg")
            KEY_R:command("reset")
            KEY_V:command("v11" if ver=="v10" else "v10")
            KEY_C:selected((camera_id+1)%Menu.ANGLES.size(),"camera")
            KEY_M:selected((method_keys.find(method)+1)%method_keys.size(),"method")
            KEY_TAB:selected((layout+1)%4,"layout")
            KEY_P:command("peak")
            KEY_H,KEY_F1:command("help")
            KEY_G:
                ghost=not ghost
                update_pose()
            KEY_T:
                if inputs:film.ideal=not film.ideal
                else:warm=not warm
                refresh()
            KEY_ESCAPE:
                if help:command("help")
                elif inputs:command("film")
                else:go(frame)
            _:return
        get_viewport().set_input_as_handled()
        return
    if e is InputEventMouseButton:
        if not e.pressed:
            drag=""
            return
        var p=e.position
        if help and p.y>=TOP:
            command("help")
            get_viewport().set_input_as_handled()
            return
        if PLOT.grow(12.).has_point(p) and e.button_index==MOUSE_BUTTON_LEFT:
            drag="time"
            go(roundf((p.x-PLOT.position.x)/PLOT.size.x*last*4.)*.25)
        elif p.y>TOP and p.y<TOP+VIEW_H and not inputs:
            match e.button_index:
                MOUSE_BUTTON_LEFT:drag="turn"
                MOUSE_BUTTON_RIGHT:drag="pan"
                MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN:
                    span=clampf(span*(.88 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1./.88),.22,40.)
                    update_pose()
    if e is InputEventMouseMotion and drag!="":
        if drag=="time":
            go(roundf((e.position.x-PLOT.position.x)/PLOT.size.x*last*4.)*.25)
            return
        if drag=="turn":
            az-=e.relative.x*.007
            pitch=clampf(pitch+e.relative.y*.007,-1.45,1.52)
        if drag=="pan":
            var b=fields[0].cam.global_transform.basis
            pan+=(b.y*e.relative.y-b.x*e.relative.x)*span/VIEW_H
        update_pose()

func label_text(canvas,p:Vector2,s:String,sz:int,col:Color=TXT,face=null):
    canvas.draw_string(font if face==null else face,p,s,HORIZONTAL_ALIGNMENT_LEFT,-1,sz,col)

func fmt(n:float,digits:int=1)->String:
    return (("%.2f" if digits==2 else "%.1f")%n).replace(".",",")

func _draw():
    draw_rect(Rect2(0,0,1920,1080),BG)
    if charts.size()!=2:return
    label_text(self,Vector2(26,53),"Гончая",38,TXT,bold)
    label_text(self,Vector2(180,51),"MoCap 02",24,MINT,mono)
    draw_line(Vector2(24,87),Vector2(1896,87),LINE,1.)
    var info=Menu.INFO[methods[1]]
    if inputs:info="Цветные области на той же сетке. Крестики эталона можно включить клавишей T."
    if inputs and mode in ["perfect","occ"]:info="Точки эталона. Красным отмечены закрытые места, попавшие в расчёт."
    var title=Menu.NAMES[clip]+"    /    "+Menu.LAYOUTS[layout]
    if clip=="run" and not inputs:
        var status=[]
        for i in 2:
            var id="native/ref" if methods[i]=="ref" else mode+"/"+methods[i]
            var hit=assessment[id][versions[i]]
            status.append("нет пары" if hit==null else ("без флага" if hit=="-" else hit+" короче"))
        var notice="Проверка выноса     "+status[0]+"   /   "+status[1]
        label_text(self,Vector2(650,127),notice,20,AMBER if "короче" in notice else HINT)
    if inputs:title="Входные кадры     /     "+Menu.NAMES[clip]+"     /     "+ver
    label_text(self,Vector2(26,128),title,28,TXT,bold)
    label_text(self,Vector2(27,163),info,20,HINT)
    var tick=clampi(roundi(frame*4.),0,charts[0].angle.size()-1)
    label_text(self,Vector2(26,776),"Кадр  "+fmt(tick/4.,2)+" / "+str(int(last)),22,TXT,bold)
    label_text(self,Vector2(26,817),"Запястье "+("R" if side==1 else "L"),21,HINT)
    for i in 2:
        var y=851+39*i
        draw_circle(Vector2(35,y-8),6,TINT[i])
        var key=versions[i] if layout in [1,2] else ("Слева" if i==0 else "Справа")
        label_text(self,Vector2(54,y),key,20,TINT[i])
        label_text(self,Vector2(149,y),fmt(charts[i].angle[tick][side])+"°",24,TXT,mono)
    draw_plot(tick)
    if clip!="run":
        label_text(self,Vector2(688,984),"Клик по графику выбирает фазу.  Shift + стрелки дают шаг ¼ кадра.",19,HINT)
    var note="ЛКМ  поворот     ПКМ  сдвиг     Колесо  масштаб     Пробел  пуск     ← →  кадр     Shift  ×¼     V  версия     I  снимки     G  наложение     T  свет"
    if inputs:note="Видимость проверена отдельно по глубине поверхности. Между ключами показан ближайший снимок."
    if inputs and mode in ["perfect","occ"]:note="Эталонные проекции по исходным костям. В этом режиме распознаватель не используется."
    label_text(self,Vector2(26,1045),note,19,HINT)
    if not inputs:
        var status="240 Гц    ·    "+("тёплый свет" if warm else "студийный свет")
        label_text(self,Vector2(1578,1045),status,18,HINT)

func draw_plot(tick:int):
    var vals=[charts[0].angle,charts[1].angle]
    var ymax=90.
    for arr in vals:
        for v in arr:ymax=maxf(ymax,ceilf(v[side]/30.)*30.)
    var left=PLOT.position.x
    var top=PLOT.position.y
    var w=PLOT.size.x
    var h=PLOT.size.y
    var count=vals[0].size()
    label_text(self,Vector2(left,771),"Сгиб запястья, °",19,TXT,bold)
    label_text(self,Vector2(left+297,771),"Справа · макс. ошибка центров  "+fmt(charts[1].err[tick])+" мм" if layout!=2 else "Два исходных клипа",19,HINT)
    label_text(self,Vector2(left+945,771),"Пересечение",18,BAD)
    label_text(self,Vector2(left+1120,771),"Сильный сгиб",18,AMBER)
    label_text(self,Vector2(left+1365,771),"Диагностика лапы",17,HINT)
    for i in 3:
        var y=top+h*i/2.
        draw_line(Vector2(left,y),Vector2(left+w,y),LINE,1.)
        label_text(self,Vector2(left-44,y+6.),str(int(ymax*(1.-.5*i))),16,HINT,mono)
    for k in range(0,int(last)+1,5 if last<70 else 10):
        var x=left+w*k/last
        draw_line(Vector2(x,top),Vector2(x,top+h),Color(LINE,.48),1.)
        label_text(self,Vector2(x-7,941),str(k),16,HINT,mono)
    for i in 2:
        var curve=PackedVector2Array()
        for k in count:
            var x=left+w*k/(count-1.)
            curve.append(Vector2(x,top+h-h*vals[i][k][side]/ymax))
            var mask=int(charts[i].flags[k][side])
            if mask!=0:
                draw_rect(Rect2(x,top+h+4+i*6,w/count+1,4),BAD if mask&3 else AMBER)
        draw_polyline(curve,TINT[i],4. if i==0 else 2.5,true)
        draw_circle(curve[tick],6. if i==0 else 4.,TINT[i])
    var ux=left+w*frame/last
    draw_line(Vector2(ux,top-5),Vector2(ux,top+h+17),TXT,1.5,true)
    draw_circle(Vector2(ux,top-5),4.,TXT)

func paint(canvas):
    if fields[0]==null or charts.size()!=2:return
    var tick=clampi(roundi(frame*4.),0,charts[0].angle.size()-1)
    if not inputs:
        for i in 2:
            var f=fields[i]
            var left=f.position.x
            var y=f.position.y
            var title=versions[i]+"    "+("Исходник" if methods[i]=="ref" else Menu.METHODS[methods[i]])
            canvas.draw_rect(Rect2(left,y,f.size.x,50),Color("10181eda"))
            canvas.draw_rect(Rect2(left,y,5,50),TINT[i])
            label_text(canvas,Vector2(left+21,y+34),title,25,TINT[i],bold)
            var gain="Плечо — пальцы   "+fmt(charts[i].reach[tick][side]/10.)+" см"
            label_text(canvas,Vector2(left+609,y+33),gain,20,TXT)
            if bones:
                var first=16 if side==1 else 11
                var q=f.projected(f.heads)
                var margin=Rect2(f.position+Vector2(3,53),f.size-Vector2(6,56))
                var chain=PackedVector2Array()
                for j in range(first,first+4):chain.append(q[j])
                for j in 3:
                    if margin.has_point(chain[j]) and margin.has_point(chain[j+1]):
                        canvas.draw_line(chain[j],chain[j+1],Color("10181ed0"),6.,true)
                        canvas.draw_line(chain[j],chain[j+1],TINT[i],3.,true)
                for j in 4:
                    if not margin.has_point(chain[j]):continue
                    canvas.draw_circle(chain[j],7.,BG)
                    canvas.draw_circle(chain[j],4.,TINT[i])
                var p=chain[2]
                if margin.has_point(p):
                    canvas.draw_arc(p,11.,0.,TAU,32,TINT[i],2.,true)
                    var box=Vector2(clampf(p.x+32,left+10,left+780),clampf(p.y-44,y+58,y+VIEW_H-52))
                    canvas.draw_line(p,box+Vector2(3,19),TINT[i],1.2,true)
                    canvas.draw_style_box(Menu.box(Color("10181eec"),6),Rect2(box,Vector2(122,38)))
                    label_text(canvas,box+Vector2(10,27),("R " if side==1 else "L ")+fmt(charts[i].angle[tick][side])+"°",21,TINT[i],bold)
            var mask=int(charts[i].flags[tick][side])
            if mask!=0:
                var text=("Сетка и сгиб" if mask&4 else "Пересечение сетки") if mask&3 else "Сильный сгиб"
                canvas.draw_style_box(Menu.box(Color("25171eef"),6),Rect2(left+14,y+VIEW_H-54,237,40))
                label_text(canvas,Vector2(left+27,y+VIEW_H-27),text,20,BAD if mask&3 else AMBER,bold)
    if help:
        canvas.draw_rect(Rect2(24,TOP,1872,VIEW_H),Color("10181efc"))
        label_text(canvas,Vector2(63,254),"Как читать сравнение",32,TXT,bold)
        var lines=[
            "v10 — прежний бег, v11 — правка правой лапы. В четырёх остальных движениях исходные позы совпадают.",
            "Tab меняет пару. «Два метода» ставит слева Video2Rig. Если выбран он сам, слева будет совместный расчёт.",
            "I показывает снимки без подсказок из анимации. B скрывает точки, T добавляет эталон. В анфас правая лапа слева на экране.",
            "Линии графика и две полосы под ними идут в порядке окон. Красный означает пересечение проверяемой сетки передней лапы.",
            "Янтарный означает сильный двойной сгиб. Для точного угла остановите движение и пройдите четверти кадра с Shift.",
            "Режимы «Эталон» получают идеальные проекции. Контуры используют ещё и цветные кадры. Это разные условия опыта.",
            "C меняет ракурс, M — метод, P — пик ошибки, L — сторону. Home и End переходят к границам клипа.",
            "F4 — два бега. F5 — срыв в обороте. F6 и F7 — касание с двух и трёх видов. F8 — вынос из GLB. H — вернуться."
        ]
        for i in lines.size():label_text(canvas,Vector2(65,311+i*52),lines[i],23,TXT if i%2==0 else HINT)
