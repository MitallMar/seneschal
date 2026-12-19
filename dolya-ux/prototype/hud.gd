extends "res://paint.gd"

func underlay():
    fade(0,0,W,194.,Color("090d0ef4"),Color("090d0e00"))
    fade(0,H-192,W,192,Color("080e0f00"),Color("080d0ffa"))

func draw_hud():
    if trip.city():
        title("Устье","На поверхности","Утро у входа" if trip.rested else "Пора к весам" if not trip.settled else "До следующего спуска")
        numbers(trip.coin(trip.purse)+" мед.","На руках")
    else:
        var status = "Сдать три огонька до 18:00" if not trip.second else "Проверить прежнюю запись"
        if trip.second and trip.verified:status="Подтверждён обход по гребню"
        if trip.rested and trip.investigated and trip.verified:status="Вчерашняя дорога закрыта" if trip.day==13 else "Прежняя дорога закрыта"
        if not trip.second and trip.spent:status="Осталось два огонька из трёх"
        if not trip.second and trip.seconds>trip.CLOSE:status="Мастер уже закрыл заказ"
        title("Берег у Расщелины","Первый ярус",status)
        if not trip.second: numbers(trip.num(trip.mass())+" / "+trip.num(trip.max_g())+" кг","Несём",trip.overload())
        else: numbers("Выход II","День "+str(trip.day))
    if draw_faces:
        for i in 3: face_slot(i)
    for i in 3: option(i)
    clock_button()
    if hint!="" and not ask_reset:
        # The hint is local to the pointer, never across the centre of the playfield.
        var length=measure(hint,18,0)+32
        var mid=clampf(mouse.x,22+length*.5,W-22-length*.5)
        var y=mouse.y+26 if mouse.y<680 else mouse.y-62
        if focus_key!="":
            mid=800
            y=H-248
        panel(Rect2(mid-length*.5,y,length,38),Color("0c1415f8"),Color(THREAD,.85),6)
        text(hint,mid,y+25,18,CREAM,0,.5,length-12)

func title(place,where,task):
    seal(64,68,31)
    caps(where,119,50,BRASS,16,0,500,true,3)
    text(place,118,92,37,CREAM,SERIF,0,532,true)
    jewel(125,124,4,BRASS,false)
    text(task,142,130,20,CREAM,TEXT,0,430,true)

func numbers(a,b,danger=false):
    caps(b,1469,54,BRASS,15,1.,260,true,2.4)
    text(a,1469,89,26,ALERT if danger else CREAM,SERIF,1.,350,true)
    var center=Vector2(1526,67)
    if not trip.city():
        hit("compass",Rect2(1483,21,84,86),"Скрыть фрагмент карты" if mini else "Показать фрагмент карты")
        if mini:tiny_map()
        var s=world.heading*PI/180.
        var needle=Vector2(sin(s),-cos(s))
        draw_circle(center,31,Color(INK,.53))
        for i in 32:
            var u=Vector2(sin(i*TAU/32.),-cos(i*TAU/32.))
            draw_line(center+u*(24 if i%4==0 else 28),center+u*31,BRASS,1.3,true)
        draw_circle(center,31,BRASS,false,1.,true)
        draw_colored_polygon(PackedVector2Array([center+needle*24.,center+needle.orthogonal()*5.,center-needle*18.,center-needle.orthogonal()*5.]),BRASS)
        draw_colored_polygon(PackedVector2Array([center+needle*24.,center,center-needle.orthogonal()*5.]),CREAM)
        draw_circle(center,3,INK)
        text("С",center.x,28,16,CREAM,SERIF,.5,30,true)
    else:
        draw_circle(center,23,Color(INK,.43))
        for rad in [21,16]: draw_circle(center,rad,BRASS,false,1.8,true)
        line(1517,58,1530,76,BRASS,2.)
        line(1534,54,1522,75,CREAM,2.)
        jewel(1534,57,3.,BRASS)

