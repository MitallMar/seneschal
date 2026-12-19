extends "res://paint.gd"
const Work=preload("res://contracts.gd")
const Battle=preload("res://battle.gd")
const ICONS={
    "lift":preload("res://ui/lift.png"),"smith":preload("res://ui/smith.png"),
    "inn":preload("res://ui/inn.png"),"hire":preload("res://ui/hire.png"),"home":preload("res://ui/home.png")}
const SITES=[
    ["lift","К лабиринту",221,213,290,225],["smith","Скупка у кузнеца",229,428,517,260],
    ["inn","Постоялый двор",712,267,365,247],["hire","Двор найма",583,535,613,210],["home","Дом",855,537,615,135]
]

func timecode(t):
    return "%02d:%02d"%[floori(t/60.),int(t)%60]

func faces_row(x,y):
    for i in 6:
        var p=x+93*i
        var rect=Rect2(p,y,84,108)
        var a=selected if game.town else trip.b.active
        var h={} if game.town else trip.b.heroes[i]
        var status=""
        var hp=1.-ledger.state.injury[i]/100. if game.town else h.hp/h.max_hp
        if hp<=0:status="Помощь"
        elif not game.town:
            if trip.b.worker==i:status="Работа"
            elif h.post:status="Пост"
            elif h.guard:status="Защита"
        var over=hit("face"+str(i),rect,Battle.PEOPLE[i]+"    ·    "+ledger.ROLES[i]+"    ·    ПКМ  лист искателя")
        var tint=PERSON[i]
        var on=i==a or (not game.town and i in game.group)
        panel(rect.grow(2),INK,CREAM if over else tint if on else THREAD,7.,2.2 if on else 1.)
        portrait(i,Rect2(p+3,y+3,78,73),Color.WHITE if hp>0 else Color("695e5e"))
        fade(p+3,y+45,78,31,Color.TRANSPARENT,Color("060909dd"))
        if status!="":text(status,p+42,y+71,15,ALERT if hp<=0 else tint,BOLD,.5,80,true)
        draw_rect(Rect2(p+4,y+78,76,6),Color("482321"))
        draw_rect(Rect2(p+4,y+78,76*hp,6),Color("c14f3d") if hp<.39 else Color("94be8d"))
        text(Battle.PEOPLE[i],p+42,y+103,18,tint if on else CREAM,BOLD,.5,82)
        tag(str(i+1),p-1,y-1,22,tint)
        if on:
            jewel(p+42,y-4,6.,tint)
            line(p+25,y-3,p+59,y-3,tint,2.)

func tabs():
    for k in 4:
        var x=[953,1082,1235,1409][k]
        var w=[120,144,165,163][k]
        var key=["map","bag","hero","help"][k]
        var over=hit(key,Rect2(x,25,w,45))
        var tint=CREAM if over else BRASS
        panel(Rect2(x,25,w,45),Color("111816f0"),tint if over else THREAD,7)
        tag(["M","I","C","F1"][k],x+9,35,30,tint)
        text(["Карта","Поклажа","Искатель","Помощь"][k],x+46,54,18,CREAM,BOLD,0,w-49)

func heading(title,sub):
    seal(62,54,29)
    caps(sub,112,37,BRASS,15,0,450,true)
    text(title,111,76,34,CREAM,SERIF,0,495,true)

