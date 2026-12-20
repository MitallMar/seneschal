extends "res://resolution.gd"
## Orders for beasts and for companions using the same budgets as manual play.
func nearest_hostile(p):
    var id=-1
    var d=INF
    for v in units.slice(6):
        var score=v.pos.distance_to(p)
        if alive(v.id) and score<d:
            d=score
            id=v.id
    return id

func prey(i):
    var best=-1
    var cost=INF
    var u=units[i]
    for v in units.slice(0,6):
        if not alive(v.id):continue
        var distance=u.pos.distance_to(v.pos)
        var score=distance
        if i==9 and v.id==3 and v.work:score-=5.
        if i==11 and v.id==5:score-=3.
        if i==10 and v.id<2:score-=2.2
        if u.kind=="hound" and v.id>=3:score-=3.3
        if v.hp<30:score-=1.
        if not g.ray(u.pos,v.pos):score+=4.
        if score<cost:
            best=v.id
            cost=score
    return best

func foe_plan(i,spent):
    var u=units[i]
    var t=prey(i)
    if t<0:return
    var target=units[t]
    if u.wind:
        shot_zone(i)
        return
    var ranged=u.kind=="listener"
    var d=u.pos.distance_to(target.pos)
    var sight=g.ray(u.pos,target.pos)
    var route=[]
    if (d>DIST[i] or not sight) and u.mp>.05:
        route=map.approach(u,target,DIST[i])
        if route.is_empty():
            var best=d
            for k in range(12):
                var alt=target.pos+Vector2.RIGHT.rotated(k*TAU/12.)*2.7
                if map.open(alt,i) and alt.distance_to(u.pos)<best:
                    var trial=map.path(u.pos,alt,i)
                    if trial:
                        best=alt.distance_to(u.pos)
                        route=trial
        route=map.cut(u.pos,route,u.mp)
    if u.mp>.01:
        var trap=trap_on_path(u,route,spent)
        if trap:
            var used=spent.duplicate()
            used.append(trap.by)
            jobs.push_front({"op":"foe","id":i,"spent":used})
            jobs.push_front({"op":"ready","id":i,"by":trap.by,"watch":trap.watch})
            if trap.route:
                move_along(u,trap.route)
            return
    if route and map.valid(u,route):
        move_along(u,route)
        d=u.pos.distance_to(target.pos)
        sight=g.ray(u.pos,target.pos)
    if d>DIST[i]+.02 or not sight:
        var alt=-1
        for v in units.slice(0,6):
            if alive(v.id) and u.pos.distance_to(v.pos)<=DIST[i] and g.ray(u.pos,v.pos):
                alt=v.id
                break
        if alt<0:
            log_line(u.name+("  ·  скована" if u.locked else "  ·  сближение"))
            delay=maxf(.21,delay)
            return
        t=alt
        target=units[t]
    if ranged:
        u.aim=target.pos
        u.wind=true
        u.radius=2.42
        u.face=u.pos.direction_to(u.aim)
        log_line("%s метит в землю  ·  удар в его следующий ход"%u.name)
        delay=maxf(delay,.57)
    else:
        jobs.push_front({"op":"bite","id":i,"target":t})

func yield_to_enemy():
    if active<6 or jobs or prompt or phase!="fight":return
    jobs.append({"op":"foe","id":active})
    jobs.append({"op":"end","id":active})

func bot_order():
    if active<0 or active>=6 or not alive(active):return false
    var id=active
    var u=units[id]
    if retreating:return retreat_step(id)
    if u.work and id==3 and u.ap==2:
        if apply_order(id,"mine"):return true
    if u.ap<1 or u.work:return false
    if id==5 and not u.tech and u.charges>0:
        var patient=null
        for v in units.slice(0,6):
            if v.gone or v.hp>v.max_hp-31 or not plan(id,"tech",v.pos,v.id).ok:continue
            if patient==null or v.hp<patient.hp:patient=v
        if patient:return apply_order(id,"tech",patient.pos,patient.id)
    if id==4 and not u.tech and u.charges>0 and u.ap==2:
        for f in units.slice(6):
            if not alive(f.id) or not plan(id,"tech",f.pos,f.id).ok:continue
            for other in units.slice(6):
                if other.id!=f.id and alive(other.id) and f.pos.distance_to(other.pos)<2.78:
                    return apply_order(id,"tech",f.pos,f.id)
    var best=INF
    var intent={}
    for v in units.slice(6):
        if not alive(v.id):continue
        if id==2 and v.wind and plan(id,"tech",v.pos,v.id).ok:return apply_order(id,"tech",v.pos,v.id)
        var action=plan(id,"attack",v.pos,v.id)
        if action.ok:
            var score=u.pos.distance_to(v.pos)+action.risk.size()*4.
            if v.hp<=DMG[id]:score-=5.
            if v.wind:score-=4.
            if score<best:
                best=score
                intent=action
    if intent:
        if id<2 and u.ap==1 and not u.rp and units[intent.target].hp>DMG[id] and covers_nearby(u):return apply_order(id,"reserve")
        return apply_order(id,"attack",intent.point,intent.target)
    if u.mp>.3 and not u.acted:
        var v=units[nearest_hostile(u.pos)]
        if u.id>1 or v.pos.distance_to(u.pos)<8. or mined>=PICK_GOAL or turn>=4:
            var road=map.approach(u,v,maxf(1.6,DIST[id]-.35))
            var path=map.cut(u.pos,road,u.mp-.03)
            u.acted=true
            if path and apply_order(id,"walk",path[-1]):return true
    if u.watch==Vector2.ZERO and not u.locked:
        var f=units[nearest_hostile(u.pos)]
        if apply_order(id,"watch",f.pos):return true
    if id<=1 and u.ap:return apply_order(id,"all")
    return false

func covers_nearby(u):
    for v in units.slice(0,6):
        if u.id!=v.id and alive(v.id) and u.pos.distance_to(v.pos)<=GUARD_DIST:return true
    return false

func retreat_step(id):
    var u=units[id]
    if escaped(u):
        jobs.append({"op":"cleanup","id":id})
        return true
    if u.locked:return false
    if u.ap>0 and not u.safe:return apply_order(id,"sprint")
    if u.mp<.15 or u.acted:return false
    u.acted=true
    var q=map.free_near(map.exit_at,id)
    if not q.is_finite():return false
    var path=map.cut(u.pos,map.path(u.pos,q,id),u.mp-.03)
    if path and apply_order(id,"walk",path[-1]):return true
    return false

func run_next():
    # One discrete step. No frame rate, no artificial latency for logic tests.
    if phase!="fight" or prompt:return false
    motion={}
    delay=0.
    if jobs:
        step()
        return true
    if not alive(active):
        outcome()
        if phase=="fight":next_group()
        return true
    if active>=6:
        yield_to_enemy()
        return true
    if retreating or auto_party or (units[active].auto and not ai_held):
        if not bot_order():
            pass_turn(active)
            delay=.12
        return true
    return false
