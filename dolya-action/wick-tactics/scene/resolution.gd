extends "res://encounter.gd"
## Orders are revalidated on resolution. Only the small continuation queue can
## lead into a reaction. Secondary damage never opens another reaction window.

func end_battle(key):
    if phase=="over":return
    phase="over"
    finished=key
    jobs.clear()
    prompt={}
    group.clear()
    active=-1
    auto_party=false
    rev+=1

func outcome():
    if phase!="fight":return
    if not count_side(true):
        end_battle("fled" if tally.escaped>0 else "lost")
    elif not count_side(false):
        if retreating:
            tally.escaped+=count_side(true)
            end_battle("fled")
        elif mined>=PICK_GOAL or (alive(3) and units[3].work and nearby_vein(units[3])):
            mined=PICK_GOAL
            units[3].work=false
            end_battle("won")
        elif alive(3):
            log_line("Тала смогла вынуть только один фитилёк.")
            end_battle("single")
        else:end_battle("clear")
    elif turn>36:
        end_battle("night")

func strike(id,at,style="slash",slot=-1):
    var u=units[id]
    if u.pos.distance_to(at)>.05:u.face=u.pos.direction_to(at)
    mark(style,id,u.pos,at,0,slot)

func damage(id,raw):
    if not alive(id) or raw<1:return
    var u=units[id]
    var amount=mini(u.hp,raw)
    u.hp-=amount
    if id<6:tally.lost+=amount
    mark("hit" if u.hp else ("kill" if id>=6 else "down"),id,u.pos,u.pos,amount)
    if not u.hp:
        u.wind=false
        u.watch=Vector2.ZERO
        u.work=false
        if id<6:tally.falls+=1
        log_line(u.name+(" без сил. Поможет Сава или повязка." if id<6 else " повержен"+("а." if id not in [9,11] else ".")))
        if id<6 and auto_party and settings.stop and not retreating:
            auto_party=false
            ai_held=true
            log_line("Автобой остановлен  ·  "+u.name+" без сил")

func healing(id,amount):
    var v=units[id]
    var gain=mini(amount,v.max_hp-v.hp)
    v.hp+=gain
    tally.heal+=gain
    mark("heal",id,v.pos,v.pos,gain)
    log_line("%s  ·  +%d здоровья"%[v.name,gain])

func interrupt(u):
    if u.wind:
        u.wind=false
        tally.interrupted+=1
        mark("dodge",u.id,u.pos)
        log_line("%s  ·  замах прерван"%u.name)
        return true
    return false

func move_along(u,path):
    if not path or not map.valid(u,path):return
    var d=map.length(u.pos,path)
    if phase!="setup":u.mp=maxf(0.,u.mp-d)
    motion={"id":u.id,"from":u.pos,"path":path.duplicate(),"len":d}
    u.face=(path[-2] if path.size()>1 else u.pos).direction_to(path[-1])
    u.pos=path[-1]
    delay=clampf(d/9.,.12,1.08)
    rev+=1

func apply_order(id,verb,point=Vector2.INF,target=-1):
    if jobs or prompt:return false
    var action=plan(id,verb,point,target)
    if not action.ok:
        note=action.reason
        return false
    if phase=="setup":
        move_along(units[id],action.path)
        if id==3:units[id].work=nearby_vein(units[id])
        return true
    var u=units[id]
    u.ap-=action.cost
    if action.path:
        for i in action.risk:jobs.append({"op":"leave","id":i,"target":id})
        jobs.append({"op":"walk","id":id,"path":action.path})
    if verb!="walk":jobs.append({"op":"hero","id":id,"action":action})
    jobs.append({"op":"cleanup","id":id})
    rev+=1
    return true