func tiny_map():
    var ctr=Vector2(1462,220)
    var area=Rect2(ctr-Vector2(101,101),Vector2(202,202))
    var hover=hit("tiny",area,"Карта капитана  ·  M")
    var points=PackedVector2Array()
    var uv=PackedVector2Array()
    for i in range(80):
        var n=Vector2.from_angle(i*TAU/80.)
        points.append(ctr+n*99)
        uv.append(Vector2(.758,.646)+n*Vector2(.146,.222))
    draw_circle(ctr,106,INK)
    draw_polygon(points,PackedColorArray([Color.WHITE]),uv,plate)
    draw_circle(ctr,104,BRASS if not hover else CREAM,false,1.9,true)
    draw_circle(ctr,99,Color(THREAD,.85),false,1.5,true)
    var src=ctr+Vector2(30,0)
    var top=PackedVector2Array([src,ctr+Vector2(36,-34),ctr+Vector2(23,-81),ctr+Vector2(-30,-92)])
    draw_polyline(top,Color("285654"),3.5,true)
    var dock=ctr+Vector2(-24,39)
    if not trip.verified:
        draw_polyline(PackedVector2Array([src,dock,ctr+Vector2(-72,57)]),Color("923b29"),3.2,true)
        if trip.heard or trip.second:text("?",dock.x,dock.y+7,27,CREAM,BOLD,.5,54,true)
    else:
        line(dock.x-10,dock.y-10,dock.x+10,dock.y+10,Color("983325"),4)
        line(dock.x-10,dock.y+10,dock.x+10,dock.y-10,Color("983325"),4)
    draw_circle(src,9,INK)
    jewel(src.x,src.y,6,CREAM)

func clock_button():
    var b=Rect2(685,24,230,51)
    var enabled = can_flow()
    if pending!="":enabled=true
    var over = hit("tick",b,"Пробел  ·  Пауза или продолжить" if enabled else "Время изменится после решения",enabled)
    panel(b,Color("101719e0") if not over else Color("273631"),Color(BRASS,.89 if enabled else .37),13)
    if running:
        draw_colored_polygon(PackedVector2Array([Vector2(711,41),Vector2(711,57),Vector2(725,49)]),MINT)
    else:
        if not trip.city():
            for i in [711,720]:draw_rect(Rect2(i,41,4,17),BRASS)
        else:
            jewel(717,50,6,BRASS,false)
    var t="Пуск" if pending!="" else ("Идём" if running else ("День "+str(trip.day) if trip.city() else "Пауза"))
    text(t,739,56,19,BRASS if not running else MINT,BOLD,0,80)
    line(817,37,817,62,THREAD,1.1)
    text(trip.time_label(),865,57,23,CREAM,SERIF,.5,80)
    if pending!="":text("Пробел  ·  исполнить",800,103,19,MINT,BOLD,.5,270,true)

func face_slot(i):
    var x=40.+i*111
    var y=737.
    var region=Rect2(x-3,y-4,102,142)
    var over=hit("face"+str(i),region,"Здоровье %d   ·   Силы %d   ·   ПКМ  —  лист" % [trip.health(i),trip.strength(i)])
    var tint=PERSON[i]
    var box=Rect2(x,y,94,105)
    panel(box.grow(5),Color(INK,.94),BRASS if over or i==selected else Color("544830"),11,1.3)
    portrait(i,box.grow(-3))
    var hurt=trip.injured and i==0
    var status=tint if not hurt else ALERT
    panel(box,Color.TRANSPARENT,status,9,2.4 if i==selected else 1.5)
    if i==selected:
        jewel(box.get_center().x,y-6,7.6,INK)
        jewel(box.get_center().x,y-6,5.4,BRASS)
    var p=box.end
    if hurt:
        draw_circle(p-Vector2(15,14),13,Color("6d2921"))
        line(p.x-22,p.y-14,p.x-8,p.y-14,CREAM,3)
        line(p.x-15,p.y-21,p.x-15,p.y-7,CREAM,3)
    draw_rect(Rect2(x+2,y+95,90,17),Color("0d1516"))
    line(x+6,y+100,x+88,y+100,Color("522d27"),5)
    line(x+6,y+100,x+6+.82*trip.health(i),y+100,Color("df755c"),5)
    line(x+6,y+108,x+88,y+108,Color("2b3c37"),3)
    line(x+6,y+108,x+6+.82*trip.strength(i),y+108,Color("96c8ac"),3)
    text(trip.PEOPLE[i][0],x+47,875,21,status if i==selected or hurt else CREAM,BOLD if i==selected else TEXT,.5,111,true)
    if i==0 and trip.on_post and trip.phase=="danger":
        text("Караул",x+47,y-22,18,BRASS,BOLD,.5,112,true)

