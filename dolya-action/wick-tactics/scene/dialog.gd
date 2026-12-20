extends RefCounted
const WHITE=Color("f7edda")
const GOLD=Color("e3b976")
const GRAY=Color("c0c6b8")
const RED=Color("ff967d")
const GREEN=Color("85deba")

func frame(h,r,title,upper,tint=GOLD):
    h.panel(r,Color("101c1bfc"),tint,18.,1.4)
    h.panel(r.grow(-6),Color.TRANSPARENT,Color(tint,.32),15)
    var c=r.get_center().x
    h.caps(upper,c,r.position.y+43,tint,16,.5,r.size.x-66)
    h.text(title,c,r.position.y+92,33,WHITE,1,.5,r.size.x-72)
    h.rule(r.position.x+43,r.position.y+118,r.size.x-86)

func render(h):
    var m=h.game
    var e=h.s
    var tab=m.modal
    h.draw_rect(Rect2(0,0,1600,900),Color(0.01,.04,.05,.6 if not e.prompt else .15))
    if tab=="help":guide(h);return
    if tab=="log":
        frame(h,Rect2(324,73,952,752),"Журнал боя","Последние события")
        for i in 13:
            var ix=e.logbook.size()-1-i-h.log_offset
            if ix<0:break
            var msg=e.logbook[ix]
            var tint=GOLD if msg.begins_with("Раунд") else WHITE if i==0 else GRAY
            h.text(h.fit(msg,834,20,0),383,233+i*37,20,tint,0)
        if not e.logbook:h.text("Столкновение ещё не началось",800,302,23,GRAY,0,.5)
        h.text("Колесо мыши  ·  прокрутка",383,778,18,GRAY)
        h.button("close","К бою",Rect2(937,735,264,63),"","green")
        return
    if tab=="unit":
        unit_info(h)
        return
    if tab=="retry_menu" or tab=="withdraw_menu":
        var withdrawing=tab=="withdraw_menu"
        frame(h,Rect2(410,244,780,412),"Уйти к фонарям?" if withdrawing else "Новая попытка?","Глухой берег")
        var msg="Стая продолжит атаковать. Уходят только те, кто на ногах. " if withdrawing else "Бой начнётся заново с расстановки. Можно повторить подходы стаи или выбрать новый вариант."
        if withdrawing:msg+=("Оба фитилька уже с вами." if e.mined>=3 else "Незавершённая добыча будет потеряна.")
        h.para(msg,800,412,671,23,WHITE,0,32,4,.5)
        h.button("close","Отмена",Rect2(459,555,179,60))
        if not withdrawing:h.button("other","Другие фланги",Rect2(649,555,219,60))
        h.button("go" if withdrawing else "retry","Отход" if withdrawing else "Повторить",Rect2(882,555,255,60),"","primary")
        return
    if m.freeze:
        frame(h,Rect2(492,152,616,596),"Бой за фитилёк","Пауза  ·  отдельная проба")
        h.button("pause","Продолжить",Rect2(563,302,474,62),"","primary")
        h.button("help","Правила и управление",Rect2(563,380,474,56))
        h.button("label","Подписи  ·  "+("вкл." if m.show_names else "по наведению"),Rect2(563,452,474,56))
        h.button("restart_pause","Начать заново",Rect2(563,524,474,56))
        h.button("quit","Выйти из пробы",Rect2(563,626,474,60),"","red")
        return
    if e.prompt:
        var q=e.prompt
        var deep=q.savior>=0
        frame(h,Rect2(309,540,982,337),"Мгновение мастера" if deep else "Прикрыть щитом?","Прерывание  ·  "+e.name_of(q.foe),GREEN)
        h.text("%s  ·  угроза %d урона     Помочь может %s"%[e.name_of(q.victim),q.amount,e.name_of(q.savior if deep else q.blocker)],800,702,23,WHITE,2,.5,884)
        h.text("Один раз за бой. Встречный удар спасёт, только если добьёт врага." if deep else "Потратить 1 реакцию и полностью остановить этот удар?",800,743,20,GRAY,0,.5,878)
        h.button("answer_skip","Пропустить",Rect2(360,779,235,61),"","normal",true,20,"Esc")
        if deep:h.button("answer_strike","Встречный удар",Rect2(610,779,273,61),"","red",true,20,"34 урона")
        h.button("answer_save","Спасти" if deep else "Прикрыть",Rect2(900,779,339,61),"","primary",true,21,"Пробел")
        return
    if e.phase=="over":result(h)

