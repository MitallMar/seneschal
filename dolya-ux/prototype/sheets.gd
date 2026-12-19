extends "res://town.gd"
# One shared navigation and one modal surface. Page changes replace the contents.
const SLATE=Color("222c29")
const INKWASH=Color("563b26")
const BRICK=Color("8b321f")
const TEAL=Color("255050")
const PAPER=Color("eeddb0")

func draw_sheet():
    draw_rect(Rect2(0,0,W,H),Color("060d10b6"))
    folio(Rect2(44,34,1512,832),BRASS,24)
    var headline={"map":"Карта капитана","bag":"Поклажа отряда" if gear_owner==-1 else "Личные вещи","hero":"Лист искателя"}
    var sub="Устье   /   Поверхность" if trip.city() else ("Первый ярус   /   Выход II" if trip.second else "Первый ярус   /   Выход I")
    seal(130,113,36)
    caps(sub,195,96,BRASS,16,0,500,false,2.1)
    text(headline[sheet],192,145,43,CREAM,SERIF,0,565)
    for i in 3:
        var name_key=["map","bag","hero"][i]
        var x=[787.,995.,1221.][i]
        var w=[186.,200.,208.][i]
        var u=Rect2(x,82,w,63)
        var over=hit(name_key,u)
        var active=sheet==name_key
        if over or active:panel(u,Color("26302b") if over else Color("1b2421"),BRASS if active else THREAD,8)
        tag(["M","I","C"][i],x+16,101,28,BRASS if active else MUTED)
        text(["Карта","Инвентарь","Персонаж"][i],x+57,121,22,CREAM if active else MUTED,BOLD if active else TEXT,0,w-61)
        if active:jewel(u.get_center().x,u.end.y,4,BRASS)
    line(1456,92,1456,137,THREAD)
    cross("close",1497,113)
    rule(93,177,1414)
    if sheet=="map": page_map()
    elif sheet=="hero":page_person()
    else: page_pack()

func capacity_line(label,x,y,w,n,cap,u,ink):
    var col=ALERT if n>cap else ink
    measure_row(label,trip.num(n)+" / "+trip.num(cap)+" "+u,x,y,w,MUTED,col)
    draw_rect(Rect2(x,y+15,w,6),Color("3c3930"))
    draw_rect(Rect2(x,y+15,w*clampf(float(n)/cap,0.,1.),6),col)

func item_slot(key,x,y):
    var item=trip.ITEMS[key]
    var amount=trip.counts[key]
    var area=Rect2(x,y,105,105)
    var act=key==focus_item
    var over=hit("item:"+key,area)
    var rim=CREAM if over else BRASS if act else Color("655942")
    panel(area,Color("090e10"),rim,8.,1.4 if over or act else .9)
    var k=area.grow(-6)
    object_tex(key,k,Color.WHITE if amount>0 else Color(.6,.56,.52,.7))
    if act:
        panel(area.grow(-3),Color.TRANSPARENT,BRASS,6,1.)
        jewel(x+52.5,y,4.4,BRASS)
    if amount>1:
        draw_circle(Vector2(x+83,y+82),14.8,Color(INK,.93))
        text(amount,x+83,y+89,20,CREAM,BOLD,.5,34,true)
    if amount==0:
        fade(x+3,y+50,99,51,Color("0c111200"),Color("0b1212f4"))
        text("На месте",x+53,y+91,16,MUTED,BOLD,.5,95)

