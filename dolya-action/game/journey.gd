extends RefCounted
## Rules shared by the rendered expedition and the route replay. No camera state here.
const Battle=preload("res://battle.gd")
const Contracts=preload("res://contracts.gd")
var errands=Contracts.new()
const PRIZE = {"rare":"Целый фитилёк", "iron":"Чёрная коса", "chip":"Светлая крошка","mica":"Пустая слюда"}
var g
var c
var b
var time=0.
var kills=0
var meds=3
var bag={}
var nodes=[]
var drops=[]
var notes={}
var spent={}
var visited={}
var met=false
var toasts=[]
var messages=[]
var logbook=[]
var scan=0.
var focus={}
var walk_to={}
var job={}
var job_id=-1
var wave_timer=-1.
var alarm={}
var escaped=false
var lost=false
var footsteps=[]
var route=[]
var following=false
var observers=PackedVector2Array()
var seen_actors=[]
var explored={}
var survey=0.
var foes_seen={}
var site_seen={}
var guide=true
var flag=Vector2.INF
var taken=0
var discovered=0
var carrying=Vector2i.ZERO
var limit=Vector2i.ZERO
var rings=[]
var fallen=[]
var cues=[]

func setup(map,ledger):
    g=map
    c=ledger
    b=Battle.new()
    b.setup(g,g.places.mouth)
    for h in b.heroes:
        h.max_hp=c.max_hp(h.id)
        h.hp=roundf(h.max_hp*(1.-c.state.injury[h.id]/100.))
        h.working=false
        h.packed=true
    meds=3+c.state.medic+(1 if c.state.aided else 0)
    limit=c.capacity()
    visited=c.state.tracks.duplicate()
    notes=c.state.notes.duplicate()
    spent=c.state.spent.duplicate()
    met=c.state.villagers
    footsteps=[g.places.mouth]
    for nest in g.info.patrols:
        var tier={"hound":1,"listener":2,"brute":3}[nest.kind]
        b.spawn_pack(g.vec(nest.home),g.vec(nest.to),nest.spawn.size(),tier)
    for item in g.info.finds:
        var f=item.duplicate()
        f.pos=g.vec(f.p)
        f.at=g.vec(f.approach)
        f.dir=g.vec(f.normal)
        f.type="sample"
        f.empty=int(spent.get(f.id,-2))+1==c.state.sorties
        f.known=notes.has(f.id)
        f.live=false
        f.flash=0.
        f.progress=0.
        f.hinted=false
        nodes.append(f)
    # The only public landmarks. These are survey stakes, never resource waypoints.
    nodes.append({"id":"lift","pos":g.places.mouth,"at":g.places.mouth,"type":"lift","live":true})
    nodes.append({"id":"scouts","pos":g.places.high,"at":g.places.high,"type":"talk","live":false})
    nodes.append({"id":"shrine","pos":g.places.hall,"at":g.places.hall,"type":"shrine","live":false,"empty":false})
    nodes.append({"id":"stair","pos":g.places.first,"at":g.places.first,"type":"stair","live":false})
    errands.setup(self)
    # Persist a previous report but require a new sighting before extracting anything.
    sight()
    remember()
    notice(["Олеш    К северо-западу следы. Держимся двух зарубок.","Рута    Идём на восток. Яр у красного обрыва.","Тала    Чёрную косу видели под стеной у Большого зала."][errands.path_id])

func hero():
    return b.heroes[b.active]

func notice(s):
    logbook.push_front(s)
    if logbook.size()>40:logbook.pop_back()
    toasts.push_front([s,4.6])
    if toasts.size()>2:toasts.pop_back()

func close_to(a,p,r):
    return a.distance_squared_to(p)<=r*r and g.ray(a,p)

func see(p,r):
    for q in observers:
        if close_to(q,p,r):return true
    return false

func update_mass():
    carrying=c.burden(bag)
    b.load_factor=1.-.24*maxf(float(carrying.x)/limit.x,float(carrying.y)/limit.y)

