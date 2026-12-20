extends "res://field_view.gd"
const Dialog=preload("res://dialog.gd")
var sheet_view=Dialog.new()

func fit(msg,width,size=18,style=2):
    if measure(msg,size,style)<=width:return msg
    var shorter=msg
    while shorter.length()>1 and measure(shorter+"…",size,style)>width:shorter=shorter.left(shorter.length()-1)
    return shorter+"…"

func symbol(id,p,col):
    var scale_v=1.16 if id==10 else .9
    if id in [9,11]:
        var pts=PackedVector2Array()
        for v in [Vector2(-16,10),Vector2(-11,3),Vector2(-9,-7),Vector2(-5,-12),Vector2(0,-14),Vector2(5,-12),Vector2(9,-7),Vector2(11,3),Vector2(16,10),Vector2(-16,10)]:pts.append(p+v)
        draw_polyline(pts,col,2.4,true)
        jewel(p.x,p.y-17,3,col)
        draw_circle(p+Vector2(0,14),3,col)
        for k in [-1,1]:draw_arc(p+Vector2(k*7.,-4),10.,-.8+(PI if k<0 else 0.),.65+(PI if k<0 else .0),12,col,1.8,true)
    else:
        var pts=PackedVector2Array()
        for v in [Vector2(-15,-17),Vector2(-5,-10),Vector2(5,-10),Vector2(15,-17),Vector2(13,1),Vector2(6,8),Vector2(3,14),Vector2(-3,14),Vector2(-6,8),Vector2(-13,1),Vector2(-15,-17)]:pts.append(p+v*scale_v)
        draw_colored_polygon(pts,Color(col,.15))
        draw_polyline(pts,col,2.,true)
        for k in [-1,1]:draw_line(p+Vector2(k*9.,-4.)*scale_v,p+Vector2(k*4.,-1.)*scale_v,col,2.5,true)
        jewel(p.x,p.y+9*scale_v,3,col)
        if id==10:
            for k in [-1,1]:draw_line(p+Vector2(k*17.,9),p+Vector2(k*10.,16),col,2.7,true)

