extends "res://field.gd"
var show_notes=true
var show_road=true
var closeup=false
var hatches=PackedVector2Array()
var ink=Color("4a301c")
var map_centre=Vector2.ZERO
var map_image
var map_box=Rect2()
var map_extent=Rect2()
var marks=[]

func sheet_header():
    fade(0,0,W,H,Color("080e0cc7"),Color("050807ed"))
    folio(Rect2(54,48,1492,807))
    seal(117,113,26.)
    text({"bag":"Поклажа","map":"Карта капитана","hero":"Лист искателя","help":"Памятка"}[sheet],169,127,37,CREAM,SERIF)
    for i in 4:
        var k=["map","bag","hero","help"][i]
        button(k,["M   Карта","I   Поклажа","C   Искатель","F1   Помощь"][i],Rect2(700+186*i,89,174,48),"","primary" if sheet==k else "normal",true,19)
    cross("close",1485,112)
    rule(90,165,1420)

func roster():
    for k in 6:
        var x=117+k*105
        var rect=Rect2(x,206,93,92)
        var over=hit("face"+str(k),rect,Battle.PEOPLE[k])
        panel(rect.grow(2),INK,PERSON[k] if k==selected or over else THREAD)
        portrait(k,rect.grow(-3))
        if selected==k:jewel(x+46,201,6,PERSON[k])
        text(Battle.PEOPLE[k],x+46,325,20,PERSON[k] if k==selected else CREAM,BOLD,.5,99)

func hero_page():
    roster()
    var i=selected
    var tint=PERSON[i]
    var box=Rect2(112,365,301,427)
    panel(box.grow(3),INK,tint)
    portrait(i,box)
    caps(ledger.ROLES[i],451,404,tint,16,0,320)
    text(Battle.PEOPLE[i],450,464,45,CREAM,SERIF)
    var hp=roundi(ledger.max_hp(i)*(1.-ledger.state.injury[i]/100.)) if game.town else int(trip.b.heroes[i].hp)
    text("Здоровье  %d / %d"%[hp,ledger.max_hp(i)],451,520,21,MINT,BOLD)
    text("Удар  %d    ·    %.1f м"%[Battle.POWER[i],Battle.REACH[i]],451,558,21,CREAM,BOLD)
    para(ledger.STORIES[i],451,622,312,21,MUTED,TEXT,29,6)
    line(795,209,795,800)
    caps("Приёмы",844,227,tint)
    for k in 2:
        var y=276+k*103
        tag("QE"[k],844,y-19,32,tint)
        text(Battle.SKILLS[i][k],895,y,24,CREAM,SERIF)
        para(SKILL_TEXT[i][k],845,y+34,620,19,MUTED,TEXT,25,2)
    rule(844,470,623)
    caps("На искателе",844,520,tint)
    for k in 6:
        var idx=ledger.OUTFITS[i][k]
        var x=843+105*k
        panel(Rect2(x,551,94,94),INK,THREAD)
        gear_tex(idx,Rect2(x+4,555,86,86))
        text(ledger.EQUIP[idx],x+47,674,16,CREAM,BOLD,.5,100)
    if game.town:
        button("cargo","Общая поклажа",Rect2(844,735,618,54))
    else:
        button("control","Взять под управление",Rect2(844,735,618,54),"","green",hp>0 and i!=trip.b.worker)

