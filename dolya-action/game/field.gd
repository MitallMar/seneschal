extends "res://town.gd"
const SKILL_TEXT=[
    ["Держать щит. Гасит почти весь урон на две секунды.","Круговой удар. Разозлить стаю и перетянуть на себя."],
    ["Прикрыть ближайших товарищей щитом.","Рвануть вперёд и оглушить тех, кто на пути."],
    ["Прервать замах ближайших противников.","Выпад на три метра с сильным ударом."],
    ["Послать две стрелы в одну цель.","Замедлить и сбить замах выстрелом."],
    ["Взорвать огонь в точке под курсором.","Сковать холодом всех в круге."],
    ["Восстановить здоровье раненого у курсора.","Защитить ближайших людей от ударов."]
]
func label_at(p,s,col=CREAM):
    var w=measure(s,17,BOLD)+24
    var x=clampf(p.x,12+w*.5,1588-w*.5)
    panel(Rect2(x-w*.5,p.y-22,w,32),Color("0a1413e6"),Color(col,.6),6)
    text(s,x,p.y,17,col,BOLD,.5,w-14)

func in_field(p):
    return p.y>=134 and p.y<721 and p.x>10 and p.x<1590

func tags():
    for f in trip.nodes+trip.drops:
        if not f.live:continue
        var p=game.screen(f.pos,.86)
        if not in_field(p):continue
        var show=game.keys.has(KEY_TAB) or mouse.distance_to(p)<61.
        var tint=BRASS
        var title=trip.prompt(f)
        if f.type=="sample":
            if f.empty or f==trip.job:continue
            if f.known and f.kind=="mica":
                if f.flash<=0 and not show:continue
                title="Слюда"
                tint=MUTED
            elif not f.known:
                if f.flash<=0 and not show:continue
                title="?    Скол"
            elif f.known:
                title=trip.PRIZE[f.kind]
                tint=MINT
            if f.flash<=0 and not show:
                jewel(p.x,p.y,4,tint)
                continue
        if f.type=="loot":
            if f.qty<=0:continue
            if not show:
                jewel(p.x,p.y,6.,INK)
                jewel(p.x,p.y,5.,BRASS,false)
                continue
            title=ledger.GOODS[f.k][0]
        if f.type=="lift" and not show and trip.time<8.:continue
        if f.type in ["talk","post"]:p.y-=55.
        if title=="" or f==trip.focus:continue
        jewel(p.x,p.y,5.,tint)
        if not trip.b.danger or show:label_at(p-Vector2(0,22),title,tint)

func separated(position,used,span):
    var result=position
    for i in 12:
        var collision=false
        for other in used:
            if absf(other.x-result.x)<span and absf(other.y-result.y)<20.:
                result.y-=20.
                collision=true
                break
        if not collision:break
    used.append(result)
    return result

func world_overlay():
    for ring in trip.rings:
        var c=game.screen(ring[0])
        var r=ring[1]*900./game.size_m*ring[2]/.85
        draw_set_transform(c,0.,Vector2(1.,.80))
        draw_arc(Vector2.ZERO,r,0.,TAU,92,Color(MINT,.85-ring[2]),2.4,true)
        draw_set_transform(Vector2.ZERO)
    if game.target_ping.size():
        var pos=game.screen(game.target_ping[0])
        draw_arc(pos,13.,0.,TAU,26,MINT,1.8,true)
        jewel(pos.x,pos.y,5,MINT)
    tags()
    var bars=[]
    var numbers=[]
    for u in trip.seen_actors:
        if u.id<0:
            if u.id==-3 and trip.errands.helped:
                var label=game.screen(u.pos,2.4)
                if in_field(label):text("Яр",clampf(label.x,20.,1580.),label.y,17,MINT,BOLD,.5,90,true)
            continue
        var enemy=u.id>=6
        if enemy and u.hp<=0:continue
        var p=game.screen(u.pos,1.62 if enemy else 2.32)
        if not in_field(p):continue
        if u.hp<=0:
            label_at(p,"F   "+u.name,ALERT)
            continue
        var col=ALERT if enemy else PERSON[u.id]
        var pick=not enemy and u.id==trip.b.active
        var info=game.keys.has(KEY_TAB) or (enemy and game.enemy_at(mouse)==u.id and not game.firing)
        if enemy and u.kind=="brute":p.y-=16
        if enemy or u.hp<u.max_hp or info or trip.b.danger:
            p=separated(p,bars,49.)
            var w=72. if enemy and u.kind=="brute" else 48.
            draw_rect(Rect2(p.x-w*.5-2,p.y-2,w+4,9),Color("090d0d"))
            draw_rect(Rect2(p.x-w*.5,p.y,w*u.hp/u.max_hp,5),Color("e05641") if enemy else col)
            if info or (enemy and u.kind!="hound" and game.paused):
                text(u.name,clampf(p.x,90.,1510.),p.y-7,16,col,BOLD,.5,190,true)
        if pick:
            var y=p.y-12 if not info else p.y-36
            draw_colored_polygon(PackedVector2Array([Vector2(p.x-7,y),Vector2(p.x+7,y),Vector2(p.x,y+7)]),col)
    for entry in game.floats:
        var p=game.screen(entry[0],2.42)+Vector2(entry[4],-52.*entry[3])
        p=separated(p,numbers,29.)
        if in_field(p):text(entry[1],clampf(p.x,40.,1560.),p.y,21,Color(entry[2],minf(1.,(.88-entry[3])*3.)),BOLD,.5,90,true)
    if game.box_start.is_finite():
        var bounds=Rect2(game.box_start,mouse-game.box_start).abs()
        draw_rect(bounds,Color(MINT,.08))
        draw_rect(bounds,MINT,false,1.4)

