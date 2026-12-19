extends "res://hud.gd"

const CARD_X=1043.
const BODY_X=1080.
const EDGE=1513.
const CW=433.
const PANEL_W=508.

func destination(id,x,y,base,title_str,tip):
    var active=(inn==id or id=="scales" and inn in ["receipt","details"] or id=="inn" and inn in ["morning","done"])
    if id=="exit" and trip.rested:active=true
    var style=BRASS if active else CREAM
    var width=measure(title_str,22,SERIF)+52
    var box=Rect2(x-width/2,y-22,width,43)
    var over=hit("town:"+id,box.grow(6),tip)
    line(x,y+21,x,base,Color(INK,.84),4)
    line(x,y+21,x,base,BRASS,1.66)
    jewel(x,base,8,INK)
    jewel(x,base,5,style,active or over)
    panel(box,Color("263b34") if over else Color("0d1715f5"),CREAM if over else style,10,1.5)
    text(title_str,x,y+7,22,style,SERIF,.5,width-24,true)

func town():
    destination("sister",238,396,478,"Канатная Лады","Дом сестры у переправы")
    destination("inn",646,202,268,"Постоялый двор","Поговорить с Талой или отдохнуть")
    destination("scales",906,363,453,"Крытый ряд","Скупщик, сборы и делёж")
    destination("exit",1228,166,218,"К лабиринту","Собрать людей у входа")
    if inn!="":
        town_card()
    elif trip.phase=="market":
        voice("Крытый ряд","Оценщик кивнул с крыльца. Нас уже ждут.",[
            ["town:trade","К весам","Узнать цену до продажи"]])
    elif trip.rested:
        voice("У переправы","Пора проверить, что осталось у зарубки.",[
            ["town:gate","Снова вниз","Выбрать дорогу следующей вылазки"]])
    elif trip.gesture=="":
        voice("Вечер в Устье","До темноты можно ещё заехать к Ладе или посидеть с Талой.",[
            ["town:bed","Во двор","Отдохнуть или выбрать дело"],["town:family","К Ладе","Заглянуть к сестре"]])
    else:
        voice("Постоялый двор","Своё на сегодня сделали. Дальше нужен отдых.",[
            ["sleep","Отдохнуть  ·  "+trip.coin(trip.lodging())+" мед.","Постой и лечение уже учтены"]])

func town_frame(kicker,head):
    folio(Rect2(CARD_X,249,PANEL_W,464),BRASS,16)
    cross("back",1509,292)
    caps(kicker,BODY_X,297,BRASS,15,0,379)
    text(head,BODY_X,348,32,CREAM,SERIF,0,CW)
    rule(BODY_X,371,CW)

func town_button(key,title_s,yy,primary=false,allowed=true,explain=""):
    button(key,title_s,Rect2(BODY_X,yy,CW,47),explain,"primary" if primary else "normal",allowed,20)
    if primary and allowed:main_action=key