func take_action(act):
    var u=units[act.id]
    var v=units[act.target] if act.target>=0 else null
    var id=u.id
    match act.verb:
        "face":
            u.guard_dir=u.pos.direction_to(act.point)
            u.face=u.guard_dir
            log_line("%s держит фланг  ·  %s"%[u.name,covers_list(u)])
        "reserve","all":
            u.rp+=act.cost
            u.guarded=true
            mark("block",id,u.pos)
            log_line("%s наготове  ·  реакций %d"%[u.name,u.rp])
            delay=.18
        "watch":
            u.watch=u.pos.direction_to(act.point)
            u.face=u.watch
            log_line("%s держит сектор  ·  %.1f м"%[u.name,DIST[id]])
            delay=.14
        "sprint":
            u.safe=true
            u.mp+=3.5
            log_line(u.name+"  ·  +3,5 м, свободный выход из контакта")
        "mine":
            if not nearby_vein(u) or mined>=PICK_GOAL:return
            u.work=true
            u.face=u.pos.direction_to(map.vein)
            mined+=1
            if mined==PICK_GOAL:u.work=false
            log_line("Взяты два фитилька. Держите берег или уходите." if mined>=PICK_GOAL else "Тала работает  ·  %d из %d"%[mined,PICK_GOAL])
            mark("pick",id,u.pos,map.vein)
            delay=.49
        "break":
            u.work=false
            log_line("Тала достала лук. Прогресс добычи сохранён.")
        "bandage","aid":
            tally.bandages-=1
            healing(v.id,32)
            delay=.4
        "attack","tech":
            if not v or v.gone or (v.hp==0 and v.id>=6):return
            var skill=act.verb=="tech"
            if skill:
                u.tech=true
                if id>=4:u.charges-=1
            if id==3:tally.arrows-=1
            if skill and id==5:
                strike(id,v.pos,"magic",0)
                healing(v.id,42)
                delay=.53
                return
            var style="slash" if id<3 else ("magic" if id==4 else "arrow")
            if id==2 and skill:style="arrow"
            if id<2:u.guard_dir=u.pos.direction_to(v.pos)
            strike(id,v.pos,style,(1 if id==4 else 0) if skill else -1)
            var attack=TECH[id] if skill else STRIKE[id]
            log_line("%s  ·  %s → %s  −%d"%[u.name,attack,v.name,act.damage])
            if skill and id==4:
                for f in units.slice(6):
                    if alive(f.id) and f.pos.distance_to(v.pos)<=2.8 and g.ray(v.pos,f.pos):
                        f.pin=true
                        damage(f.id,act.damage)
            else:
                if skill:
                    if id in [0,1,2]:interrupt(v)
                    if id==3:v.pin=true
                damage(v.id,act.damage)
                if skill and id<=1 and alive(v.id):
                    var direction=u.pos.direction_to(v.pos)
                    for i in range(10,0,-1):
                        var dest=v.pos+direction*.2*i
                        if map.open(dest,v.id) and map.clear(v.pos,dest,v.id):
                            move_along(v,[dest])
                            break
            delay=.52

func request_withdraw():
    if phase!="fight":return false
    retreating=true
    for u in units.slice(0,6):u.work=false
    auto_party=false
    ai_held=false
    log_line("Общий отход к фонарям. Уходят все, кто может идти.")
    rev+=1
    return true

func best_block(id,target):
    var v=units[target]
    var foe=units[id]
    var found=-1
    var score=-99.
    for u in units.slice(0,2):
        if not covers(u,v.pos,foe.pos):continue
        var strength=10. if u.id==target else 6.-u.pos.distance_to(v.pos)
        if strength>score:
            found=u.id
            score=strength
    return found

func melee(id,target,qty,shield=-1):
    var u=units[id]
    var v=units[target]
    if not alive(id) or not alive(target):return
    strike(id,v.pos)
    if shield>=0:
        var sh=units[shield]
        sh.rp-=1
        sh.face=sh.pos.direction_to(u.pos)
        mark("block",sh.id,sh.pos,v.pos,qty)
        mark("block",v.id,v.pos,v.pos,qty)
        tally.wards+=1
        log_line("%s  ·  блок %d  ·  %s вне опасности"%[sh.name,qty,v.name])
    else:
        if v.id>=3 and not v.work and v.rp>0:
            v.rp-=1
            qty=ceili(qty*.6)
            mark("dodge",target,v.pos)
            log_line(v.name+"  ·  уклонение смягчило удар")
        log_line("%s → %s  −%d"%[u.name,v.name,qty])
        damage(target,qty)
        if alive(target) and v.rp>0 and not v.work and (target in [0,1,2] and u.pos.distance_to(v.pos)<=DIST[target]):
            v.rp-=1
            var amount=roundi(DMG[target]*.65)
            strike(target,u.pos)
            damage(id,amount)
            tally.cuts+=1
            log_line("Ответ  ·  %s → %s  −%d"%[v.name,u.name,amount])
    delay=.61

func defence(job):
    var id=job.id
    var target=job.target
    if not alive(target) or not alive(id):return
    var u=units[id]
    var v=units[target]
    if u.pos.distance_to(v.pos)>DIST[id]+.03 or not g.ray(u.pos,v.pos):return
    var power=DMG[id] if not job.get("leaving",false) else 18
    var blocker=best_block(id,target)
    var savior=-1
    if veteran and not miracle and blocker<0 and not retreating:
        for i in [0,1,2]:
            if i==target or not alive(i):continue
            var w=units[i]
            if w.pos.distance_to(v.pos)<=5.4 and g.ray(w.pos,v.pos):
                savior=i
                break
    if not retreating and ((blocker>=0 and settings.prompt and not auto_party) or (savior>=0 and not auto_party)):
        prompt={"foe":id,"victim":target,"amount":power,"savior":savior,"blocker":blocker}
        tally.prompts+=1
        rev+=1
        return
    if savior>=0 and v.hp<=power:
        prompt={"foe":id,"victim":target,"amount":power,"savior":savior,"blocker":-1}
        answer("save")
        return
    melee(id,target,power,blocker)