func town_screen():
    var s=ledger.state
    fade(0,0,W,162,Color("081010fd"),Color.TRANSPARENT)
    fade(0,654,W,246,Color.TRANSPARENT,Color("050b0bef"))
    heading("Устье","Доля искателя     /     День "+str(s.day))
    for site in SITES:
        var active=shop==site[0]
        var x=site[2]
        var y=site[3]
        var r=Rect2(x-site[5]*.5,y-21,site[5],42)
        var over=hit("site_"+site[0],r)
        var tint=CREAM if over else BRASS
        line(x,y+21,x,site[4],INK,4)
        line(x,y+21,x,site[4],tint,1.3)
        jewel(x,site[4],7,INK)
        jewel(x,site[4],6,tint,active or over)
        panel(r.grow(2.),Color("0b0c0ab0"),Color.TRANSPARENT,9)
        panel(r,tint if active else Color("101817f1"),tint,8,1.6)
        draw_texture_rect(ICONS[site[0]],Rect2(r.position+Vector2(12,5),Vector2(32,32)),false,INK if active else Color("d6ba85"))
        text(site[1],x+18,y+8,23,INK if active else CREAM,SERIF,.5,r.size.x-52)
    tabs()
    panel(Rect2(464,25,437,45),Color("0d1414c9"),THREAD)
    text("В кошеле  %d м."%s.purse,484,55,21,CREAM,BOLD)
    jewel(666,47,3)
    text("В казне  %d м."%s.fund,695,55,21,MINT,BOLD)
    folio(Rect2(1096,116,476,748))
    var x=1132
    var right=1536
    var w=404
    var page=["lift","smith","inn","hire","home"].find(shop)
    caps(["Вылазка  /  %02d"%(s.sorties+1),"Взвешивание","Лечение и постой","Подготовка","Переправа"][page],x,173)
    text([Work.TASKS[s.path_id],"Кузница","Под красной крышей","Двор найма","Ладин дом"][page],x,226,33,CREAM,SERIF,0,w)
    rule(x,253,w)
    match shop:
        "lift":
            for i in 3:
                var done=[s.wick,s.aided,s.forged][i]
                button("track_"+str(i),Work.LABELS[i],Rect2(x+i*137,276,130,44),Work.TASKS[i]+("    ·    Выполнено" if done else ""),"primary" if s.path_id==i else "green" if done else "normal",true,19)
                if done:jewel(x+i*137+65,321,5,MINT)
            var k=s.path_id
            var finished=[false,s.aided,s.forged][k]
            var outcome=["","Яр снова дома. Теперь он оставляет для вас одну лишнюю повязку на каждый выход.","Пост укреплён. Щиты и кольчуги подбиты новыми пластинами. У всех на 10 здоровья больше."][k]
            para(outcome if finished else Work.OFFERS[k],x,364,w,21,CREAM,TEXT,28,5)
            para(Work.GUIDES[k],x,514,w,20,MUTED,TEXT,26,4)
            rule(x,616,w,DIM)
            text("WASD    Идти      ЛКМ    Удар      1–6    Герой",x,654,18,MINT,BOLD,0,w)
            text("R   Осмотр      F   Действие      F1   Помощь",x,688,18,MINT,BOLD,0,w)
            if not s.rested:text("Без отдыха вернётесь с прежними ранами.",x,741,19,ALERT,BOLD,0,w)
            else:text("Пробел    ·    Тактическая пауза",x,741,19,MUTED)
        "smith":
            if s.cargo.is_empty():
                para("«Мне нужен свет для работ у воды. На треснувшем камне огонь погаснет под первым же всплеском».",x,300,w,22,CREAM,ITALIC,31,5)
                if s.receipt!="":
                    para(s.receipt,x,484,w,22,MINT,BOLD,31,4)
                else:para("Целый фитилёк стоит 42 м. За первый в каждой партии добавлю 28 м. За железо дам по 14 м. с тюка.",x,485,w,21,MUTED,TEXT,30,5)
                if s.paid!="":text(s.paid,x,631,19,MINT,BOLD,0,w)
                if not s.rested:button("site_inn2","Отдохнуть в Устье",Rect2(x,666,w,55),"","green")
            else:
                var y=283
                for k in s.cargo:
                    var item=ledger.GOODS[k]
                    item_image(item[1],Rect2(x,y-12,44,44))
                    text("%s  × %d"%[item[0],s.cargo[k]],x+54,y+17,19,CREAM,BOLD,0,273)
                    text("%d м."%(s.cargo[k]*item[4]),right,y+17,20,MUTED,BOLD,1)
                    y+=51
                if s.cargo.has("rare"):text("За заказ кузнеца   +28 м.",x,551,20,MINT,BOLD)
                rule(x,575,w,DIM)
                var total=ledger.price(s.cargo)
                text("За всё   %d м."%total,x,620,26,CREAM,SERIF)
                text("Ваша доля   %d м."%floori(total/7.),x,655,21,MINT,BOLD)
                button("sell","Продать и разделить",Rect2(x,684,w,62),"Шесть долей искателям. Седьмая и остаток в казну.","primary")
        "inn":
            if s.sorties:
                text("Последний выход   ·   "+timecode(s.elapsed),x,297,22,BRASS,BOLD)
                text("Побеждено тварей    %d"%s.kills,x,334,20,MUTED)
                if s.paid!="":text(s.paid,x,446,19,MINT,BOLD,0,w)
                para(s.last,x,380,w,21,CREAM,TEXT,29,3)
            else:para("«Кому наверх — на лавку у печи. Сапоги у входа оставьте, от них каменной пылью несёт».",x,305,w,23,CREAM,ITALIC,34,4)
            rule(x,475,w,DIM)
            if not s.rested:
                para("Раны заживут за %d дн. На постой уйдёт %d м. из общей казны."%[s.rest_days,ledger.treatment()],x,527,w,21,CREAM,TEXT,29,3)
                button("rest","Снять комнаты  ·  %d м."%ledger.treatment(),Rect2(x,614,w,55),"Восстановить здоровье всех шестерых","green",s.fund>=ledger.treatment())
                button("work","Отработать постой  ·  +2 дня",Rect2(x,684,w,55))
            else:para("Все шестеро в строю. Стол накрыт, повязки сменили.",x,529,w,23,MINT,SERIF,31,3)
        "hire":
            para("Носильщик пойдёт за отрядом до берега и поможет вынести ещё 16 кг и 12 л. В драку не полезет.",x,302,w,22,CREAM,TEXT,31,5)
            button("hire","Носильщик с нами" if s.hired else "Нанять на выход  ·  6 м.",Rect2(x,452,w,57),"Расширить поклажу до конца следующего выхода","green",not s.hired and s.fund>=6)
            rule(x,556,w,DIM)
            para("Сава может взять две лишние повязки. Обычного запаса хватит на три раны.",x,604,w,20,MUTED,TEXT,27,3)
            button("medic","Повязки куплены" if s.medic else "Две повязки  ·  3 м.",Rect2(x,696,w,53),"Оплата из казны","normal",not s.medic and s.fund>=3)
        "home":
            para(["«Канат держится на трёх прядях, Радан. До паводка бы сменить».","«Канат новый. Теперь бы вымостить сходни, а то в дождь с них скользят».","«Сходни крепкие. Осталось поставить навес, чтобы товар не мок».","«Перевоз наш. Утром снова вела двоих с постоялого двора»."][s.home],x,304,w,23,CREAM,ITALIC,32,5)
            for i in 3:
                jewel(x+10,490+39*i,6,BRASS,i<s.home)
                text(["Канат","Сходни","Навес"][i],x+33,497+39*i,21,MINT if i<s.home else MUTED)
            para("Каждая работа даёт 1 м. в личный кошель после выхода.",x,620,w,20,MUTED,TEXT,27,3)
            button("home","Перевоз готов" if s.home==3 else "Помочь Ладе  ·  8 личных м.",Rect2(x,694,w,54),"Платит Радан","green",s.purse>=8 and s.home<3)
    if s.cargo.is_empty():
        button("go","Спуститься   ·   Enter",Rect2(x,768,w,61),"","primary" if shop=="lift" else "normal",game.load_ok)
    else:
        button("site_smith2","Осталась добыча на весах",Rect2(x,768,w,61),"Выручка начисляется только после продажи","normal",shop!="smith")
    faces_row(36,757)
    var info="Доход перевоза   +%d м."%s.home if s.home else "Лада ждёт новый канат   ·   8 м."
    text(info,637,821,22,CREAM,SERIF,0,432,true)
    text("Сохранено в Устье" if s.sorties and ledger.saved else "Вечер на переправе" if ledger.saved else "Не удалось записать игру",637,853,18,BRASS if ledger.saved else ALERT,BOLD,0,420,true)
    var over=hit("reset",Rect2(885,829,184,39))
    text("Сначала",1050,854,18,CREAM if over else MUTED,BOLD,1,160,true)
    if not game.load_ok:text("Не удалось открыть первый ярус.",800,111,26,ALERT,BOLD,.5,600,true)