func collect(k,n):
    if n<=0:return 0
    var item=c.GOODS[k]
    var count=mini(n,mini(floori((limit.x-carrying.x)/float(item[2])),floori((limit.y-carrying.y)/float(item[3]))))
    if count>0:
        bag[k]=bag.get(k,0)+count
        update_mass()
        taken+=count
        notice("%s  × %d     ·     в поклаже %d кг"%[item[0],count,carrying.x])
    else:notice("Нет места. Оставьте часть груза в поклаже  ·  I")
    return count

func drop(k):
    if not bag.get(k,0):return
    bag[k]-=1
    if not bag[k]:bag.erase(k)
    update_mass()
    put(hero().pos,k,1)
    notice("Оставили у ног  ·  "+c.GOODS[k][0])

func put(p,k,n):
    for d in drops:
        if d.k==k and close_to(d.pos,p,3.8):
            d.qty+=n
            return
    drops.append({"id":"drop"+str(drops.size()),"type":"loot","pos":p,"at":p,"k":k,"qty":n,"live":true})

func identify(f,who):
    if f.known:return
    f.known=true
    for t in toasts.duplicate():
        if f.sign in t[0]:toasts.erase(t)
    f.flash=10.
    notes[f.id]=f.kind
    discovered+=1
    notice(who+"    "+f.sign+"  ·  "+PRIZE[f.kind])

func inspect():
    if scan>0:
        notice("Ещё %.1f с до осмотра"%scan)
        return
    scan=2.7
    var h=hero()
    var reach=14. if h.id==3 else 9.5
    rings.append([h.pos,reach,0.])
    var n=0
    for f in nodes:
        if f.type!="sample" or f.empty or not close_to(h.pos,f.pos,reach):continue
        f.live=true
        f.flash=10.
        if not f.known:identify(f,h.name)
        else:notice("%s    %s  ·  %s"%[h.name,f.district,PRIZE[f.kind]])
        n+=1
    if n==0:notice(h.name+"    Пусто. Проверьте другой скол, Тала видит дальше.")

func sight():
    observers.clear()
    fallen.clear()
    for h in b.heroes:
        if h.hp>0:observers.append(h.pos)
        else:fallen.append({"type":"aid","id":"aid"+str(h.id),"i":h.id,"pos":h.pos,"at":h.pos,"live":true})
    var tala=b.heroes[3]
    for f in nodes:
        if f.type!="sample":
            f.live=see(f.pos,23.)
            if f.live:site_seen[f.id]=true
            continue
        var obvious=f.kind=="chip"
        var hidden_range=5.5 if f.kind=="rare" else 7.
        var talent=tala.hp>0 and close_to(tala.pos,f.pos,8. if f.kind=="rare" else 10.)
        f.live=see(f.pos,15. if obvious else (14.5 if f.known else hidden_range)) or talent
        if not f.live or f.empty:continue
        if not f.known and (obvious or (talent and f.kind!="rare" and f.kind!="mica")):
            identify(f,"Тала" if talent else "Отряд")
        elif not f.hinted and not f.known:
            f.hinted=true
            f.flash=10.
            notice(("Тала    " if talent else "")+f.sign+"  ·  R осмотреть")
    seen_actors.clear()
    for h in b.heroes:
        h.packed=not b.danger
        h.working=h.id==b.worker and not h.moving
        seen_actors.append(h)
    foes_seen.clear()
    for f in b.foes:
        if (f.hp>0 or f.hit>0) and see(f.pos,21.):
            seen_actors.append(f)
            foes_seen[f.id]=true
    for d in drops:
        d.live=d.qty>0 and see(d.pos,12.)
    for f in nodes:
        if f.type=="talk" and f.live:
            seen_actors.append({"id":-1,"costume":2,"pos":f.pos,"face":Vector2(.6,.8)})
            seen_actors.append({"id":-2,"costume":1,"pos":g.nearest(f.pos+Vector2(-1,1.3)),"face":Vector2(.8,.3)})
    errands.actors(self)
    focus=nearest()