func inventory_page():
    var bag=ledger.state.cargo if game.town else trip.bag
    var amount=ledger.burden(bag)
    var limit=ledger.capacity() if game.town else trip.limit
    caps("Находки отряда",111,228)
    text("%d кг  /  %d     ·     %d л  /  %d"%[amount.x,limit.x,amount.y,limit.y],764,228,21,MINT,BOLD,1)
    var idx=0
    for k in ledger.GOODS:
        var y=262+idx*91
        var item=ledger.GOODS[k]
        var have=bag.get(k,0)
        var r=Rect2(109,y,653,79)
        var over=hit("item_"+k,r)
        panel(r,Color("27312b") if k==inv_id else Color("161f1d"),BRASS if over or k==inv_id else DIM)
        item_image(item[1],Rect2(122,y+5,68,68),Color.WHITE if have else Color("706961"))
        text(item[0],219,y+36,23,CREAM if have else MUTED,SERIF)
        text("%d кг    ·    %d л    ·    %d м."%[item[2],item[3],item[4]],219,y+63,17,FAINT,BOLD)
        text("× "+str(have),729,y+49,25,CREAM if have else FAINT,BOLD,1)
        idx+=1
    text("На весах    %d м."%ledger.price(bag),113,766,25,BRASS,SERIF)
    line(801,204,801,809)
    var item=ledger.GOODS[inv_id]
    panel(Rect2(848,212,191,191),INK,THREAD)
    item_image(item[1],Rect2(855,219,177,177))
    text(item[0],1071,251,31,CREAM,SERIF,0,395)
    para(item[5],1072,300,390,21,MUTED,TEXT,28,5)
    rule(846,449,632)
    caps("В походе",850,496)
    for i in 5:
        var x=848+i*128
        item_image([4,5,6,10,8][i],Rect2(x,526,103,103))
        text(["100 м","Кайло","Фонарь","Ткань × "+str(3+ledger.state.medic+int(ledger.state.aided) if game.town else trip.meds),"Вода"][i],x+52,656,18,MUTED,BOLD,.5,117)
    if game.town:
        button("wear","Личные вещи и приёмы",Rect2(848,736,625,55))
    else:
        button("drop","Оставить одну у ног",Rect2(848,736,327,55),"Можно снова подобрать в этом походе","red",bag.has(inv_id))
        button("wear","Личные вещи",Rect2(1193,736,280,55))

func plot(p):
    return map_box.position+(p-map_extent.position)*map_box.size/map_extent.size

func flag_map():
    if game.town:return
    var g=game.g
    var q=map_extent.position+(mouse-map_box.position)*map_extent.size/map_box.size
    var cell=g.index(q)
    if not trip.visited.has(str(cell)):
        feedback("Сначала осмотрите это место.")
        return
    trip.flag=Vector2.INF if trip.flag.distance_to(q)<map_extent.size.x*.019 else g.center(cell)
    trip.guide=true
    feedback("Личная метка снята." if not trip.flag.is_finite() else "Компас укажет на вашу метку. Нажмите V, чтобы снять её.")

func prepare_map():
    var g=game.g
    var visited=ledger.state.tracks if game.town else trip.visited
    var notes=ledger.state.notes if game.town else trip.notes
    var bounds=Rect2(g.places.mouth,Vector2(1,1))
    for k in visited:bounds=bounds.expand(g.center(int(k)))
    var box=Rect2(102,205,886,585)
    var s=maxf(160./886.,maxf((bounds.size.x+35.)/box.size.x,(bounds.size.y+40.)/box.size.y))
    map_box=box
    map_centre=g.places.mouth if game.town else trip.hero().pos
    if closeup:
        s=.135
        map_extent=Rect2(map_centre-box.size*s*.5,box.size*s)
    else:
        map_extent=Rect2(bounds.get_center()-box.size*s*.5,box.size*s)
    var crop=Rect2i((map_extent.position/g.scale_m).floor(),(map_extent.size/g.scale_m).ceil())
    map_extent=Rect2(Vector2(crop.position)*g.scale_m,Vector2(crop.size)*g.scale_m)
    var region=Image.create_empty(crop.size.x,crop.size.y,false,Image.FORMAT_RGBA8)
    region.fill(Color("a6876000"))
    hatches.clear()
    var colors=[Color("48301bdd"),Color("e7cd99c2"),Color("426f79ed"),Color("372823ed"),Color("654355dc"),Color("a3592aff")]
    for k in visited:
        var cell=int(k)
        if cell<0 or cell>=g.w*g.h:continue
        var xy=Vector2i(cell%g.w,floori(cell/float(g.w)))
        if not crop.has_point(xy):continue
        var kind=int(visited[k])
        var noise=sin(cell*17.84)*.058
        var tint=colors[kind]
        if kind==1:tint=tint.lightened(noise)
        region.set_pixelv(xy-crop.position,tint)
        if kind in [0,2,3,4]:
            var origin=plot(g.center(cell))
            if box.grow(-8.).has_point(origin):
                var d=Vector2(3.2,0.) if kind==2 else Vector2(2.,-3.6)
                hatches.append(origin-d)
                hatches.append(origin+d)
    region.resize(886,585,Image.INTERPOLATE_CUBIC)
    map_image=ImageTexture.create_from_image(region)
    marks.clear()
    var charges=ledger.state.spent if game.town else trip.spent
    for f in g.info.finds:
        if notes.has(f.id):
            var spent=charges.get(f.id,-2)>=ledger.state.sorties-1
            marks.append([plot(g.vec(f.p)),f.id,notes[f.id],spent,f.district])