func waypoint():
    var h=trip.hero()
    var to=game.g.places.mouth
    var title="Подъём"
    if trip.following and not trip.route.is_empty():
        to=trip.route.back()
        title="По следам"
    else:
        to=trip.errands.next
        title=trip.errands.destination
    if trip.flag.is_finite() and not trip.following:
        to=trip.flag
        title="Моя метка"
    var compass=Vector2(801,56)
    var d=h.pos.distance_to(to) if trip.following or trip.flag.is_finite() else trip.errands.distance
    var dir=(game.screen(to)-game.screen(h.pos)).normalized()
    if dir==Vector2.ZERO:dir=Vector2.UP
    if not trip.guide:dir=Vector2.UP.rotated(game.yaw)
    var side=dir.orthogonal()
    draw_circle(compass,33,Color("101817ce"))
    draw_circle(compass,32,BRASS,false,1.2,true)
    for i in 16:
        var v=Vector2.UP.rotated(i*TAU/16.+game.yaw)
        draw_line(compass+v*(25 if i%4==0 else 29),compass+v*32.,MUTED,1.,true)
    var north=compass+Vector2.UP.rotated(game.yaw)*32
    jewel(north.x,north.y,4,ALERT)
    draw_colored_polygon(PackedVector2Array([compass+dir*24.,compass-dir*15.+side*9.,compass-dir*8.,compass-dir*15.-side*9.]),BRASS)
    jewel(compass.x,compass.y,3,INK)
    if trip.guide:
        text("%s   ·   %d м"%[title,roundi(d)],800,114,19,CREAM,BOLD,.5,290,true)
        if d>4. and not trip.b.danger and not trip.following:
            var vec=game.screen(to)-game.screen(h.pos)
            var k=minf(.79,minf(562./maxf(1.,absf(vec.x)),236./maxf(1.,absf(vec.y))))
            var q=game.screen(h.pos)+vec*k
            if in_field(q):
                draw_polyline(PackedVector2Array([q-dir*12.+side*10.,q,q-dir*12.-side*10.]),INK,6.,true)
                draw_polyline(PackedVector2Array([q-dir*12.+side*10.,q,q-dir*12.-side*10.]),BRASS,3.,true)
    if hit("guide",Rect2(730,17,142,101),"V    Указатель к вехам. Красная отметка — север."):draw_circle(compass,36.,BRASS,false,1.3,true)