func town_card():
    var r=trip.invoice
    var sold=trip.settled
    var late=r.at>trip.CLOSE
    var stay=trip.lodging()
    var cash=trip.purse
    var min_cash=cash-stay
    var shelter_cost=trip.coin(stay)
    match inn:
        "scales":
            town_frame("Крытый ряд   /   Торг","Сколько возьмут")
            var line1="Три фитилька" if r.n==3 else "Два разрозненных" if r.n==2 else "Фитильки"
            measure_row(line1,trip.coin(r.wick_q)+" мед.",BODY_X,415,CW)
            measure_row("Железо на скобы",trip.coin(r.ore_q)+" мед.",BODY_X,452,CW)
            var why="На огоньки есть заказ до шести. Вашу связку берут целиком."
            if not r.n:why="Огоньков нет. Принимают только то, что вы принесли."
            elif r.n==2:why="Заказчику нужна полная связка. Скупщик даст по шесть за камень."
            elif late:why="Заказ уже закрыт. После шести за связку дают только 24 медяка."
            para(why,BODY_X,498,CW,19,MUTED,TEXT,26,2)
            measure_row("Ваша доля",trip.coin(r.share)+" мед.",BODY_X,568,CW,CREAM,MINT)
            town_button("sell","Продать и разделить" if r.gross else "Закрыть выход без продажи",584,true)
            town_button("town:details","Как делим",640)
        "receipt":
            town_frame("Крытый ряд   /   После дележа","Ваша доля")
            text("+"+trip.coin(r.share)+" мед.",BODY_X,437,43,MINT,SERIF,0,CW)
            text("На всю артель выручили "+trip.coin(r.gross)+" мед.",BODY_X,478,20,MUTED,TEXT,0,CW)
            var message="На постой уйдёт 3 медяка. После отдыха останется "+trip.coin(min_cash)+"." if not trip.injured else "Постой и перевязки за два дня обойдутся в 5 медяков."
            if trip.rested:message="За постой и помощь уже заплачено. В кошеле "+trip.coin(cash)+" мед."
            para(message,BODY_X,523,CW,21,CREAM,TEXT,29,2)
            town_button("town:bed" if not trip.rested else "town:gate","К постоялому двору" if not trip.rested else "К выходу",584,true)
            town_button("town:details","Откуда эта сумма",640)
        "details":
            folio(Rect2(CARD_X,249,PANEL_W,464),BRASS,16)
            cross("back",1509,292)
            caps("У весов   /   В медяках",BODY_X,300,BRASS,15,0,370)
            var values=[
                ["За добычу",r.gross],["Пошлина владетелю", -r.duty],["Взнос гильдии",-r.dues],
                ["Припасы из котла",-r.prep],["Перевоз", -r.fare]]
            for i in values.size():measure_row(values[i][0],trip.coin(values[i][1]),BODY_X,347+32*i,CW)
            line(BODY_X,498,EDGE,498,THREAD)
            var gain=r.share*3+r.pot
            if gain>=0:
                measure_row("К разделу на четыре доли",trip.coin(gain),BODY_X,536,CW,CREAM,MINT)
                para("Радану, Тале, Вее и в котёл по "+trip.coin(r.share)+" мед. Возврат затрат в долю не входит.",BODY_X,579,CW,19,MUTED,TEXT,25,2)
            else:
                measure_row("Из котла на убыток",trip.coin(r.pot),BODY_X,536,CW,CREAM,ALERT)
                para("Делить нечего. Недостачу покрывает общий котёл.",BODY_X,579,CW,20,MUTED,TEXT,25,2)
            town_button("town:trade","К продаже" if not sold else "К моей доле",640,true)
        "inn":
            town_frame("Общий зал   /   Тала","Свет на всю ночь")
            if not sold:
                para("Забери деньги у весов. Я пока узнаю, сколько стоит постой.",BODY_X,424,CW,23,CREAM,ITALIC,34,4)
                town_button("town:trade","К весам",626,true)
                return
            if r.n==3 and min_cash>=24:
                para("Три наших камня мастер уже отдал хозяину двора. Сложимся на оправу? С тебя шесть.",BODY_X,416,CW,22,CREAM,ITALIC,30,4)
                town_button("light","Оплатить оправу   ·   6 мед.",574,true)
            elif r.n!=3:
                para("В этот раз связку не принесли. Лампа подождёт. Ты к Ладе ещё успеешь.",BODY_X,417,CW,22,CREAM,ITALIC,31,4)
            else:
                para("За оправу просят шесть. Сперва заплатим за ночлег. Остальное потом.",BODY_X,417,CW,22,CREAM,ITALIC,31,4)
            text("На отдых отложено "+shelter_cost+" мед.",BODY_X,548,19,MINT,TEXT,0,CW)
            town_button("sleep","Только отдых   ·   "+shelter_cost+" мед.",634,r.n!=3 or min_cash<24)
        "sister":
            town_frame("Переправа   /   Лада","Родной голос")
            if trip.gesture=="sister":
                para("Забрала прядь. На перевозе говорят, что по старой дороге завтра не пройти.",BODY_X,419,CW,22,CREAM,ITALIC,31,5)
            elif trip.rested:
                para("Канат с утра ждёт у колодца. Вода поднялась. Не верьте старым меткам.",BODY_X,419,CW,22,CREAM,ITALIC,31,5)
            else:
                para("К зарубке другая артель пошла. А у меня канат по шву расползается. На смолёную прядь бы ещё пять.",BODY_X,414,CW,22,CREAM,ITALIC,31,4)
            if not sold:town_button("town:trade","Сперва к весам",625,true)
            elif trip.rested:town_button("town:gate","К выходу",625,true)
            else:
                if trip.gesture=="" and min_cash>=20:
                    town_button("sister","Дать Ладе   ·   5 мед.",574,true)
                else:
                    text("После постоя не хватит пяти медяков." if min_cash<20 else "На второе дело сегодня нет времени.",BODY_X,584,19,MUTED,TEXT,0,CW)
                town_button("town:bed","В общий зал",634)
        "done":
            var night=trip.gesture=="light"
            town_frame("Вечер   /   У переправы","Тихий свет" if night else "Новая прядь")
            para("Ночник горит. За столом с картами Тала узнала Олеша. Он только что вернулся." if night else "Лада передала деньги смольщику. Обещала поутру узнать у перевозчика, как там вода.",BODY_X,416,CW,22,CREAM,TEXT,31,4)
            text("После отдыха у вас "+trip.coin(min_cash)+" мед.",BODY_X,568,20,MINT,TEXT,0,CW)
            town_button("sleep","Отдохнуть   ·   "+shelter_cost+" мед.",624,true)
        "morning":
            var lamp=trip.gesture=="light"
            town_frame("Во дворе   /   День "+str(trip.day),"Весть от Олеша" if lamp else "Слово Лады" if trip.heard else "Снова на ногах")
            var words="За ночь новых вестей нет. У воды спросим про лодки. Если не ходят, вернёмся к развилке."
            if lamp:words="По воде не идите. Настил сняли. Я вышел гребнем, там пока сухо."
            elif trip.heard:words="Перевозчик говорит, что до вечера лодки не выйдут. Про гребень я не узнала."
            para(words,BODY_X,415,CW,22,CREAM,ITALIC,31,4)
            text("Олеш советует гребень." if lamp else "Стоит проверить обход." if trip.heard else "От пристани до развилки 10 минут.",BODY_X,550,20,MINT,TEXT,0,CW)
            var a="again" if trip.heard else "again_ridge"
            var b="again_boat" if trip.heard else "again"
            button(a,"Идти гребнем",Rect2(BODY_X,576,211,50),"Пройти около 70 минут","primary")
            button(b,"К перевозу",Rect2(BODY_X+223,576,210,50),"Проверить пристань перед выходом")
            main_action=a
            town_button("alt_map","Сверить карту",636)
        "exit":
            town_frame("У входа   /   Капитан","До следующего спуска")
            if not sold:
                para("Ещё не рассчитались с отрядом. Встречаемся у весов.",BODY_X,418,CW,22,CREAM,TEXT,31,4)
                town_button("town:trade","К весам",625,true)
            else:
                para("Радан ещё не держит щит. Дайте ему два дня. Лечение и ночлег стоят пять медяков." if trip.injured else "Всем нужен ночлег. До следующего спуска можно заглянуть к Ладе или поговорить с Талой.",BODY_X,418,CW,22,CREAM,TEXT,31,4)
                town_button("town:bed","К постоялому двору",625,true)

func place_action(id):
    if id in ["bed","inn"]:inn="morning" if trip.rested else "done" if trip.gesture!="" else "inn"
    elif id in ["gate","exit"]:inn="morning" if trip.rested else "exit"
    elif id in ["scales","trade"]:inn="receipt" if trip.settled else "scales"
    elif id=="details":inn="details"
    elif id in ["sister","family"]:
        inn="sister"
        if not trip.rested:trip.take("talk")