func option(i):
    var x=1252.+i*110.
    var a=Rect2(x,765,90,81)
    var title_s=["Карта","Инвентарь","Персонаж"][i]
    var hover=hit(["map","bag","hero"][i],Rect2(x-8,751,106,131),["Дороги и свидетельства","Вещи отряда и свободное место","Лист выбранного искателя"][i])
    panel(a,Color("0d1112eb"),CREAM if hover else Color(BRASS,.73),11.,1.4)
    if i==0: item_image(15,Rect2(x+13,774,62,62))
    if i==1: draw_texture_rect(pack,Rect2(x+13,773,65,65),false)
    if i==2: draw_texture_rect(book,Rect2(x+11,773,66,66),false)
    tag(["M","I","C"][i],x+67,758,24,BRASS)
    text(title_s,x+45,875,20,CREAM if not hover else BRASS,TEXT,.5,106,true)
    if i==1 and trip.overload():jewel(x+9,772,7,ALERT)

func mark(key,p,word,col,tip="",yoffset=-62.0):
    var w = measure(word,22,SERIF)+38
    var cx=clampf(p.x,w*.5+22,W-w*.5-22)
    var cy=clampf(p.y+yoffset,176.,645.)
    var b=Rect2(cx-w*.5,cy-24,w,44)
    var over=hit(key,b.grow(7),tip)
    draw_line(Vector2(cx,cy+21 if yoffset<0 else cy-22),p,col,1.3,true)
    jewel(p.x,p.y,5.6,col)
    jewel(p.x,p.y,2.3,INK)
    panel(b,Color("0a1413f4") if not over else Color("2c3c34f8"),Color(col,.94),7.,1.2)
    text(word,cx,cy+6,22,col if not over else CREAM,SERIF,.5,w-18,true)

func world_marks():
    for i in 3:
        var p=world.member(i)
        var color=PERSON[i]
        if i==selected or show_labels:
            var d=Vector2(p.x,p.y-1285./world.zoom)
            var rr=13
            draw_circle(d,rr,Color("0d1816ed"))
            draw_circle(d,rr,color,false,1.6,true)
            text(str(i+1),d.x,d.y+6,16,color,BOLD,.5,28)
    if trip.phase=="danger":
        mark("bird",world.pixel(world.bird.position+Vector3.UP*.48),"Кружник",ALERT,"Угроза  ·  реагирует на блик", -80.)
    elif trip.phase=="bank":
        mark("vein",world.focus(),"Блеск у стены" if not trip.notified else "Фитильки  ·  3",MINT,"Осмотреть   ·   20 секунд" if not trip.notified else "Вернуться к находке")
    elif trip.phase=="find":
        mark("vein",world.focus(),"Фитильки  ·  3",MINT,"Тала узнала свет под ладонью")
    elif trip.phase=="return":
        if not trip.investigated:
            mark("vein",world.focus(),"След на камне",MINT,"Проверить прежнюю находку")
        if not trip.verified:
            mark("pier",world.pixel(Vector3(-6.66,.35,world.stage.brink(-6.66)-.21)),"К настилу",BRASS,"Посмотреть, не сняли ли настил")
    if trip.ground and world.bale.visible:
        mark("bundle",world.pixel(world.bale.position),"Наш тюк  ·  6 кг",BRASS,"Поклажа у зарубки",65.)
