extends RefCounted
## Pure encounter state. Rendering and wall-clock time cannot advance the turn order.
const Lane=preload("res://lane.gd")
const Heroes=preload("res://battle.gd")
const ORDER=[2,0,6,9,1,4,10,7,5,3,8,11]
const AMBUSH=[6,9,10,2,0,1,7,11,4,8,5,3]
const STRIDE=[5.,5.5,8.,7.,6.,6.,8.5,8.5,8.5,5.,7.5,5.]
const DMG=[28,26,23,26,28,16,32,32,32,34,52,34]
const DIST=[2.4,2.45,2.05,14.,11.,9.,1.68,1.68,1.68,12.,2.25,12.]
const ENEMIES=["Борзая I","Борзая II","Борзая III","Звонарь I","Матёрая","Звонарь II"]
const ROLES=["Страж","Второй щит","Разведчик","Стрелок","Чародейка","Лекарь"]
const FOE_HP=[83,83,83,73,186,73]
const STRIKE=["Клинок","Клинок","Выпад","Стрела","Искра","Праща"]
const TECH=["Таран","Таран","Срыв","Силок","Иней","Исцелить"]
const COST=[2,2,1,1,2,1]
const RANGE=[2.5,2.5,9.,12.,11.,8.]
const TIPS=[
    "Толкнуть на 2 м и сбить замах. 40 урона.",
    "Толкнуть на 2 м и сбить замах. 40 урона.",
    "Метнуть нож на 9 м. 15 урона и срыв замаха. Один раз за ход.",
    "Опутать на 12 м. 14 урона. Враг теряет движение на своём следующем ходу.",
    "Иней на 11 м. 31 урона в радиусе 2,8 м. Враги пропускают движение. Два заряда за бой.",
    "Восстановить 42 здоровья или поднять союзника на расстоянии до 8 м. Два заряда за бой."
]
const GUARD_DIST=3.65
const PICK_GOAL=3
const BEACON=2.65
var map=Lane.new()
var g
var units=[]
var order=[]
var pending=[]
var group=[]
var active=-1
var phase="setup"
var turn=0
var rev=0
var logbook=[]
var note=""
var jobs=[]
var prompt={}
var impacts=[]
var motion={}
var delay=.0
var mined=0
var finished=""
var tally={}
var fatigued=false
var veteran=false
var saved_time=false
var miracle=false
var formation=0
var seed_no=0
var settings={"prompt":false,"stop":true,"speed":1,"ignore":false}
var auto_party=false
var retreating=false
var silent=false
var done_reason=""
var ai_held=false

func setup(world):
    g=world
    if not map.setup(g,units):return false
    reset()
    return true

func alive(id):
    return id>=0 and id<units.size() and units[id].hp>0 and not units[id].gone

func count_side(heroes):
    var n=0
    for u in units:
        if alive(u.id) and (u.id<6)==heroes:n+=1
    return n

func name_of(id):
    return units[id].name if id>=0 and id<units.size() else "—"

func log_line(s):
    note=s
    logbook.append(s)
    if logbook.size()>140:logbook.pop_front()

func mark(t,id,p,to=Vector2.ZERO,qty=0,slot=-1):
    impacts.append({"type":t,"id":id,"pos":p,"to":to,"amount":qty,"skill":slot})
    rev+=1

func initial_initiative(id):
    return 16-(AMBUSH if formation==1 else ORDER).find(id)

