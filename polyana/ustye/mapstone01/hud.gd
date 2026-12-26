extends Control
var world
var guide:=false
var help:=false
const GOLD:=Color("eac48b")
const IVORY:=Color("f3ebd8")
const MIST:=Color("b1cdc9")
const INK:=Color("091419e8")
const EDGE:=Color("bdad854d")
var title:=SystemFont.new()
var body:=SystemFont.new()
var keyfont:=SystemFont.new()
var hits:Array=[]
var actions:=[]

func bind(w):
    world=w
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    title.font_names=PackedStringArray(["Georgia","Cambria"])
    body.font_names=PackedStringArray(["Segoe UI","Arial"])
    keyfont.font_names=body.font_names
    keyfont.font_weight=650

func label(p:Vector2,s:String,pt:=18,col:=IVORY,font:Font=null,align:=HORIZONTAL_ALIGNMENT_LEFT,w:float=-1.):
    draw_string(body if not font else font,p,s,align,w,pt,col)

func panel(rect:Rect2):
    draw_rect(rect,INK)
    draw_rect(rect,EDGE,false,1.)

func diamond(at:Vector2,r:float,tint:Color):
    draw_colored_polygon(PackedVector2Array([at+Vector2.UP*r,at+Vector2.RIGHT*r,at+Vector2.DOWN*r,at+Vector2.LEFT*r]),tint)

func map_to(pos:Vector2,height:float)->Vector2:
    return world.cam.unproject_position(Vector3(pos.x,height,pos.y))

func overlay():
    var is_plan:bool=world.mode==world.PLAN
    var line:=PackedVector2Array()
    for c in world.field.paths[world.path_id]:
        var at:Vector2=world.field.center(c)
        line.append(map_to(at,-.8 if is_plan else world.base.height(at)+.05))
    var radius:float=clampf(138./world.span,2.,5.)
    draw_polyline(line,Color("11191cd6"),radius+3.,true)
    draw_polyline(line,Color("f3b35c"),radius,true)
    for p in line:
        draw_circle(p,radius,IVORY)
    for end in [0,-1]:
        var p:=line[end]
        diamond(p,11.,INK)
        diamond(p,8.,GOLD)
    if is_plan:
        for i in 3:
            var v:Vector3=world.members[i]
            var at:=map_to(Vector2(v.x,v.z),-.8)
            draw_circle(at,radius+4.,INK)
            draw_circle(at,radius+1.6,[Color("91dcaa"),Color("92b9fc"),Color("ef8c63")][i])
    # Mark the only exit cut by the sample boundary.
    if world.span>=62.:
        var e:=map_to(Vector2(-35.,-32.5),-.8)
        draw_line(e,e+Vector2(-55.,0.),GOLD,1.5,true)
        label(e+Vector2(-230.,6.),"Край вырезки",17,GOLD,body,HORIZONTAL_ALIGNMENT_RIGHT,164.)

func compass():
    var p:=Vector2(1511,82)
    draw_circle(p,50.,INK)
    draw_arc(p,42.,0.,TAU,90,EDGE,1.5,true)
    for i in 32:
        var r:=Vector2.UP.rotated(TAU*i/32.)
        draw_line(p+r*42.,p+r*(36. if i%4==0 else 39.),GOLD if i%4==0 else EDGE,1.2,true)
    var up:=Vector2.UP.rotated(deg_to_rad(world.angle))
    var side:=up.orthogonal()*6.
    draw_colored_polygon(PackedVector2Array([p+up*23.,p+side,p-side]),GOLD)
    draw_colored_polygon(PackedVector2Array([p-up*23.,p+side,p-side]),Color("567476"))
    label(p+up*32.+Vector2(-9.,5.),"С",14,IVORY,keyfont,HORIZONTAL_ALIGNMENT_CENTER,18.)
    var meter:float=1. if world.span<14. else (5. if world.span<65. else 10.)
    var px:float=meter*size.y/world.span
    var at:=Vector2(1558,789)
    var r:=Rect2(at-Vector2(px+75.,26.),Vector2(px+89.,37.))
    panel(r)
    label(r.position+Vector2(4.,24.),"%d м"%meter,17,IVORY,keyfont,HORIZONTAL_ALIGNMENT_CENTER,60.)
    draw_line(at,at-Vector2(px,0.),IVORY,2.,true)
    for x in [0.,px*.5,px]:
        draw_line(at-Vector2(x,0.),at-Vector2(x,9.),GOLD,2.,true)

func bar():
    actions=[["Tab","Схема" if world.mode!=world.PLAN else "Рельеф",KEY_TAB],
        ["Пробел","Пауза" if world.walking else "Пройти",KEY_SPACE],["M","Путь",KEY_M],
        ["1–5","Камеры",KEY_1],["B","Без отделки" if world.mode!=world.BARE else "С отделкой",KEY_B],
        ["F1","Управление",KEY_F1],["H","Скрыть",KEY_H]]
    hits.clear()
    var total:=0.
    for a in actions:
        var key_width:=keyfont.get_string_size(a[0],HORIZONTAL_ALIGNMENT_LEFT,-1,16).x+18.
        var text_width:=body.get_string_size(a[1],HORIZONTAL_ALIGNMENT_LEFT,-1,18).x
        hits.append(Rect2(total,817.,key_width+text_width+36.,56.))
        total+=hits[-1].size.x
    var left:=roundf((1600.-total)*.5)
    panel(Rect2(left-7.,817.,total+14.,56.))
    for i in hits.size():
        hits[i].position.x+=left
        var rect:Rect2=hits[i]
        var a:Array=actions[i]
        var kw:=keyfont.get_string_size(a[0],HORIZONTAL_ALIGNMENT_LEFT,-1,16).x+18.
        var key:=Rect2(rect.position+Vector2(13.,14.),Vector2(kw,28.))
        if rect.has_point(get_local_mouse_position()):draw_rect(rect,Color("e9be7e18"))
        draw_rect(key,Color("253335"))
        draw_rect(key,EDGE,false,1.)
        label(key.position+Vector2(0.,20.),a[0],16,GOLD,keyfont,HORIZONTAL_ALIGNMENT_CENTER,kw)
        label(key.position+Vector2(kw+9.,20.),a[1])
    var progress:float=world.cursor/world.path_max
    var y:=817.
    draw_line(Vector2(left-7.,y),Vector2(left-7.+(total+14.)*progress,y),GOLD,2.)