func timeline():
    fade(0,0,1600,152,Color("07100fee"),Color("07100f00"))
    panel(Rect2(15,13,258,94),SMOKE,THREAD,11,1.3)
    var title="Расстановка" if s.phase=="setup" else ("Итоги" if s.phase=="over" else "Раунд %d"%s.turn)
    text(title,31,46,26,CREAM,SERIF)
    if s.veteran:
        jewel(242,36,8,SKY)
        jewel(242,36,4,INK)
    text("Фитилёк",31,72,17,BRASS,BOLD)
    for k in 3:
        var x=187+27*k
        jewel(x,65,8,SUN if k<s.mined else THREAD)
        if k>=s.mined:jewel(x,65,6,INK)
    text("В строю  %d/6     Враги  %d/6"%[s.count_side(true),s.count_side(false)],31,96,16,MUTED)
    var ordered=s.order.duplicate()
    if s.saved_time and s.pending.has(2) and s.units[2].delay:
        ordered=s.order.filter(func(i):return not s.pending.has(i))+s.pending
    var wait=game.mode in ["delay","borrow"]
    for k in 12:
        var i=ordered[k]
        var u=s.units[i]
        var selected=i==s.active and s.phase!="over"
        var next=s.group.has(i)
        var can_delay=wait and s.can_wait(s.active,i)
        var tone=PERSON[i] if i<6 else HOT
        var gone=u.hp<=0 or u.gone
        var past=not s.pending.has(i) and s.phase=="fight"
        var dimmed=past or gone
        var r=Rect2(284+k*79,13 if not selected else 16,73,91)
        var tip=unit_tip(u)
        if wait:tip=("После "+u.name+"  ·  "+("позиция на один раунд" if game.mode=="borrow" else "новый порядок до конца боя")) if can_delay else "Отложить можно только за противника или более позднего участника"
        var hover=hit("unit_%d"%i,r,tip,can_delay if wait else not u.gone)
        var rim=CREAM if hover else (SUN if selected or can_delay else (MOSS if next else (RUST if u.wind else THREAD)))
        var base=Color("202e2bed") if i<6 else Color("332024ee")
        if dimmed:base=INK
        panel(r,base,rim,7,2. if selected or hover or next or can_delay else 1.)
        var tint=Color("767978") if dimmed else Color.WHITE
        if i<6:portrait(i,Rect2(r.position+Vector2(9,5),Vector2(55,53)),tint)
        else:symbol(i,r.position+Vector2(36,30),FAINT if dimmed else tone)
        var tag_name=u.name if i<6 else ["Б. I","Б. II","Б. III","Зв. I","Мат.","Зв. II"][i-6]
        text(tag_name if not gone else ("Ушёл" if u.gone else "×"),r.position.x+36,r.position.y+79,16,FAINT if dimmed else (tone if i>=6 else CREAM),BOLD,.5,68)
        bar(Rect2(r.position+Vector2(6,59),Vector2(61,4)),float(u.hp)/u.max_hp,tone if not dimmed else FAINT)
        if can_delay and hover:
            var x=r.end.x+3.
            draw_line(Vector2(x,15),Vector2(x,107),SUN,3.)
            jewel(x,111,5,SUN)
        if u.wind:
            draw_circle(r.position+Vector2(61,12),11,RUST)
            text("!",r.position.x+61,r.position.y+18,18,CREAM,BOLD,.5)
        if i<6 and (u.auto or s.auto_party):
            draw_circle(r.position+Vector2(62,11),10,GREEN)
            text("А",r.position.x+62,r.position.y+16,14,MOSS,BOLD,.5)
        if selected:
            draw_colored_polygon(PackedVector2Array([r.position+Vector2(29,91),r.position+Vector2(44,91),r.position+Vector2(36,99)]),SUN)
    button("help","F1   Правила",Rect2(1240,14,137,40),"Две страницы  ·  ход, добыча и способности","normal",true,18)
    button("log","Журнал",Rect2(1384,14,105,40),"Последние действия  ·  J")
    button("pause","Меню",Rect2(1496,14,89,40),"Пауза  ·  Esc")
    if s.phase=="fight":
        button("auto","Стоп" if s.auto_party or s.retreating else "Автобой",Rect2(1240,61,126,42),"B  ·  включить автобой или вернуть управление","green" if s.auto_party else "normal")
        button("speed","×%d"%s.settings.speed,Rect2(1373,61,63,42),"T  ·  темп показа действий, правила не меняются")
        button("ask","Щит: выкл." if s.settings.ignore else ("Щит: выбор" if s.settings.prompt else "Щит: авто"),Rect2(1443,61,142,42),"Блок щитом  ·  автоматически, спросить или отключить. В автобое выбор доверен отряду.","green" if s.settings.prompt else "normal",true,17)
    else:
        button("home","Вернуть камеру",Rect2(1240,61,195,42),"Home  ·  исходный ракурс", "normal",true,18)
        button("speed","Темп  ×%d"%s.settings.speed,Rect2(1443,61,142,42),"Скорость показа действий  ·  T","normal",true,18)

func id_card(u):
    panel(Rect2(16,741,312,144),Color("142320fa"),Color(PERSON[u.id] if u.id<6 else RUST,.68),12)
    var i=u.id
    if i<6:portrait(i,Rect2(30,754,80,89))
    else:symbol(i,Vector2(71,796),HOT)
    var tint=PERSON[i] if i<6 else HOT
    text(u.name,124,774,23,CREAM,SERIF,0,192)
    text(s.ROLES[i] if i<6 else ("Дальняя атака" if u.kind=="listener" else "Ближний бой"),124,797,16,tint,BOLD,0,193)
    bar(Rect2(124,810,182,7),float(u.hp)/u.max_hp,tint)
    text("Здоровье  %d / %d"%[u.hp,u.max_hp],124,839,16,MUTED,BOLD,0,198)
    if i<6:
        var prep=s.phase=="setup"
        text("%d ОД"%(2 if prep else u.ap),32,871,20,SUN,BOLD)
        text("%.1f м"%(s.STRIDE[i] if prep else u.mp),111,871,19,MOSS,BOLD)
        text("Реакции  %d"%(1 if prep and not s.formation else u.rp),206,871,17,SKY,BOLD)
    else:text("Действует стая",35,869,18,ALERT,BOLD)