func compass_rose(origin):
    var black=Color("422b17")
    draw_circle(origin,29,black,false,1.,true)
    draw_circle(origin,24,black,false,.8,true)
    for k in 8:
        var v=Vector2.UP.rotated(k*PI/4.)
        var p=origin+v*(36. if k%2==0 else 21.)
        var m=origin+v.orthogonal()*5.
        var n=origin-v.orthogonal()*5.
        draw_colored_polygon(PackedVector2Array([p,origin,m]),black)
        draw_colored_polygon(PackedVector2Array([p,origin,n]),Color("d3b479"))
    text("С",origin.x,origin.y-39,15,black,BOLD,.5)

func map_page():
    var g=game.g
    var box=map_box
    panel(box.grow(5),INK,BRASS)
    draw_texture_rect(parchment,box,false,Color("beab90"))
    draw_texture_rect(map_image,box,false)
    if not game.town:hit("pin",box)
    if not hatches.is_empty():draw_multiline(hatches,Color("37251987"),1.,true)
    var inside=box.grow(-8)
    if not game.town and show_road and trip.footsteps.size()>1:
        var pts=PackedVector2Array()
        for q in trip.footsteps:
            var at=plot(q)
            if inside.has_point(at):pts.append(at)
            else:
                if pts.size()>1:draw_polyline(pts,Color("a5361e"),2.6,true)
                pts.clear()
        if pts.size()>1:draw_polyline(pts,Color("a5361e"),2.6,true)
    var p=plot(g.places.mouth)
    if inside.has_point(p):
        jewel(p.x,p.y,8,INK)
        jewel(p.x,p.y,5,BRASS)
        text("Подъём",clampf(p.x,167,920),maxf(242,p.y-17),19,CREAM,BOLD,.5,129,true)
    var visited=ledger.state.tracks if game.town else trip.visited
    var labels={"bridge":"Настил","high":"Дозор","hall":"Большой зал","pit":"Провал","first":"Караул","bank":"Озеро"}
    for id in labels:
        if not visited.has(str(g.index(g.places[id]))):continue
        var at=plot(g.places[id])
        if not box.grow(-38.).has_point(at):continue
        draw_circle(at,5.,ink)
        draw_circle(at,2.,BRASS)
        if closeup or map_extent.size.x<650 or mouse.distance_to(at)<24:
            text(labels[id],clampf(at.x,185,900),at.y-15,17,CREAM,ITALIC,.5,150,true)
    compass_rose(Vector2(921,280))
    var unit=10 if map_extent.size.x<260 else 50 if map_extent.size.x<730 else 100
    var len_m=box.size.x*unit/map_extent.size.x
    line(130,759,130+len_m,759,ink,2.)
    for k in 3:line(130+len_m*k/2.,754,130+len_m*k/2.,764,ink,2.)
    text(str(unit)+" м",133+len_m,744,17,ink,BOLD,1)
    if show_notes:
        for mark in marks:
            var at=mark[0]
            if not inside.has_point(at):continue
            var tint={"chip":"ffeea1","iron":"ae502a","rare":"50d2b2","mica":"b3a996"}[mark[2]]
            jewel(at.x,at.y,7,INK)
            jewel(at.x,at.y,5,Color(tint),not mark[3])
            if mouse.distance_to(at)<14:hint=mark[4]+"    ·    "+trip_prize(mark[2])+("    ·    Выбрано" if mark[3] else "")
    if not game.town:
        for h in trip.b.heroes:
            var at=plot(h.pos)
            if not box.has_point(at):continue
            draw_circle(at,5.,INK)
            draw_circle(at,3.,PERSON[h.id])
        var active=plot(trip.hero().pos)
        draw_circle(active,11.,INK,false,2.,true)
        draw_circle(active,14.,BRASS,false,1.3,true)
        var v=trip.hero().face
        var perp=v.orthogonal()
        draw_colored_polygon(PackedVector2Array([active+v*24.,active+v*12.+perp*6.,active+v*12.-perp*6.]),INK)
        if trip.flag.is_finite():
            var q=plot(trip.flag)
            if box.grow(-20.).has_point(q):
                line(q.x,q.y,q.x,q.y-18.,INK,2.)
                draw_colored_polygon(PackedVector2Array([q-Vector2(0,20),q-Vector2(-13,15),q-Vector2(0,10)]),Color("ad2d1f"))
    if log_view and not game.town:journal()
    else:
        caps("Записи отряда",1041,237)
        text(Work.TASKS[ledger.state.path_id],1041,292,32,CREAM,SERIF)
        para(Work.GUIDES[ledger.state.path_id],1042,339,428,21,MUTED,TEXT,29,4)
        for k in 4:
            var title=["Фитилёк","Коса","Слюда","Крошка"][k]
            var x=1049+(k%2)*210
            var y=489+floori(k/2.)*47
            jewel(x,y-6,6,Color(["50d2b2","ae502a","b3a996","ffeea1"][k]))
            text(title,x+19,y,20,CREAM,BOLD)
    text("Колесо   Масштаб     ЛКМ   Своя метка" if not game.town else "Знакомые места прошлых вылазок",1041,584,19,MINT,BOLD,0,426)
    button("marks","Находки",Rect2(1040,612,205,47),"Выработанные жилы отмечены пустым ромбом","green" if show_notes else "normal")
    button("road","След",Rect2(1258,612,205,47),"Путь сегодняшнего отряда","green" if show_road else "normal",not game.town)
    button("zoom","Вся карта" if closeup else "Приблизить",Rect2(1040,675,205,47),"","normal")
    button("records","Обзор" if log_view else "Записи",Rect2(1258,675,205,47),"Разговоры и находки этого выхода","normal",not game.town)
    button("fold","Свернуть карту",Rect2(1040,745,423,54),"","primary")