func reset(layout=0,variation=0,deep=false,wounded=false):
    fatigued=wounded
    formation=layout
    veteran=deep
    seed_no=variation
    saved_time=false
    miracle=false
    retreating=false
    auto_party=false
    ai_held=false
    phase="setup"
    turn=0
    delay=0.
    logbook.clear()
    note=""
    done_reason=""
    active=0
    mined=0
    finished=""
    jobs.clear()
    impacts.clear()
    prompt={}
    motion={}
    units.clear()
    tally={"lost":0,"heal":0,"wards":0,"cuts":0,"readied":0,"falls":0,"prompts":0,"escaped":0,"bandages":2,"arrows":12,"events":0,"interrupted":0}
    order=(AMBUSH if formation==1 else ORDER).duplicate()
    if wounded:tally.bandages=1
    tally["supply"]=tally.bandages
    pending.clear()
    group.clear()
    var spots=[Vector2(3.35,3.8),Vector2(-3.55,3.8),Vector2(2.6,7.3),Vector2(.0,.32),Vector2(1.05,4.7),Vector2(-1.28,5.25)]
    if formation==1:
        spots=[Vector2(.1,2.8),Vector2(-1.75,2.1),Vector2(1.9,1.8),Vector2(0.,.32),Vector2(4.6,5.4),Vector2(-4.75,5.8)]
    var foes=[Vector2(9.4,5.8),Vector2(10.3,1.7),Vector2(-9.75,4.9),Vector2(12.,8.5),Vector2(8.7,9.3),Vector2(-11.8,8.65)]
    var rng=RandomNumberGenerator.new()
    rng.seed=380+variation
    for f in foes:
        var q=f
        if variation>0:
            q.x+=rng.randf_range(-.6,.6)
            q.y+=rng.randf_range(-.9,.9)
            if variation%2==1:q.x=-q.x
        spots.append(q)
    for i in 12:
        var pos=map.free_near(map.at(spots[i].x,spots[i].y),i,3.)
        var aim=map.down
        if i in [0,1]:aim=map.across*(1 if i==0 else -1)
        if i==3:aim=-map.down
        if i>=6:aim=pos.direction_to(map.mid)
        var hp=Heroes.HEALTH[i] if i<6 else FOE_HP[i-6]
        var kind="human" if i<6 else ("brute" if i==10 else ("listener" if i in [9,11] else "hound"))
        units.append({
            "id":i,"name":Heroes.PEOPLE[i] if i<6 else ENEMIES[i-6],"kind":kind,
            "hp":roundi(hp*.53) if i<6 and wounded else int(hp),"max_hp":int(hp),"pos":pos,"face":aim,"guard_dir":aim,
            "ap":0,"rp":0,"mp":.0,"delay":false,"began":false,"tech":false,"gone":false,"locked":false,
            "watch":Vector2.ZERO,"wind":false,"aim":Vector2.ZERO,"pin":false,
            "charges":1 if wounded else 2,"work":i==3,"auto":false,"safe":false,"acted":false,"guarded":false,"retreated":false
        })
    rev+=1

func start():
    if phase!="setup":return false
    phase="fight"
    for u in units:u.rp=0 if formation==1 and u.id<6 else 1
    round_start()
    return true

func round_start():
    turn+=1
    log_line("Раунд %d   ·   Стая у жилы"%turn)
    pending=order.duplicate()
    group.clear()
    for u in units:
        u.began=false
        u.delay=false
        u.acted=false
    # Actions that last to the next personal turn expire on first activation only.
    next_group()

func begin(id):
    var u=units[id]
    if u.began:return
    u.began=true
    u.ap=2 if id<6 else 1
    if turn>1:u.rp=1
    u.mp=0. if u.pin else STRIDE[id]
    u.locked=u.pin
    u.pin=false
    u.guarded=false
    u.watch=Vector2.ZERO
    u.safe=false
    u.tech=false

func next_group():
    if phase!="fight":return
    group.clear()
    for id in pending.duplicate():
        if not alive(id):
            pending.erase(id)
            continue
        if group and (id>=6 or group[0]>=6):break
        group.append(id)
        begin(id)
        if id>=6:break
    if group.is_empty():
        if count_side(true)>0 and count_side(false)>0:round_start()
        return
    active=group[0]
    if active<6:
        for i in group:
            if not units[i].auto:
                active=i
                break
    rev+=1