func page_pack():
    inventory_scope()
    if gear_owner>=0:
        outfit()
        return
    draw_texture_rect(pack,Rect2(125,289,300,300),false)
    caps("Общий груз",274,638,BRASS,15,.5,336)
    capacity_line("Масса",106,687,333,trip.mass(),trip.max_g(),"кг",MINT)
    capacity_line("Объём",106,766,333,trip.volume(),trip.max_ml(),"л",BRASS)
    line(474,214,474,805,DIM)
    line(1046,214,1046,805,DIM)
    var x=516
    var goods=[]
    for id in ["wick","ore"]:
        if trip.counts[id] or (id=="ore" and trip.ground):goods.append(id)
    text("Находки",x,246,30,CREAM,SERIF)
    if goods.is_empty():
        text("Сданы у весов." if trip.settled else "Пока нет находок.",x,333,21,MUTED)
    for i in goods.size():item_slot(goods[i],x+123*i,268)
    text("Снаряжение и припасы",x,429,30,CREAM,SERIF)
    var base=["rope","pick","lamp","hook","water","meal","cloth","ward","wedge"]
    for i in base.size():item_slot(base[i],x+(i%4)*123,452+floori(i/4.)*119)
    var item=trip.ITEMS[focus_item]
    var amount=trip.counts[focus_item]
    var a=1086
    var width=403
    var pos=1288
    var under=trip.city()
    var bagged=amount>0
    var title_txt="У зарубки" if not bagged else ("Находка" if focus_item in ["wick","ore"] else "Снаряжение")
    caps(title_txt,pos,237,MINT,16,.5,393)
    text(item[0],pos,282,35,CREAM,SERIF,.5,398)
    object_tex(focus_item,Rect2(pos-87,300,174,174))
    var desc=item[5]
    if focus_item=="ore" and not bagged:desc="Тюк оставлен в сухой нише у двойной зарубки. В поклаже его вес не считается."
    if focus_item=="wick" and amount==2:desc="Третий выгорел во вспышке. За два непарных камня снарядчик даст всего 12 медяков."
    para(desc,a,509,width,20,MUTED,TEXT,27,3)
    line(a,587,a+width,587,THREAD)
    measure_row("У кого" if bagged else "Состояние",item[4] if bagged else "Оставлено",a,628,width)
    var n=amount if bagged else 1
    measure_row("В поклаже" if bagged else "У зарубки",str(n)+" шт.",a,667,width)
    measure_row("Масса и объём",trip.num(n*item[2])+" кг  /  "+trip.num(n*item[3])+" л",a,706,width)
    if focus_item=="ore" and not under and not trip.second and trip.phase!="danger":
        var able=bagged or (trip.mass()+6000<=trip.max_g() and trip.volume()+2400<=trip.max_ml())
        button("bale","Оставить 6 кг у зарубки" if bagged else ("Забрать тюк" if able else "Для тюка нет места"),Rect2(a,748,width,52),"Рана мешает нести тяжести.","normal",able)
    elif focus_item=="ore" and trip.second and trip.investigated and trip.ground:
        button("collect","Поднять тюк",Rect2(a,748,width,52),"","primary")
    else:
        var note = {"rope":"Общая длина — 100 м","lamp":"В руках у Веи","wick":"Нужны три до 18:00","wedge":"Подходит к светлой друзе","cloth":"Можно применить на месте"}.get(focus_item,"")
        if note!="":text(note,a,777,21,MINT,BOLD,0,width)

func person_note(i):
    if i==0 and trip.injured:return "После удара плечо не держит тюк. На постой и помощь нужно пять медяков."
    if i==0 and trip.gesture=="sister":return "Лада отложила новую прядь. В следующий раз проверю, как держит мокрый канат."
    if i==1 and trip.gesture=="light":return "Подладили оправу. Теперь светильник останется в общем зале. Пускай читают карты по ночам."
    if i==2 and trip.spent:return "Один огонёк стоил нам целой связки. Зато все на ногах."
    return trip.PEOPLE[i][4]