func voice(speaker,body,opts,alert=false):
    var n=opts.size()
    var tone=ALERT if alert else BRASS
    var style=ITALIC if speaker in ["Тала","Радан","Вея","Лада","Олеш"] else SERIF
    var lines=lines_for(body,770,23,style)
    if audit and lines.size()>2:problem("voice overflow "+body)
    var costs={
        "all":"1 мин 40 с  ·  нет дозора","post":"6 мин 40 с  ·  с постом","shade":"6 мин  ·  без шума",
        "flash":"20 с  ·  −1 огонёк","block":"1 мин 30 с  ·  риск раны","bind":"2 мин  ·  −1 повязка",
        "inspect":"20 секунд","verify":"2 минуты","retrieve":"+6 кг","look":"20 секунд",
        "home":"Сравнить дороги","bag":"Состав и вес","map":"Время и источник"
    }
    var extra = 20 if opts[0][0] in costs else 0
    var y=790.-(lines.size()-1)*29.-extra
    var px=800
    fade(368,y-93,862,104,Color("07111100"),Color("08100e75"))
    caps(speaker,px,y-38,tone,16,.5,640,true,2.4)
    for t in lines:
        text(t,px,y,23,CREAM,style,.5,770,true)
        y+=29
    var span=0.
    var widths=[]
    var h=51+extra
    for option_row in opts:
        var w=maxf(measure(option_row[1],20,BOLD)+44.,152.)
        if extra>0: w=maxf(w,measure(costs.get(option_row[0],""),16)+39.)
        span+=w
        widths.append(w)
    span+=(n-1)*13.
    if audit and span>828:problem("action group "+str(span))
    var x=px-span*.5
    main_action=opts[0][0]
    for i in n:
        var item=opts[i]
        var b=Rect2(x,821-extra,widths[i],h)
        var tone_id="primary" if i==0 else "normal"
        if item.size()>3: tone_id=item[3]
        var sub=costs.get(item[0],"") if extra else ""
        if item[0]=="home" and trip.phase=="find":sub="Оставить камни"
        if item[0]=="home" and trip.phase=="bank":sub="С тюком железа" if trip.counts.ore else "Без добычи"
        button("alt_"+item[0] if item[0] in ["map","bag"] else item[0],item[1],b,item[2] if not extra else "",tone_id,true,20,sub)
        x+=widths[i]+13.