func choose(i):
    if phase=="setup" and i>=0 and i<6:
        active=i
    elif phase=="fight" and i<6 and i in group and alive(i) and jobs.is_empty() and prompt.is_empty():
        active=i
    else:return false
    rev+=1
    return true

func pass_turn(id):
    pending.erase(id)
    group.erase(id)
    units[id].acted=true
    if phase=="fight":next_group()
    rev+=1

func can_wait(id,after):
    if phase!="fight" or id not in group or id>=6 or units[id].delay or after not in pending or not alive(after):return false
    if not units[id].ap and units[id].mp<.05:return false
    var index=pending.find(after)
    return index>=group.size()

func postpone(id,after,borrow=false):
    if not can_wait(id,after):return false
    if borrow and (id!=2 or not veteran or saved_time):return false
    if borrow:saved_time=true
    var u=units[id]
    u.delay=true
    pending.erase(id)
    pending.insert(pending.find(after)+1,id)
    if not borrow:
        order.erase(id)
        order.insert(order.find(after)+1,id)
    log_line("%s  ·  после «%s»  ·  %d ОД, %.1f м"%[u.name,name_of(after),u.ap,u.mp])
    next_group()
    return true

func in_contact(u,v,p):
    return p.distance_to(v.pos)<=DIST[v.id]+.001 and g.ray(p,v.pos) and v.id not in [3,4,5,9,11]

func covers(u,p,threat=Vector2.INF):
    if settings.ignore or u.id>1 or not alive(u.id) or u.rp<1:return false
    if p.distance_to(u.pos)>GUARD_DIST or not g.ray(p,u.pos):return false
    if threat.is_finite() and u.pos.direction_to(threat).dot(u.guard_dir)<-.025:return false
    return true

func ready_for(u,p):
    if u.watch==Vector2.ZERO or u.pos.distance_to(p)>DIST[u.id]+.001:return false
    return u.pos.direction_to(p).dot(u.watch)>=.64 and g.ray(u.pos,p)

func covers_list(u):
    var seen=[]
    for v in units.slice(0,6):
        if v.id!=u.id and alive(v.id) and covers(u,v.pos):seen.append(v.name)
    return ", ".join(seen) if seen else "только себя"

func nearby_vein(u):
    return u.pos.distance_to(map.home)<1.9 and g.ray(u.pos,map.home)

func escaped(u):
    return u.pos.distance_to(map.exit_at)<=BEACON

func line_of_fire(a,b):
    return g.ray(a,b)