func prompt(f):
    if f.is_empty():return ""
    match f.type:
        "lift":return "В Устье"
        "talk":return "Спросить Злату"
        "shrine":return "Пополнить повязки" if not f.empty else ""
        "post":return "Караул у спуска" if errands.delivered or c.state.forged else "Передать два тюка"
        "wound":return "" if errands.helped else "Помочь Яру"
        "aid":return "Поднять · "+b.heroes[f.i].name if b.heroes[f.i].hp<=0 else ""
        "sample":
            if f.empty or f==job:return ""
            if not f.known:return "Проверить породу"
            return "Взять крошку" if f.kind=="chip" else "Добыть · "+PRIZE[f.kind] if f.kind!="mica" else ""
        "loot":return "Взять · "+c.GOODS[f.k][0]+" × "+str(f.qty) if f.qty>0 else ""
    return ""

func nearby(f):
    return close_to(hero().pos,f.pos,4.5 if f.type=="lift" else 3.35)

func nearest():
    var score=10000.
    var choice={}
    for f in fallen+nodes+drops:
        if not f.live or not nearby(f) or prompt(f)=="":continue
        var dist=hero().pos.distance_to(f.pos)-(10 if f.type=="aid" else 4 if f.type=="sample" else 0)
        if dist<score:
            choice=f
            score=dist
    return choice

func approach(f):
    cancel_walk()
    if not f.live or prompt(f)=="":return
    if nearby(f):
        use(f)
    else:
        if not g.ray(hero().pos,f.at) or not short_walk(f.at):
            notice("Отсюда нет короткого подхода.")
            return
        walk_to=f
        b.order([b.active],f.at)

func short_walk(p):
    if not p.is_finite() or not g.ray(hero().pos,p):return false
    var a=hero().pos
    var dist=0.
    var road=g.path(a,p)
    for q in road:
        if not g.ray(hero().pos,q):return false
        dist+=a.distance_to(q)
        a=q
    return not road.is_empty() and dist<hero().pos.distance_to(p)+9.

func use(f):
    if f.is_empty() or not f.live or not nearby(f) or prompt(f)=="":return
    match f.type:
        "lift":
            if b.danger:notice("Сначала оторвитесь от стаи.")
            elif b.worker>=0:notice("Закончите работу или отзовите добытчика.")
            else:
                for h in b.heroes:
                    if h.hp<=0:
                        notice("Помогите упавшим или вызовите караул  ·  Esc")
                        return
                    if h.pos.distance_to(g.places.mouth)>12.:
                        b.regroup()
                        notice("Дождитесь отряда у подъёма.")
                        return
                if errands.helped and errands.follower.pos.distance_to(g.places.mouth)>12.:
                    notice("Подождите Яра, он ещё в пути.")
                    return
                escaped=true
        "talk":
            met=true
            notice("Злата    За настилом держитесь левой стены. У воды тёплый шов.")
            messages.append("Злата    Пойдёте назад южным залом — у двух валунов бродит звонарь.")
        "shrine":
            if not f.empty:
                meds+=2
                f.empty=true
                notice("У караула взяли ещё две повязки.")
        "post","wound":errands.use(self,f)
        "aid":
            if b.help_up(f.i):notice(b.heroes[f.i].name+" снова на ногах.")
        "loot":
            f.qty-=collect(f.k,f.qty)
        "sample":
            if not f.known:
                identify(f,hero().name)
            elif f.kind=="chip":
                if collect(f.kind,1):deplete(f)
            elif job.is_empty():
                begin_job(f)
            else:notice("Сначала закончите работу или нажмите X.")
    focus=nearest()

func deplete(f):
    f.empty=true
    spent[f.id]=c.state.sorties
    f.progress=0.

func begin_job(f):
    var i=b.active
    var other=-1
    for h in b.heroes:
        if h.hp>0 and h.id!=i:
            other=h.id
            break
    if other<0:
        notice("Нужен ещё один искатель на ногах.")
        return
    var item=c.GOODS[f.kind]
    if carrying.x+item[2]>limit.x or carrying.y+item[3]>limit.y:
        notice("Освободите место в поклаже  ·  I")
        return
    b.stop(i)
    b.worker=i
    job=f
    job_id=i
    b.heroes[i].face=b.heroes[i].pos.direction_to(f.pos)
    b.take(other)
    b.regroup()
    cancel_walk()
    notice(b.heroes[i].name+" работает. Теперь вы — "+hero().name+".  G  Караул")
    if not alarm.has(f.id) and f.kind=="rare":
        wave_timer=2.2
        alarm[f.id]=true
        messages.append("Второй стук. На шум идут с двух сторон.")