func bank_actions():
    if pending!="":
        var names={"shade":"Вея прикроет фонарь. Ждём, пока Кружник уйдёт.","block":"Радан закроет Талу щитом. Есть риск ранения.","flash":"Вея даст вспышку. Один из трёх огоньков выгорит."}
        voice("Приказ отдан",names[pending],[["go","Исполнить   ·   Пробел","Снять игру с паузы"],["clear","Изменить","Отменить приказ, сохранив паузу"]])
        return
    match trip.phase:
        "bank":
            voice("Тала","Видишь, как блестит под зарубкой? Дай взгляну.",[
                ["look","Осмотреть","Тала проверит породу за 20 секунд"],
                ["home","К выходу","Можно уйти только с железом"]])
        "find":
            var first=["post","Радана в дозор","Радан прикроет подход"]
            var other=["all","Снимать всем","Никто не следит за дорогой"]
            var order=[first,other] if trip.post_default else [other,first]
            order.append(["home","Уйти","Оставить находку"])
            voice("Тала","Три целых. Клин при мне. Поставишь кого на повороте?",order)
        "danger":
            var msg="Слева над водой! Он идёт на свет. Успеем закрыть фонарь." if trip.on_post else "Берегись! Прикрыть фонарь уже не успеем."
            var a=[["flash","Вспышка","Вея израсходует один из трёх огоньков   ·   20 с","green"],["block","Щит вперёд","Радан примет удар на себя   ·   1 мин 30 с","red"]]
            if trip.on_post:a.push_front(["shade","Укрыть огонь","Дождаться, пока тварь пройдёт   ·   6 мин"])
            voice("Тала    ·    Тревога",msg,a,true)
        "hurt":
            var caption="Рука не держит. Шесть кило железа придётся оставить." if trip.overload() else "Рука не держит. Дайте мне перевязь."
            voice("Радан",caption,[["bind","Перевязать и оставить тюк" if trip.overload() else "Перевязать","Одна повязка   ·   2 мин"],["bag","Проверить ношу","Показать, что можно оставить"]],true)
        "safe":
            var t={"shade":"Ушёл за поворот. Ни одного скола. Все три целы.","flash":"Огонь погас. На продажу осталось два.","block":"Рука на перевязи. Дойти смогу."}
            voice("Радан" if trip.injured else "Тала",t[trip.encounter],[["home","Вернуться в Устье","Сравнить время и долю перед выходом"],["bag","Осмотреть груз","Что при нас, что осталось у зарубки"]])
        "route":
            route_card()
        "return":
            var actions=[]
            var body="У лодок потеряли двадцать минут. Проверю старую зарубку." if trip.slow_detour else "На берегу кто-то был. Посмотрю, что осталось."
            if not trip.investigated:
                actions.append(["inspect","Осмотреть зарубку","Сравнить с записью прошлого выхода"])
            elif trip.ground:
                body="Цел наш тюк. Сухой, как был. Заберём?"
                actions.append(["retrieve","Поднять тюк","Вернуть шесть килограммов в поклажу"])
            else:
                body="Наш старый срез. Новые пока не выросли." if trip.taken else "Кто-то был здесь после нас. На камне свежий срез."
            if not trip.verified:
                actions.append(["verify","Проверить настил","Осмотреть старую дорогу своими глазами   ·   2 мин"])
            elif actions.is_empty():
                body="Доски сняты. На обратном пути пойдём по гребню."
                actions.append(["finish","Продолжить","Завершить пробу"])
            actions.append(["map","Сверить карту","Два выхода в одном листе"])
            voice("Тала",body,actions)
        "complete":
            var line1="Лампа Талы горит в общем зале." if trip.gesture=="light" else "Лада получила деньги на канат." if trip.gesture=="sister" else "Деньги остались на следующий выход."
            var line2=" Тюк снова при нас." if trip.reclaimed else " Старый путь зачёркнут."
            voice("Второй выход",line1+line2,[["reset","Сыграть иначе","Вернуться к началу вылазки"],["map","Сверить записи","Сравнить два выхода"]])

func route_card():
    var b=Rect2(47,183,460,459)
    folio(b,BRASS,14)
    caps("Перед выходом",81,231)
    text("Дорога к весам",80,278,33,CREAM,SERIF)
    text("После 18:00 мастер платит меньше.",81,312,20,MUTED,TEXT,0,390)
    cross("back",467,224)
    for i in 2:
        var id=["boat","ridge"][i]
        var y=340+108*i
        var a=Rect2(73,y,408,94)
        var f=trip.quote(id,trip.arrival(id))
        var hover=hit(id,a,"Выбрать дорогу и вернуться к весам")
        var ac=BRASS if hover or id==trip.plan else THREAD
        panel(a,Color("283530") if hover else Color("1b2421"),ac,8)
        text(["Перевоз","Гребень"][i],94,y+36,25,CREAM,SERIF)
        text("к "+trip.time_label(f.at),456,y+36,22,MINT if f.at<=trip.CLOSE else ALERT,BOLD,1.,130)
        text(["34 мин   ·   4 мед.","70 мин   ·   пешком"][i],94,y+71,19,MUTED)
        text("Вам  "+trip.coin(f.share)+" мед.",456,y+71,19,BRASS,BOLD,1.,156)
    line(81,567,472,567,THREAD)
    text("Ваша доля после общих расходов.",81,603,20,MUTED,TEXT,0,393)
    main_action=trip.plan