func page_person():
    var i=selected
    var c=PERSON[i]
    var body=trip.PEOPLE[i]
    var frame=Rect2(97,219,420,492)
    panel(frame.grow(6),INK,Color(c,.79),18,1.3)
    portrait(i,frame)
    fade(97,526,420,185,Color("12191900"),Color("09110ff5"))
    text(body[0],126,645,55,CREAM,SERIF,0,360,true)
    caps(body[1],130,687,c,15,0,366,true,1.7)
    for j in 3:
        var box=Rect2(93+j*147,746,135,57)
        var over=hit("face"+str(j),box)
        panel(box,Color("222d29") if j==i or over else INK,PERSON[j] if j==i else THREAD)
        text(trip.PEOPLE[j][0],box.get_center().x,782,22,PERSON[j] if i==j else CREAM,BOLD if i==j else TEXT,.5,118)
    var x=565
    line(1045,215,1045,805,DIM)
    caps("На этом выходе",x,244,c)
    text(body[2],x,312,34,CREAM,SERIF,0,452)
    para(body[3],x,361,441,22,MUTED,TEXT,32,4)
    rule(x,487,432)
    caps("В руках",x,535,BRASS,15)
    var holding=Rect2(x,548,429,62)
    var hover=hit("wear",holding,"Осмотреть снаряжение")
    panel(holding,Color("1c2623") if hover else INK,c if hover else DIM)
    gear_tex(OUTFITS[i][0],Rect2(x+8,554,49,49))
    text(body[5],x+72,587,22,CREAM,SERIF,0,324)
    text("›",x+403,588,29,BRASS,SERIF,.5)
    caps("Обычный приказ",x,650,BRASS,15)
    if i!=0:text(body[6],x,694,28,CREAM,SERIF,0,449)
    if i==0:
        var tactic="Ставить дозор" if trip.post_default else "Работать вместе"
        var can_order=trip.phase in ["bank","find"]
        if can_order:
            button("habit",tactic+"   ⇄",Rect2(x,669,428,51),"","green")
            para("При осмотре этот приказ будет первым. Его можно изменить на месте.",x,758,433,19,MUTED,TEXT,27,2)
        else:
            text("Ставить дозор" if trip.on_post else "Работать вместе",x,694,26,CREAM,SERIF,0,449)
            para("Людей можно снять с работы, чтобы они следили за подходом.",x,740,427,20,MUTED,TEXT,29,3)
    elif i==1:
        para("Сейчас при ней костяной клин. Снимать камни может и другой искатель.",x,740,430,20,MUTED,TEXT,29,3)
    else:
        para("Без прямого приказа не станет тратить камни из поклажи.",x,740,432,20,MUTED,TEXT,29,3)
    x=1086
    var hurt=trip.injured and i==0
    caps("Самочувствие",x,244,c)
    text("Плечо на перевязи" if hurt and trip.dressed else "Ушиб плеча" if hurt else "В строю",x,294,30,ALERT if hurt else MINT,SERIF,0,417)
    for j in 2:
        var v=trip.health(i) if j==0 else trip.strength(i)
        var shade=Color("df755c") if j==0 else Color("98c5ab")
        var label="Здоровье" if j==0 else "Силы"
        var a=x+j*204
        text(label+"   "+str(v),a,332,18,CREAM,TEXT,0,190)
        line(a,345,a+186,345,DIM,4.)
        line(a,345,a+1.86*v,345,shade,4.)
    measure_row("Снова в путь","Через два дня" if hurt else "Сегодня" if trip.rested else "Завтра",x,392,397)
    measure_row("След глубины","Слабый",x,430,397)
    measure_row("Тяга","Знакомая" if i==2 else "Слабая",x,466,397)
    line(x,487,1488,487,THREAD)
    caps("Своё дело",x,535,BRASS,15)
    para(person_note(i),x,584,395,22,CREAM,ITALIC,34,6)
    if i==0:
        text("В кошеле",x,788,20,MUTED)
        text(trip.coin(trip.purse)+" мед.",1487,788,23,BRASS,BOLD,1.)

func sheet_pos(p):
    return Vector2(93,220)+p*.87

func survey_line(pts,tint,broken=false):
    var ink=PackedVector2Array()
    for p in pts: ink.append(sheet_pos(Vector2(p[0],p[1])))
    draw_polyline(ink,Color(PAPER,.57),6.3,true)
    if broken:
        for i in range(1,ink.size()):
            draw_dashed_line(ink[i-1],ink[i],tint,3.8,9,true,true)
    else:
        draw_polyline(ink,tint,3.9,true)
    for i in [0,ink.size()-1]:
        draw_circle(ink[i],7,PAPER)
        draw_circle(ink[i],5,tint)