func trip_prize(k):
    return {"rare":"Фитилёк","chip":"Крошка","iron":"Чёрная коса","mica":"Слюда"}[k]

func help_page():
    var guides=[
        ["В пути",[
            ["WASD","Вести отряд"],
            ["1–6","Сменить бойца"],
            ["ПКМ","Идти к точке или цели"],
            ["Колесо","Изменить масштаб"],
            ["Зажать СКМ","Повернуть камеру"],
            ["Стрелки","Осмотреться"],
            ["Home","Вернуть камеру"],
            ["V","Указатель пути"],
            ["Tab","Подписи вблизи"]]],
        ["В бою",[
            ["ЛКМ","Бить в сторону курсора"],
            ["ПКМ","Атаковать до победы"],
            ["Q и E","Личные приёмы"],
            ["Shift","Уклониться"],
            ["Пробел","Пауза и приказы"],
            ["Ctrl + ЛКМ","Выделить рамкой"],
            ["G","Выставить караул"],
            ["Z","Собрать и отвести"],
            ["T","Перевязать себя"]]],
        ["У скалы",[
            ["R","Проверить породу"],
            ["F","Взять, добыть, помочь"],
            ["X","Прервать добычу"],
            ["I","Поклажа и сброс груза"],
            ["M","Карта разведки"],
            ["C","Личные вещи и приёмы"],
            ["H / B","Назад / ускорить шаг"],
            ["F11","На весь экран"],
            ["Esc","Назад или меню"]]]]
    for i in 3:
        var x=108+i*476
        text(guides[i][0],x,236,32,BRASS,SERIF)
        for k in 9:
            var y=300+k*43
            var row=guides[i][1][k]
            text(row[0],x,y,20,MINT,BOLD,0,134)
            text(row[1],x+141,y,20,CREAM,TEXT,0,316)
    rule(112,701,1370)
    text("Тала видит дальше. У жилы возьмите её под управление и нажмите F. Остальные могут прикрыть добычу.",800,750,21,CREAM,SERIF,.5,1348)
    text("На паузе выделите людей рамкой и нажмите ПКМ. Backspace снимет приказы. Ход времени вернёт пробел.",800,792,20,MUTED,TEXT,.5,1370)

func zoom_map(value):
    if sheet!="map" or closeup==value:return
    closeup=value
    prepare_map()
    queue_redraw()

func journal():
    caps("Последние записи",1041,236)
    var y=288
    for item in trip.logbook:
        var lines=lines_for(item,411,18)
        if y+lines.size()*25>582:break
        jewel(1046,y-6,3)
        y=para(item,1065,y,411,18,MUTED,TEXT,25)+17