func answer(answer_key):
    if prompt.is_empty():return false
    var q=prompt
    prompt={}
    if q.savior>=0 and answer_key!="skip":
        var hero=units[q.savior]
        var f=units[q.foe]
        var v=units[q.victim]
        miracle=true
        var goal=v.pos+v.pos.direction_to(f.pos).orthogonal()*1.25
        if map.open(goal,hero.id) and map.clear(hero.pos,goal,hero.id) and hero.pos.distance_to(goal)<5.4:move_along(hero,[goal])
        if answer_key=="strike":
            strike(hero.id,f.pos)
            damage(f.id,34)
            log_line("Мгновение  ·  встречный удар −34")
            if alive(f.id):melee(f.id,v.id,q.amount)
        else:
            mark("block",v.id,v.pos,v.pos,q.amount)
            log_line("Мгновение мастера  ·  %s под защитой"%v.name)
            tally.wards+=1
        delay=maxf(.68,delay)
    else:melee(q.foe,q.victim,q.amount,q.blocker if answer_key!="skip" else -1)
    outcome()
    rev+=1
    return true

func shot_zone(id):
    var u=units[id]
    for v in units.slice(0,6):
        if alive(v.id) and v.pos.distance_to(u.aim)<=u.radius+.001 and g.ray(u.aim,v.pos):
            damage(v.id,DMG[id])
    strike(id,u.aim,"magic")
    u.wind=false
    log_line("%s  ·  удар по отмеченному месту"%u.name)
    delay=.64

func in_alert(u,v,p):
    return u.rp>0 and in_contact(v,u,p) and not u.work

# Split an enemy's route at the first opportunity to interrupt.
func trap_on_path(f,route,spent):
    var a=f.pos
    var part=[]
    var was={}
    for u in units.slice(0,6):
        if alive(u.id):was[u.id]=in_alert(u,f,a)
    for b in [a]+route:
        var n=maxi(1,ceili(a.distance_to(b)/.2))
        for j in range(1,n+1):
            var p=a.lerp(b,float(j)/n)
            for u in units.slice(0,6):
                if not alive(u.id) or u.id in spent or u.work:continue
                var shot=ready_for(u,p) and (u.id!=3 or tally.arrows>0)
                var out=was.get(u.id,false) and not in_alert(u,f,p)
                if shot or out:
                    var halt=p if shot else a.lerp(b,float(j-1)/n)
                    var before=part.duplicate()
                    if a.distance_to(halt)>.005:before.append(halt)
                    return {"by":u.id,"watch":shot,"route":before}
                was[u.id]=in_alert(u,f,p)
        if a.distance_to(b)>.001:part.append(b)
        a=b
    return {}

func step():
    if prompt or phase!="fight" or jobs.is_empty():return
    var job=jobs.pop_front()
    var i=job.id
    var u=units[i]
    tally.events+=1
    rev+=1
    match job.op:
        "cleanup":
            if not alive(i) or (retreating and escaped(u)):
                if alive(i):
                    u.gone=true
                    tally.escaped+=1
                    log_line("%s добрался до выхода"%u.name)
                pass_turn(i)
        "leave":
            if alive(i) and u.rp>0 and alive(job.target):
                u.rp=0
                job.leaving=true
                defence(job)
        "walk":
            if alive(i):move_along(u,job.path)
        "hero":
            if alive(i):take_action(job.action)
        "foe":
            if alive(i):foe_plan(i,job.get("spent",[]))
        "ready":
            if alive(i) and alive(job.by):
                var who=units[job.by]
                if job.watch:
                    who.watch=Vector2.ZERO
                    tally.readied+=1
                    if who.id==3:tally.arrows-=1
                else:
                    who.rp-=1
                    tally.cuts+=1
                var attack=DMG[who.id] if job.watch else ceili(DMG[who.id]*.65)
                strike(who.id,u.pos,"slash" if who.id<3 else ("magic" if who.id==4 else "arrow"))
                log_line("%s  ·  %s → %s  −%d"%[who.name,"перехват" if job.watch else "вдогонку",u.name,attack])
                damage(i,attack)
                if job.watch: u.mp=0.
                delay=.48
        "bite":defence(job)
        "end":
            if phase=="fight":pass_turn(i)
    outcome()

func foe_plan(_i,_spent):
    pass