func ability_row():
    var h=trip.hero()
    var names=trip.b.skill_names(h.id)
    var tips=SKILL_TEXT[h.id]+["Уклонение в сторону движения или курсора.","Осмотреть скалу. У Талы радиус 14 м, у остальных 9,5 м."]
    for i in 4:
        var x=612+i*130
        var r=Rect2(x,793,122,78)
        var cooldown=h.cd[i] if i<3 else trip.scan
        var over=hit(["q","e","shift","r"][i],r,tips[i])
        var shade=BRASS if i<3 else MINT
        panel(r,Color("14201df5"),CREAM if over else Color(shade,.7),7,1.4)
        if cooldown>0:
            draw_rect(Rect2(x+5,798,112,68),Color("080907b0"))
            text("%.1f"%cooldown,x+61,825,22,ALERT,BOLD,.5)
        else:tag(["Q","E","Shift","R"][i],x+34,804,54,shade)
        text(names[i] if i<3 else "Осмотр",x+61,856,18,CREAM if cooldown<=0 else FAINT,BOLD,.5,116)
    var focus=trip.prompt(trip.focus)
    if focus!="" and (trip.job.is_empty() or trip.focus.get("type","")=="aid"):
        button("f","F    "+focus,Rect2(622,722,493,52),"Действие рядом с выбранным искателем","primary",true,21)
    elif not trip.job.is_empty():
        var w=trip.b.heroes[trip.job_id]
        panel(Rect2(626,718,483,61),INK,BRASS)
        text("%s   ·   Добыча   %d%%    ·    X  Прервать"%[w.name,trip.job.progress*100],866,750,20,CREAM,BOLD,.5,458)
        draw_rect(Rect2(641,762,452*trip.job.progress,6),BRASS)
    elif trip.following:
        label_at(Vector2(868,753),"Быстрый ход ×3    ·    H  Остановиться" if game.keys.has(KEY_B) else "По следам    ·    Удерживайте B для ускорения",MINT)
    elif trip.b.danger or trip.time<38.:
        text("ЛКМ   Удар       ПКМ   Идти или атаковать",868,762,19,CREAM,BOLD,.5,486,true)
    elif game.group.size():
        label_at(Vector2(865,755),"Выбрано  %d   ·   ПКМ  Приказ"%game.group.size())
    var m=trip.carrying
    var v=trip.limit
    text("Поклажа   %d / %d кг    ·    %d / %d л"%[m.x,v.x,m.y,v.y],1565,776,20,CREAM,BOLD,1,400,true)
    button("t","T   Повязка  "+str(trip.meds),Rect2(1146,794,202,36),"Перевязать активного искателя","green",trip.meds>0,17)
    button("h","H   К подъёму",Rect2(1357,794,208,36),"Идти по своим следам. При тревоге отряд остановится.","normal",true,17)
    button("g","G   Караул",Rect2(1146,836,202,36),"Занять позиции вокруг добытчика или ведущего","normal",true,17)
    button("z","Z   Сбор",Rect2(1357,836,208,36),"Снять посты и отступать вместе","normal",true,17)

func field_screen():
    world_overlay()
    fade(0,0,W,157,Color("050c0df8"),Color.TRANSPARENT)
    fade(0,698,W,202,Color.TRANSPARENT,Color("050907fa"))
    var task=trip.errands
    var title=task.GOALS[task.path_id]
    if task.path_id==0 and trip.bag.has("rare"):title="Донести до подъёма"
    if task.path_id==1:
        if task.helped:title="Вывести Яра"
        elif ledger.state.aided:title="Красный край"
    if task.path_id==2:
        if ledger.state.forged:title="Западный пост"
        elif task.delivered:title="Вернуться с распиской"
        elif trip.bag.get("iron",0)<2:title="Чёрная коса  ·  %d / 2"%trip.bag.get("iron",0)
    if trip.b.danger:title="Отбить нападение"
    if trip.following:title="К подъёму"
    heading(title,"Ярус I    /    Старое озеро    /    "+timecode(trip.time))
    tabs()
    waypoint()
    var waiting=game.paused
    button("pause","Пробел    ·    Дальше" if waiting else "Пробел    ·    Пауза",Rect2(1343,81,229,40),"Меняйте бойца и отдавайте приказы, пока время стоит.","primary" if waiting else "normal",true,18)
    if waiting:
        panel(Rect2(515,137,570,78),Color("101817ea"),BRASS)
        caps("Пауза  /  приказов "+str(game.pending.size()),800,167,BRASS,17,.5)
        text("ЛКМ  рамка      ПКМ  приказ      Backspace  снять",800,198,19,CREAM,TEXT,.5,549)
        for act in game.pending:
            if act.act=="order":
                var a=game.screen(act.where)
                if in_field(a):jewel(a.x,a.y,9,MINT,false)
    else:
        var y=119
        for t in trip.toasts:
            var alpha=clampf(t[1]*1.7,0.,1.)
            var w=minf(measure(t[0],18,BOLD)+32,675.)
            panel(Rect2(28,y-26,w,35),Color(INK,.79*alpha),Color(THREAD,.7*alpha),5)
            text(t[0],43,y,18,Color(CREAM,alpha),BOLD,0,655,true)
            y+=40
    faces_row(36,762)
    ability_row()