func flank():
    var pos=job.at
    var origin=pos+job.dir*3.
    for sign_dir in [-1,1]:
        var v=job.dir.orthogonal()*sign_dir
        var a=Vector2.INF
        for turn in [0.,.42,-.42,.88,-.88,1.5,-1.5]:
            var q=g.nearest(origin+v.rotated(turn)*13.,4.)
            if not q.is_finite() or q.distance_to(pos)<9.:continue
            if g.ray(pos,q):
                a=q
                break
        if a.is_finite():b.spawn_pack(a,pos,4 if sign_dir==1 else 2,3 if sign_dir==1 else 2)

func work(dt):
    if job.is_empty():return
    var h=b.heroes[job_id]
    if b.worker!=job_id or h.hp<=0 or h.pos.distance_to(job.pos)>3.6:
        cancel_job()
        return
    # Close the final step to the rock face before swinging the pick.
    if h.pos.distance_to(job.pos)>1.32:
        var path=g.path(h.pos,job.at)
        if path.is_empty():
            cancel_job()
            return
        var q=g.move_body(h.pos,(path[0]-h.pos).limit_length(3.2*dt))
        h.moving=true
        h.face=h.pos.direction_to(q)
        h.pos=q
        return
    h.face=h.pos.direction_to(job.pos)
    h.moving=false
    if wave_timer>0:
        wave_timer-=dt
        if wave_timer<=0:flank()
    if h.hit>.05:return
    var duration=(15. if job.kind=="rare" else 6.)*(1. if h.id==3 else 1.45)
    job.progress=minf(1.,job.progress+dt/duration)
    if job.progress<1.:return
    var n=2 if h.id==3 else 1
    var count=collect(job.kind,n)
    if count>0:
        if count<n:put(job.at,job.kind,n-count)
        deplete(job)
    finish_job()

func finish_job():
    b.worker=-1
    job={}
    job_id=-1
    wave_timer=-1.

func cancel_job():
    if job.is_empty():return
    if wave_timer>0:alarm.erase(job.id)
    finish_job()
    notice("Работу прервали. Можно продолжить у жилы.")

func post_watch():
    var center=hero().pos if job.is_empty() else job.at
    var k=0
    for h in b.heroes:
        if h.hp<=0 or h.id==b.active or h.id==b.worker:continue
        var dir=Vector2.UP.rotated(k*TAU/5.)
        if not job.is_empty():dir=job.dir.rotated([1.23,-1.23,.56,-.56,0.][k])
        var q=g.nearest(center+dir*(5. if h.id<3 else 3.),3.)
        if q.is_finite() and g.ray(center,q):b.order([h.id],q)
        k+=1
    notice("Караул держит позиции.  Z  Сбор")

func bandage():
    if meds<1:
        notice("Повязок больше нет.")
        return
    var h=hero()
    if h.hp>=h.max_hp:
        notice("У этого искателя нет ран.")
        return
    var add=minf(h.max_hp-h.hp,55.)
    h.hp+=add
    meds-=1
    b.events.append({"type":"heal","pos":h.pos,"to":h.pos,"id":h.id,"amount":add,"duration":0.})
    notice(h.name+"    Перевязка  +%d"%add)

# Store only terrain that was seen, including the first opaque boundary.
func remember():
    for p in observers:
        var cell=g.grid_pos(p)
        var id=g.index(p)
        if explored.has(id):continue
        explored[id]=1
        for y in range(cell.y-6,cell.y+7):
            for x in range(cell.x-6,cell.x+7):
                var i=g.id_at(x,y)
                if i<0 or visited.has(str(i)):continue
                var q=g.center(i)
                if p.distance_squared_to(q)>225.:continue
                var rock=g.tile[i]==0
                if g.ray(p,q.move_toward(p,1.8) if rock else q):
                    visited[str(i)]=int(g.tile[i])
    var here=hero().pos
    if not following and footsteps.back().distance_to(here)>1.65:
        # Keep a reversible trace. Collapse loops only along a directly observed segment.
        var k=footsteps.size()-1
        while k>0 and here.distance_to(footsteps[k-1])<10. and g.clear(here,footsteps[k-1]):
            k-=1
        if not g.clear(here,footsteps[k]):
            var points=g.path(footsteps[k],here)
            for q in points:
                if not visited.has(str(g.index(q))):return
            footsteps.append_array(points)
        else:
            footsteps.resize(k+1)
            footsteps.append(here)
    errands.navigate(self)