func map_label(a,t,ital=false,pt=21,tint=INKWASH):
    var p=sheet_pos(a)
    var style=ITALIC if ital else SERIF
    var w=measure(t,pt,style)
    if not ital:
        panel(Rect2(p.x-w/2-9,p.y-pt-2,w+18,pt+11),Color(PAPER,.90),Color(INKWASH,.63),4)
    text(t,p.x,p.y,pt,tint,style,.5,386)

func map_history():
    var last=trip.notes.size()-1
    var base=last if note_index<0 else clampi(note_index,0,last)
    var a=trip.notes[base]
    line(1003,587,1494,587,THREAD)
    caps("Запись отряда",1005,630,BRASS,15)
    var color=PERSON[a.who] if a.who>=0 else MINT
    var who=trip.PEOPLE[a.who][0] if a.who>=0 else "Отряд"
    text(who+"   ·   день "+str(a.day)+"   "+trip.time_label(a.time),1006,673,19,color,BOLD,0,350)
    text(a.title,1004,718,27,CREAM,SERIF,0,472)
    para(a.body,1006,757,480,20,MUTED,TEXT,26,3)
    button("previous","‹",Rect2(1390,606,46,43),"Предыдущая запись","normal",base>0,30)
    button("later","›",Rect2(1447,606,46,43),"Следующая запись","normal",base<last,30)

