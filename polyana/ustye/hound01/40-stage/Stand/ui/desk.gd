extends CanvasLayer
## Drawn at 1920x1080 in the same viewport as the study. Custom hit regions
## are shared by the mouse and the viewport input test.
var host
var sheet
var plain=SystemFont.new()
var heavy=SystemFont.new()
var display=SystemFont.new()
var amber=Color("f1bd77")
var paper=Color("f3f0e9")
var muted=Color("bdc6c8")
var line=Color("50606b")
var ink=Color("151d24")
var regions={}
var hover=""
var rail=Rect2(627,982,677,54)

func _ready():
    plain.font_names=PackedStringArray(["Segoe UI","Arial"])
    heavy.font_names=plain.font_names
    heavy.font_weight=650
    display.font_names=PackedStringArray(["Georgia","Cambria","Times New Roman"])
    sheet=Control.new()
    sheet.mouse_filter=Control.MOUSE_FILTER_IGNORE
    add_child(sheet)
    sheet.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    sheet.draw.connect(_compose)

func queue_redraw():
    if sheet:sheet.queue_redraw()

func _input(e):
    if e is InputEventMouseMotion and visible:
        var c=find_command(e.position)
        if c!=hover:
            hover=c
            queue_redraw()

func find_command(point):
    for k in regions:
        if regions[k].has_point(point):return k
    return ""

func fraction(point):
    return clampf((point.x-rail.position.x)/rail.size.x,0.,1.)

func tint(c,alpha):
    var col=c
    col.a=alpha
    return col

func label(x,y,message,px=22,col=null,font=null,width=-1,align=HORIZONTAL_ALIGNMENT_LEFT):
    sheet.draw_string(plain if not font else font,Vector2(x,y),str(message),align,width,px,paper if col==null else col)

func box(rect,fill,r=10,outline=null):
    var panel=StyleBoxFlat.new()
    panel.bg_color=fill
    panel.corner_detail=5
    panel.set_corner_radius_all(r)
    if outline!=null:
        panel.set_border_width_all(1)
        panel.border_color=outline
    sheet.draw_style_box(panel,rect)

func tab(command,x,y,w,h,caption,selected=false,col=null,px=22):
    var rect=Rect2(x,y,w,h)
    regions[command]=rect
    var over=hover==command
    if selected or over:
        box(rect,tint(amber,.19) if selected else Color("ffffff13"),9)
    label(x,y+h*.5+px*.35,caption,px,amber if selected else (paper if over or col==null else col),heavy if selected else plain,w,HORIZONTAL_ALIGNMENT_CENTER)

func mark(x,y,size):
    for i in 3:
        var a=Vector2(x+i*size*.14,y+i*size*.26)
        var points=PackedVector2Array([a,a+Vector2(.025,-.32)*size,a+Vector2(.81,-.85)*size,a+Vector2(.58,-.38)*size])
        sheet.draw_colored_polygon(points,[Color("fff0ce"),amber,Color("bf7840")][i])

func arrow(x,y,sign_x):
    var path=PackedVector2Array([Vector2(x-sign_x*4,y-8),Vector2(x+sign_x*4,y),Vector2(x-sign_x*4,y+8)])
    sheet.draw_polyline(path,paper,2.4,true)