func guide(h):
    frame(h,Rect2(215,60,1170,780),"Бой за фитилёк" if h.page==0 else "Как сберечь отряд","Памятка  ·  %d / 2"%(h.page+1))
    var items=[
        ["Цель","Отбейте стаю. Удержите Талу у скалы до победы или завершите три шага добычи и уходите с двумя кристаллами."],
        ["Перед боем","ЛКМ по бойцу и по земле меняет расстановку. В засаде враг застаёт вас на месте. В первом раунде обычных реакций нет."],
        ["На ходу","ЛКМ по земле — пройти, по врагу — ударить с подходом. Движение в метрах отдельно от двух ОД. ПКМ отменяет приказ или открывает лист цели."],
        ["Очередь","Щёлкайте по соседним союзникам в светлых рамках. Tab меняет бойца. Пробел завершает ход одного. X и портрет — ждать за выбранным до конца боя."],
        ["Камера","Колесо — масштаб. Зажатое колесо — вращение. WASD или стрелки — обзор. Home — вернуть ракурс. L — имена. F11 — полный экран."],
        ["Помощь","J — журнал. B — автобой или возврат управления. T — темп. Z — общий отход. R — повтор. Esc — меню. Ярлык запускает без звука."]
    ] if h.page==0 else [
        ["Прикрытие","Страж защищает себя и соседей в 3,65 м от ударов спереди. V и направление — развернуть щит. От красного круга нужно уйти."],
        ["Реакции","F — ещё одна реакция за 1 ОД. G — обменять остаток. У щитов это блок, у Олеша ответный удар, у остальных смягчение удара. Пока Тала занята, она не уклоняется."],
        ["Перехват","C и точка — подготовить удар по первому врагу в секторе. Обычная реакция сохраняется. За выход из контакта враг бьёт вдогонку. Shift — безопасный рывок."],
        ["Звонари","Отмечают место удара на свой следующий ход. Олеш может сорвать замах ножом, щитоносцы — тараном. Иней Веи останавливает движение, но не замах."],
        ["Добыча","За ход Талы можно продолжить работу или взять лук. Вернуться к жиле можно с 2 ОД. Если к победе Тала отвлеклась и не закончила, останется один кристалл."],
        ["Дары глубины","На той же карте Олеш один раз ждёт без потери места. Радан, Рута или Олеш в 5,4 м могут спасти союзника без реакции. Для выбора выключите автобой."]
    ]
    for i in items.size():
        var y=222+i*87
        h.text(items[i][0],264,y,22,GOLD,2,0,184)
        h.para(items[i][1],460,y,868,20,WHITE,0,25,3)
    h.button("next_help","Ещё  →" if h.page==0 else "←  Назад",Rect2(269,747,264,56))
    h.button("close","Закрыть   ·   Esc",Rect2(1020,747,303,56),"","primary")

func unit_info(h):
    var e=h.s
    var u=e.units[h.game.inspected]
    var i=u.id
    var friend=i<6
    frame(h,Rect2(355,123,890,655),u.name,e.ROLES[i] if friend else "Противник",h.PERSON[i] if friend else RED)
    if friend:h.portrait(i,Rect2(411,270,173,191))
    else:h.symbol(i,Vector2(502,370),RED)
    for k in 5:
        var name_label=["Здоровье","Инициатива в начале","Движение","Урон","Дальность"][k]
        var value=["%d / %d"%[u.hp,u.max_hp],str(e.initial_initiative(i)),"%.1f м"%e.STRIDE[i],str(e.DMG[i]),"%.2f м"%e.DIST[i]][k]
        h.text(name_label,617,294+38*k,20,GRAY,0)
        h.text(value,1179,294+38*k,21,WHITE,2,1.)
    h.rule(411,482,768)
    var msg=""
    if friend:
        msg=e.TECH[i]+"  ·  "+e.TIPS[i]
        if i<2:msg+=" Щит прикрывает соседей в радиусе 3,65 м от ударов спереди."
        if i==3:msg+=" Стрел в колчане: "+str(e.tally.arrows)+"."
    elif u.kind=="listener":msg="Метка на земле. В начале своего следующего хода бьёт по всем в радиусе 2,42 м. Сбейте замах или выйдите из круга."
    elif u.kind=="brute":msg="Тяжёлый укус. Тянется к ближней линии щитов. Подготовленный удар остановит сближение."
    else:msg="Рвётся к лучнице, лекарю и магу. Выход из её досягаемости подставит под удар. Для безопасного отхода есть рывок."
    h.para(msg,414,529,760,22,WHITE,0,30,4)
    if friend:h.button("switch_ai","Управлять вручную" if u.auto else "Поручить ИИ",Rect2(418,673,337,62),"","green")
    h.button("close","Закрыть",Rect2(882,673,302,62),"","primary")

func result(h):
    var e=h.s
    var names={"won":"Жила удержана","single":"Берег свободен","lost":"Отряд пал","fled":"Отряд отступил","clear":"Бой окончен","night":"Стемнело"}
    var crystals=2 if e.mined==3 and e.finished not in ["lost","night"] else (1 if e.finished=="single" else 0)
    var color=GOLD if crystals else RED
    frame(h,Rect2(336,118,928,664),names.get(e.finished,"Итог"),"У Старого озера  ·  Глухой берег",color)
    h.text("Два целых фитилька" if crystals==2 else ("Один целый фитилёк" if crystals==1 else "Добычу вынести не удалось"),800,300,30,color,1,.5,828)
    var t=e.tally
    var living=0
    for u in e.units.slice(0,6):
        if u.hp>0:living+=1
    var rows=[["Раундов",e.turn],["На ногах","%d из 6"%living],["Получено урона",t.lost],["Блоков",t.wards],["Сбито замахов",t.interrupted],["Здоровья возвращено",t.heal],["Потрачено повязок",t.supply-t.bandages],["Потрачено стрел",12-t.arrows]]
    for k in 8:
        var x=391+(k%2)*432
        var y=375+floori(k/2.)*52
        h.text(rows[k][0],x,y,20,GRAY,0)
        h.text(str(rows[k][1]),x+378,y,22,WHITE,2,1.)
        h.line(x,y+13,x+378,y+13,h.DIM)
    var seconds=floori(h.game.elapsed)
    var recap="Время %02d:%02d    ·    Выбор реакции %d    ·    Перехваты %d    ·    Падения %d"%[floori(seconds/60.),seconds%60,t.prompts,t.readied,t.falls]
    h.text(recap,800,607,19,GRAY,0,.5,826)
    h.button("retry","Повторить",Rect2(395,657,257,72),"","primary",true,21,"Enter")
    h.button("other","Другие фланги",Rect2(664,657,270,72))
    h.button("log","Журнал",Rect2(947,657,150,72))
    h.button("quit","Выход",Rect2(1110,657,104,72))