func setup_bar():
    var u=s.units[s.active]
    id_card(u)
    text("Глухой берег",352,770,27,CREAM,SERIF)
    text("ЯРУС I    ·    У СТАРОГО ОЗЕРА",559,768,15,BRASS,BOLD)
    text("Сдержите стаю, пока Тала извлекает два кристалла. Для добычи нужно три хода.",352,801,19,MUTED,TEXT,0,940)
    button("layout","Засада" if s.formation else "Караул",Rect2(346,821,146,56),"Караул  ·  расстановка вручную. Засада  ·  расстановка фиксирована, первая реакция потеряна.","green" if not s.formation else "red")
    button("other","Фланги  %d/10"%(s.seed_no+1),Rect2(499,821,173,56),"Попробовать другие направления атаки. Сбросит расстановку.")
    button("deep","Дары глубины" if s.veteran else "Без даров",Rect2(679,821,180,56),"Включить у Олеша отсрочку без потери места и разовое спасение при незащищённой атаке.","green" if s.veteran else "normal",true,19)
    button("wounded","После боя" if s.fatigued else "Свежие",Rect2(866,821,167,56),"После боя  ·  53% здоровья, одна повязка, по одному заряду у Веи и Савы. Меняет расстановку.","red" if s.fatigued else "normal",true,19)
    button("retry","Сбросить строй",Rect2(1040,821,200,56),"Вернуть исходные позиции для этого варианта","normal",true,19)
    button("start","Начать бой",Rect2(1260,753,320,124),"Пробел  ·  вступить в бой с текущих позиций","primary",not game.locked(),28,"Пробел")

func control(key,title,sub,tip,x,y,width,allowed=true,theme="normal"):
    var picked=game.mode==key
    button(key,title,Rect2(x,y,width,62),tip,"primary" if picked else theme,allowed,18,sub)