func _compose():
    regions.clear()
    if not host or not host.animal:return
    var width=1920
    var top=tint(Color("101820"),.96)
    var panel=tint(Color("10171e"),.96)
    sheet.draw_rect(Rect2(0,0,width,99),top)
    sheet.draw_line(Vector2(0,98),Vector2(width,98),tint(line,.5))
    mark(48,57,38)
    label(112,42,"Д О Л Я   И С К А Т Е Л Я",16,amber,heavy)
    label(110,80,"Гончая",34,paper,display)
    label(251,77,"Борзые   /   01",19,muted)
    for i in 4:
        tab("mode"+str(i),495+202*i,23,190,53,str(i+1)+"    "+host.MODES[i],i==host.mode,muted,23)
    tab("light",1368,23,228,53,"Факел" if host.field.warm else "Дневной свет",host.field.warm,muted)
    tab("info",1615,23,158,53,"Клавиши",host.show_info,muted)
    tab("clean",1783,23,110,53,"H   Скрыть",false,muted,19)
    if host.mode!=3 and not host.is_elder():
        box(Rect2(42,128,321,57),tint(ink,.89))
        tab("lod",47,132,195,49,"Сетка "+host.lod+"   ·   "+str(host.animal.triangles),false,paper,20)
        tab("map",250,132,109,49,"Карты "+host.maps.to_upper(),false,amber,19)
        sheet.draw_line(Vector2(243,143),Vector2(243,171),line)
        if host.layer:
            box(Rect2(43,193,210,47),ink)
            tab("material",47,194,202,45,"Глина" if host.layer==1 else "Силуэт",true)
    elif host.mode==3:
        box(Rect2(42,128,465,57),tint(ink,.89))
        label(62,164,"Стая   /   "+str(host.crowd)+"    ·    "+host.lod+"    ·    "+host.maps.to_upper(),21,amber,heavy)
        tab("next",371,132,118,49,"Сменить",false,paper,20)
    else:
        box(Rect2(42,128,337,57),tint(ink,.89))
        label(65,164,"Проба переноса   ·   2 клипа",21,amber)
    if host.mode==2 and host.choice_open:
        box(Rect2(386,791,1148,132),panel,15,line)
        label(409,834,"Гончая приготовилась к броску",32,paper,display,1102,HORIZONTAL_ALIGNMENT_CENTER)
        for i in 3:
            tab("answer"+str(i),411+372*i,851,352,55,["Q     Встретить щитом","W     Уйти в сторону","E     Сорвать атаку"][i],true)
    if host.mode==2 and host.action.finished:
        box(Rect2(730,820,460,74),panel,12,line)
        tab("restart",740,830,440,54,"R    Ещё один обмен",true)
    var y=940
    sheet.draw_rect(Rect2(0,y,1920,140),panel)
    sheet.draw_line(Vector2(0,y),Vector2(width,y),line,1.)
    tab("back",34,962,47,51,"")
    arrow(57,988,-1)
    tab("next",463,962,47,51,"")
    arrow(486,988,1)
    label(96,997,host.clip_label(),26,paper,heavy,359)
    label(48,1043,host.detail(),18,muted,plain,535)
    var p=Vector2(562,1003)
    sheet.draw_circle(p,31,amber,true,-1,true)
    regions.play=Rect2(p-Vector2(33,33),Vector2(66,66))
    if host.paused:
        sheet.draw_colored_polygon(PackedVector2Array([p+Vector2(-7,-12),p+Vector2(12,0),p+Vector2(-7,12)]),ink)
    else:
        for x in [-8,3]:sheet.draw_rect(Rect2(p+Vector2(x,-10),Vector2(5,20)),ink)
    var max_t=maxf(.01,host.active_length())
    var progress=clampf(host.timer/max_t,0.,1.)
    var bar=rail.position+Vector2(0.,24.)
    sheet.draw_line(bar,bar+Vector2(rail.size.x,0.),line,4.,true)
    sheet.draw_line(bar,bar+Vector2(rail.size.x*progress,0.),amber,4.,true)
    sheet.draw_circle(bar+Vector2(rail.size.x*progress,0.),7,amber,true,-1,true)
    if host.mode!=2:regions.scrub=rail
    label(625,982,("%04.2f  /  %04.2f с"%[host.timer,max_t]).replace(".",","),18,muted)
    label(625,1045,"Пробел    Пауза       ·       Мышь    Обзор       ·       Колесо    Масштаб",18,muted)
    tab("speed",1331,976,106,58,str(host.SPEEDS[host.speed_id]).replace(".",",")+"×",false,amber,22)
    for i in 3:
        if i==0 and host.mode==3:continue
        tab("view"+str(i),1464+i*137,976,129,58,["Вблизи","16 м","32 м"][i],i==host.view and (i==0 or absf(host.span-host.SIZES[i])<.001),muted)
    if host.show_info:
        box(Rect2(1230,124,645,669),panel,15,line)
        label(1275,178,"Управление",31,amber,display)
        var commands=[
            ["1    2    3    4","Режим стенда"],["←   →","Сменить показ"],["Пробел   /   R","Пауза  /  повтор"],
            ["Запятая   /   Точка","Назад  /  вперёд на один кадр"],["V","Скорость воспроизведения"],
            ["Z    X    C","Вблизи  /  16 м  /  32 м"],["Левая кнопка","Повернуть камеру"],["Правая кнопка","Сместить камеру"],
            ["Колесо","Приблизить до морды"],["G   /   T","Сменить сетку  /  карты"],["F   /   M","Свет  /  материал"],
            ["Q    W    E","Щит  /  отход  /  срыв"],["H   /   F1   /   Esc","Скрыть  /  справка  /  выход"]]
        for i in commands.size():
            label(1276,227+42*i,commands[i][0],20,amber,heavy)
            label(1517,227+42*i,commands[i][1],20,paper)