func plan(id,verb,point=Vector2.INF,target=-1):
    var out={"ok":false,"id":id,"verb":verb,"point":point,"target":target,"cost":0,
        "path":[],"length":0.,"damage":0,"reason":"","risk":[]}
    if not alive(id):return fail(out,"Боец недоступен")
    var u=units[id]
    if phase=="setup":
        if formation==1:return fail(out,"Засада  ·  перестроиться уже не успеть")
        if id>=6 or verb!="walk":return fail(out,"Выберите искателя")
        if not point.is_finite() or not map.open(point,id):return fail(out,"Здесь нельзя встать")
        if point.distance_to(map.at(0.,4.))>5.8:return fail(out,"Позиция вне караула  ·  5,8 м от середины отряда")
        out.path=map.path(u.pos,point,id)
        if out.path.is_empty():return fail(out,"Нет пути")
        out.length=map.length(u.pos,out.path)
        out.ok=true
        return out
    if phase!="fight" or id not in group:return fail(out,"Сейчас действует другой боец")
    var v=units[target] if target>=0 and target<units.size() else null
    if verb=="walk":
        if u.work:return fail(out,"Тала занята  ·  сначала отзовите её от жилы")
        if u.mp<.05:return fail(out,"Движение исчерпано")
        if not point.is_finite() or not map.open(point,id):return fail(out,"Камень, вода или занятое место")
        out.path=map.path(u.pos,point,id)
        if not out.path:return fail(out,"Нет пути")
    elif verb=="face":
        if id>1 or not point.is_finite() or u.pos.distance_to(point)<.12:return fail(out,"Укажите направление щита")
    elif verb in ["reserve","all","watch","bandage","mine","aid","break","sprint","attack","tech"]:
        out.cost=1
        if verb=="all":out.cost=u.ap
        if verb=="mine":out.cost=2
        if verb=="tech":out.cost=COST[id]
        if verb=="break":out.cost=0
        if verb not in ["mine","break"] and u.work:return fail(out,"Сначала отзовите Талу")
        if u.ap<out.cost or (u.ap==0 and verb!="break"):return fail(out,"Недостаточно очков действия")
        match verb:
            "watch":
                if u.watch!=Vector2.ZERO:return fail(out,"Приём уже подготовлен")
                if not point.is_finite() or u.pos.distance_to(point)<.12:return fail(out,"Укажите сектор перехвата")
                if id==3 and tally.arrows<=0:return fail(out,"Нет стрел")
            "sprint":
                if u.locked:return fail(out,"Движение сковано")
                if u.safe:return fail(out,"Рывок уже использован")
            "bandage","aid":
                if tally.bandages<=0:return fail(out,"Повязок больше нет")
                if not v or v.id>=6 or v.gone:return fail(out,"Выберите своего бойца")
                if v.hp>=v.max_hp:return fail(out,"Здоровье уже полное")
                if v.pos.distance_to(u.pos)>2.6 or not g.ray(u.pos,v.pos):return fail(out,"Подойдите на 2,6 м к союзнику")
            "mine":
                if id!=3 or not nearby_vein(u):return fail(out,"Тале нужно подойти к жиле на 1,9 м")
                if mined>=PICK_GOAL:return fail(out,"Кристаллы уже в поклаже")
            "break":
                if not u.work:return fail(out,"Добыча не идёт")
            "attack","tech":
                var med=id==5 and verb=="tech"
                if not v or v.gone or (v.id<6)!=med:return fail(out,"Нужна цель  ·  союзник" if med else "Нужна цель  ·  противник")
                if not med and not alive(target):return fail(out,"Цель уже повержена")
                if med and v.hp>=v.max_hp:return fail(out,"Здоровье уже полное")
                if id==3 and tally.arrows<=0:return fail(out,"Нет стрел")
                if verb=="tech" and u.tech:return fail(out,"Приём уже применён на этом ходу")
                if verb=="tech" and id>=4 and u.charges<=0:return fail(out,"Заряды закончились")
                var r=RANGE[id] if verb=="tech" else DIST[id]
                out.damage=[40,40,15,14,31,42][id] if verb=="tech" else DMG[id]
                out.point=v.pos
                if u.pos.distance_to(v.pos)>r+.001 or not line_of_fire(u.pos,v.pos):
                    if r>3.:return fail(out,"Дальность %.1f м  ·  до цели %.1f м"%[r,u.pos.distance_to(v.pos)] if u.pos.distance_to(v.pos)>r else "Скала закрывает цель")
                    out.path=map.approach(u,v,r)
                    if not out.path:return fail(out,"Нет подхода")
    else:return fail(out,"Неизвестный приказ")
    if out.path:
        out.length=map.length(u.pos,out.path)
        if out.length>u.mp+.001:return fail(out,"Нужно %.1f м  ·  есть %.1f м"%[out.length,u.mp])
        if out.length<.05:return fail(out,"Вы уже здесь")
        if not u.safe:
            for foe in units.slice(6):
                if alive(foe.id) and foe.rp>0 and in_contact(u,foe,u.pos):
                    for step in out.path:
                        if not in_contact(u,foe,step):
                            out.risk.append(foe.id)
                            break
    out.ok=true
    return out

func fail(out,reason):
    out.reason=reason
    return out