func play_bar():
    var i=maxi(s.active,0)
    var u=s.units[i]
    id_card(u)
    if s.auto_party or s.retreating or i>=6 or u.auto and not s.ai_held:
        var moving=s.retreating or s.auto_party
        text("Отход к фонарям" if s.retreating else ("Автобой" if moving or i<6 else "Ход противника"),356,787,29,SUN,SERIF)
        text(fit(s.note,876,21,TEXT),356,827,21,CREAM,TEXT)
        text("Выжившие идут к метке у двух фонарей. Остановить  ·  B" if s.retreating else "Скорость показа  ·  T      Меню и пауза  ·  Esc      Журнал  ·  J",356,863,18,MUTED)
        if moving:button("auto_stop","Перехватить ход",Rect2(1261,757,316,102),"B  ·  управление после текущего действия","primary",true,23,"B")
        else:button("home","К отряду",Rect2(1261,757,316,102),"Вернуть камеру к берегу","green",true,23,"Home")
        return
    var now=not game.locked()
    var ap=now and u.ap>0 and not u.work
    var can_wait=now and not u.delay and (u.ap>0 or u.mp>.05) and s.pending.size()>s.group.size()
    var tools=s.TECH[i]+"  E"
    var desc="%d ОД"%s.COST[i]+("  ·  %d зар."%u.charges if i>=4 else "")
    if u.work:
        control("mine","Добывать","2 ОД   ·   %d/3"%s.mined,"Один ход работы. После третьего оба кристалла можно вынести даже при отходе.",342,747,156,now and u.ap==2,"green")
        control("break","Взять лук  E","0 ОД","Отвлечься от жилы. Прогресс остаётся, но за незавершённую работу дадут один кристалл.",505,747,161,now)
    else:
        var label="1 ОД  ·  %d ур."%s.DMG[i]
        if i==3:label="1 ОД  ·  %d стрел"%s.tally.arrows
        control("attack",s.STRIKE[i]+"  Q",label,"Урон %d  ·  дальность %.1f м. В ближнем бою боец сам подойдёт, если хватит движения."%[s.DMG[i],s.DIST[i]],342,747,156,ap,"green")
        control("tech",tools,desc,s.TIPS[i],505,747,161,ap and not u.tech and u.ap>=s.COST[i] and (i<4 or u.charges>0))
    control("watch","Перехват  C","1 ОД","Выберите сектор. Первый противник в нём получит удар и остановится. Обычная реакция сохраняется.",673,747,170,ap and u.watch==Vector2.ZERO)
    control("reserve","Готовность  F","+1 за 1 ОД","Сохранить одну дополнительную реакцию до следующего хода. ОД списывается сразу.",850,747,179,ap)
    control("all","Все в защиту  G","+%d за %d ОД"%[u.ap,u.ap] if u.ap else "ОД исчерпаны","Обменять все оставшиеся ОД на реакции. Щит закрывает ближних только со стороны угрозы.",1036,747,205,ap)
    if i<2:
        control("face","Щит  V","0 ОД","Развернуть щит к врагам. Прикрывает бойцов в 3,65 м от ударов спереди. Не спасает от площади.",342,816,156,now)
    elif i==3 and not u.work and s.mined<3:
        control("mine","К жиле","2 ОД","Для продолжения добычи подойдите на 1,9 м к жиле.",342,816,156,u.ap==2 and now and s.nearby_vein(u))
    elif i==2 and s.veteran:
        control("borrow","Мгновение","1 раз за бой","Украденное мгновение  ·  отложить ход, но сохранить позицию в следующем раунде.",342,816,156,can_wait and not s.saved_time,"green")
    else:
        control("cycle","Сменить","Tab","Следующий союзник в текущей группе.",342,816,156,now and s.group.size()>1)
    control("bandage","Повязка  H","1 ОД  ·  %d шт."%s.tally.bandages,"Вернуть 32 здоровья себе или союзнику в 2,6 м. Можно поднять упавшего.",505,816,161,ap and s.tally.bandages>0)
    control("sprint","Рывок","1 ОД  ·  +3,5 м","До конца хода свободный выход из зоны контроля. Shift.",673,816,170,ap and not u.safe and not u.locked)
    control("delay","Отложить  X","место до конца","Выберите, после кого продолжить. Оставшиеся ОД и метры не сгорают, очередь меняется до конца боя.",850,816,179,can_wait)
    control("bot","Вручную" if u.auto else "Поручить ИИ","этот боец","Передать бойца под управление ИИ. Вернуть можно через ПКМ по его портрету.",1036,816,205,now)
    button("end","Добыть и ждать" if u.work and u.ap==2 else "Завершить ход",Rect2(1256,747,325,76),"Продолжить добычу и закончить ход Талы" if u.work and u.ap==2 else "Пробел  ·  оставшиеся ОД и метры сгорят","primary",now,22,"Пробел")
    button("withdraw_menu","Z   Общий отход",Rect2(1256,830,325,48),"К фонарям у воды. Стая продолжит атаковать.","red",now,19)

func _draw():
    if not game or not game.ground_ready:return
    build_preview()
    targets=[]
    hot=""
    hint=""
    render_ground()
    labels()
    fade(0,611,1600,140,Color("07121100"),Color("08120ff7"))
    softrect(Rect2(0,728,1600,172),Color("0c1716"))
    line(0,727,1600,727,BRASS,1.2)
    timeline()
    if s.phase=="setup":setup_bar()
    elif s.phase=="fight":play_bar()
    if s.phase!="over":
        var info=fit(prompt_line(),1480,20,TEXT)
        var tone=ALERT if preview and not preview.ok and hint=="" else CREAM
        var width=measure(info,20,TEXT)+46
        panel(Rect2(800-width*.5,681,width,38),Color("0a1616e7"),Color(THREAD,.85),9)
        text(info,800,707,20,tone,TEXT,.5,1490)
        if game.manual() and not game.locked() and s.note!="" and s.note!=info:
            text(fit(s.note,960,17,BOLD),800,666,17,SUN,BOLD,.5,970,true)
    if game.modal!="" or game.freeze or s.prompt or s.phase=="over":
        targets=[]
        hot=""
        hint=""
        sheet_view.render(self)