func page_map():
    var a=Rect2(93,220,870,574.2)
    draw_rect(a.grow(5.),Color("433823"))
    draw_texture_rect(plate,a,false)
    draw_rect(a.grow(1.),BRASS,false,1.3,true)
    var second=trip.second or trip.rested
    var blocked=trip.verified
    var report=trip.heard and not blocked
    var use_second=second and layer=="compare"
    var water=[[155,207],[222,210],[268,263],[301,330],[343,445],[419,501],[545,518],[623,518],[722,478],[803,427]]
    var above=[[155,207],[216,213],[268,173],[337,157],[403,202],[451,188],[513,149],[559,161],[604,225],[672,236],[710,270],[792,296],[811,375],[803,427]]
    var ground_note=trip.ground and not trip.reclaimed
    survey_line(above,TEAL,not trip.second and not (trip.city() and trip.plan=="ridge"))
    if not second or use_second:
        survey_line(water,Color(INKWASH,.65) if second else BRICK,second)
    if blocked:
        var crosspoint=sheet_pos(Vector2(722,478))
        for dx in [-14,14]:
            draw_line(crosspoint-Vector2(dx,13),crosspoint+Vector2(dx,13),BRICK,4.8,true)
    elif report or (second and not blocked):
        var doubt=sheet_pos(Vector2(722,478))
        draw_circle(doubt,16,Color(PAPER,.92))
        text("?",doubt.x,doubt.y+10,29,BRICK,SERIF,.5)
    for pt in [Vector2(156,207),Vector2(803,427)]:
        var p=sheet_pos(pt)
        draw_circle(p,12.,Color("392f20"))
        draw_circle(p,9.,PAPER)
        jewel(p.x,p.y,6.,BRICK)
    map_label(Vector2(165,156),"Подъём")
    map_label(Vector2(502,111),"Гребень  ·  70 мин",true,23)
    map_label(Vector2(789,354),"Расщелина")
    map_label(Vector2(396,551),"Перевоз  ·  34 мин" if not second else "Прежний перевоз" if use_second else "У озера",true,24,Color("282d25"))
    map_label(Vector2(788,573),"Настил снят" if blocked else "Уточнить" if second else "Настил",false,19,BRICK if blocked else INKWASH)
    if ground_note:
        var pt=sheet_pos(Vector2(873,428))
        jewel(pt.x,pt.y,7.,BRICK)
        map_label(Vector2(905,392),"Тюк",false,19)
    caps("I    /    Берег у Расщелины",1007,237,BRASS,16)
    var dsc=""
    if blocked or report:
        text("Обход по гребню",1005,300,32,CREAM,SERIF,0,485)
        dsc="Тала проверила берег. С настила сняты доски, у воды остались одни сваи."
        if not blocked:
            dsc="Олеш видел, как сняли настил. Обход по гребню он прошёл сам." if trip.gesture=="light" else "Лада говорит, лодки не ходят. Про гребень у неё новостей нет."
            if trip.second:dsc+=" По гребню мы уже прошли."
    elif second:
        text("Со старого листа",1005,300,32,CREAM,SERIF,0,485)
        dsc="От перевозчика вестей нет. Надо спросить у пристани или пройти по гребню." if not trip.second else ("Лодки не ходят. Почему, на пристани не знают. Осмотрим берег." if trip.slow_detour else "На этот раз выбрали гребень. О настиле свежих вестей нет.")
    else:
        text("Две дороги к выходу",1005,300,32,CREAM,SERIF,0,485)
        dsc="Перевоз видели сами. Гребень прошли на обратной дороге и нанесли на лист." if trip.city() and trip.plan=="ridge" else "Перевоз видели сами. На гребне были три дня назад. Пунктиром отмечены старые сведения."
    para(dsc,1008,350,479,21,MUTED,TEXT,29,4)
    if second:
        var state="Убрать старый след" if use_second else "Наложить первый выход"
        button("toggle",state,Rect2(1007,475,482,55),"","green" if use_second else "normal")
        text("Тала   ·   видела сама" if blocked else ("Со слов Олеша   ·   сегодня" if trip.gesture=="light" else "Со слов Лады   ·   сегодня") if trip.heard else "Запись Радана   ·   день 12",1008,565,19,MUTED,TEXT,0,492)
    elif trip.city():
        text("Здесь свежие вести узнают в общем зале.",1008,493,20,CREAM,TEXT,0,495)
        text("Дороги меняются и в наше отсутствие.",1008,533,20,MUTED,TEXT,0,495)
    else:
        for i in 2:
            var id=["boat","ridge"][i]
            var active=trip.plan==id
            button("plan:"+id,["Перевоз","Гребень"][i]+("   ✓" if active else ""),Rect2(1007+i*247,469,234,54),"","green" if active else "normal")
        text(("Перевозчик возьмёт 4 медяка с отряда." if trip.plan=="boat" else "Дольше, зато без платы за лодку."),1008,562,20,CREAM,TEXT,0,486)
    map_history()

func page_action(key):
    if key=="habit":
        trip.post_default=not trip.post_default
    elif key=="wear":
        sheet="bag"
        gear_owner=selected
        garment_id=OUTFITS[gear_owner][0]
    elif key=="view_hero":
        selected=gear_owner
        sheet="hero"
    elif key.begins_with("scope:"):
        gear_owner=-1 if key=="scope:all" else int(key.trim_prefix("scope:"))-1
        if gear_owner>=0:
            selected=gear_owner
            garment_id=OUTFITS[gear_owner][0]
        else:
            focus_item="wick" if trip.counts.wick else "ore" if trip.counts.ore or trip.ground else "rope"
    elif key.begins_with("gear:"):
        garment_id=int(key.trim_prefix("gear:"))
    elif key.begins_with("item:"):
        focus_item=key.trim_prefix("item:")
    elif key=="bale" and trip.change_bale():
        focus_item="ore"
    elif key=="collect" and trip.take("retrieve"):
        focus_item="ore"
    elif key=="toggle":
        layer="self" if layer=="compare" else "compare"
    elif key.begins_with("plan:"):
        trip.plan=key.trim_prefix("plan:")
    elif key in ["previous","later"]:
        var last=trip.notes.size()-1
        var now=last if note_index<0 else note_index
        note_index=clampi(now+(-1 if key=="previous" else 1),0,last)