func _draw():
    if not world:return
    var schema:bool=world.mode==world.PLAN
    if guide or schema:overlay()
    var route_name:="Обход скалы" if world.path_id==0 else "Вдоль берега"
    var kind:String=["Лёгкие скалы" if world.scatter.simplified else "Камень 02","Схема яруса","Основа"][world.mode]
    var box:=Rect2(32.,29.,376.,115.)
    panel(box)
    draw_line(Vector2(32,29),Vector2(32,144),GOLD,3.)
    label(Vector2(54,56),"Д О Л Я   И С К А Т Е Л Я     /     I   Я Р У С",14,GOLD,keyfont)
    label(Vector2(53,96),"Каменный затон",33,IVORY,title)
    label(Vector2(54,127),"%s    ·    %s"%( [kind,route_name] ),18,MIST)
    if world.walking or world.cargo_seen:
        panel(Rect2(32.,154.,376.,40.))
        var state:="Туда" if world.sign_dir>0 else "Назад с грузом"
        if not world.walking:state="Остановка" if world.cursor>0 else "Вернулись"
        label(Vector2(53,181),state+("    ·    Найден ящик" if world.cargo_seen else ""),17,GOLD)
    if world.span>64.:
        var at:=Vector2(1210,213)
        panel(Rect2(at,Vector2(356,248)))
        label(at+Vector2(21,35),"STRATA    /    3262    /    LYR2",16,GOLD,keyfont)
        label(at+Vector2(21,71),"28 × 38 клеток   ·   шаг 2,5 м",19)
        label(at+Vector2(21,101),"70 × 95 м   ·   эпоха 0",18,MIST)
        for i in 3:
            draw_rect(Rect2(at+Vector2(22,126+26*i),Vector2(15,15)),[Color("cdbfa3"),Color("499fb4"),Color("50646d")][i])
            label(at+Vector2(50,140+26*i),["Суша     322","Вода       78","Скала    664"][i],17)
        label(at+Vector2(21,227),"%d шагов по сетке    ·    %s м"%[world.field.paths[world.path_id].size()-1,str((world.field.paths[world.path_id].size()-1)*world.field.step).replace(".",",")],18,GOLD)
    elif schema:
        panel(Rect2(32.,213.,376.,115.))
        label(Vector2(54,245),"Зерно 3262   ·   шаг 2,5 м",18,GOLD,keyfont)
        label(Vector2(54,276),"%d шагов по сетке    ·    %s м"%[world.field.paths[world.path_id].size()-1,str((world.field.paths[world.path_id].size()-1)*world.field.step).replace(".",",")],18)
        label(Vector2(54,307),"Камень",17,MIST)
        label(Vector2(148,307),"Вода",17,MIST)
        label(Vector2(221,307),"Суша",17,MIST)
        for i in 3:
            draw_line(Vector2(54+[0,94,167][i],315),Vector2(54+[60,135,212][i],315),[Color("50646d"),Color("499fb4"),Color("cdbfa3")][i],4.)
    compass()
    bar()
    if help:
        var at:=Vector2(456.,176.)
        panel(Rect2(at,Vector2(688.,559.)))
        label(at+Vector2(37.,55.),"Управление",32,GOLD,title)
        var rows:=[
            ["Левая кнопка   /   правая","Двигать камеру   /   вращать и наклонять"],
            ["Колесо   /   ← →","Масштаб   /   поворот на 360°"],
            ["1    2    3    4    5","Затон, обход, берег, отряд, вся вырезка"],
            ["Tab   /   B","Схема   /   рельеф без оформления"],
            ["Пробел   /   R","Идти или остановиться   /   другой путь"],
            ["M   /   F","Линия пути   /   следить за отрядом"],
            ["C   /   H","Срез перед отрядом   /   убрать подписи"],
            ["L","Упростить скалы или вернуть детали"],
            ["Home   /   F11","В начало   /   полный экран"],
            ["F1   /   Esc","Закрыть подсказку   /   выйти"]]
        for i in rows.size():
            label(at+Vector2(37,103+i*41),rows[i][0],18,GOLD,keyfont)
            label(at+Vector2(282,103+i*41),rows[i][1],18)
        label(at+Vector2(37,524),"Путь туда и обратно. У двух тупиков нет шага по диагонали.",17,MIST)

func click(p:Vector2)->int:
    for i in hits.size():
        if hits[i].has_point(p):
            if i==3:return KEY_1+world.preset%5
            return actions[i][2]
    return 0