func cancel_walk():
    walk_to={}
    following=false
    route.clear()
    b.stop(b.active)

func homeward():
    if following:
        cancel_walk()
        notice("Сами выбираем дорогу.")
        return
    if not job.is_empty():
        notice("Сначала отзовите добытчика  ·  X")
        return
    if b.danger:
        b.regroup()
        notice("На хвосте стая. Отступайте вместе  ·  Z")
        return
    if close_to(hero().pos,g.places.mouth,4.5):
        use(nodes[g.info.finds.size()])
        return
    cancel_walk()
    remember()
    route=footsteps.duplicate()
    if not g.clear(hero().pos,route.back()):
        notice("Вернитесь к своему следу.")
        return
    b.regroup()
    following=true
    notice("Идём по своим следам. Движение или бой отменит приказ.")
    retrace()

func retrace():
    if not following:return
    var here=hero().pos
    if b.danger:
        cancel_walk()
        notice("Тревога. Возвращение прервано.")
        return
    if here.distance_to(g.places.mouth)<2. and g.ray(here,g.places.mouth):
        cancel_walk()
        footsteps=[g.places.mouth]
        notice("У подъёма  ·  F в Устье")
        return
    if hero().goal.is_finite():return
    while not route.is_empty() and here.distance_to(route.back())<.65 and (route.size()<2 or g.clear(here,route[-2])):
        route.pop_back()
    if route.is_empty() or not g.clear(here,route.back()):
        cancel_walk()
        notice("След потерян. Пройдите немного сами.")
        return
    while route.size()>1 and here.distance_to(route[-2])<19. and g.clear(here,route[-2]):
        route.pop_back()
    b.order([b.active],route.back())
    footsteps.resize(route.size())

func tick(dt,move,aim,fire):
    if lost or escaped:return
    time+=dt
    scan=maxf(0.,scan-dt)
    if (move.length_squared()>.01 or fire) and (following or not walk_to.is_empty()):cancel_walk()
    var old=b.active
    var prev=b.danger
    b.tick(dt,move,aim,fire)
    if old!=b.active:
        cancel_walk()
        notice("Управление перешло к "+hero().name)
    if prev!=b.danger and b.danger:
        notice("Стая!   ЛКМ  удар     ·     Q / E  приёмы     ·     Shift  уклонение")
    if hero().hp<=0:
        lost=true
        return
    for e in b.events:
        if e.type=="kill":
            kills+=1
            var enemy=b.foes[e.id-6]
            if enemy.kind!="hound" or e.id%3==0:
                put(e.pos,"tusk" if enemy.kind=="hound" else "core",1)
        if e.type=="down":notice(b.heroes[e.id].name+" упал. Подойдите и нажмите F.")
    cues.append_array(b.events)
    b.events.clear()
    work(dt)
    errands.tick(self,dt)
    for f in nodes:
        if f.type=="sample":f.flash=maxf(0.,f.flash-dt)
    for r in rings:r[2]+=dt
    if rings.size() and rings.front()[2]>.85:rings.pop_front()
    sight()
    if not walk_to.is_empty():
        if nearby(walk_to):
            var target=walk_to
            cancel_walk()
            use(target)
        elif not hero().goal.is_finite() or not walk_to.live:cancel_walk()
    retrace()
    survey-=dt
    if survey<=0.:
        remember()
        survey=.18
    for t in toasts:t[1]-=dt
    while toasts.size() and toasts.back()[1]<=0:toasts.pop_back()
    if not messages.is_empty() and toasts.size()<2:notice(messages.pop_front())
