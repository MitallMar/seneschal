extends RefCounted
## Only the direction of signposted public paths is supplied by the settlement.
## The party can leave a track, change its mind and do both errands on one descent.
const LABELS=["Озеро","Обрыв","Спуск"]
const TASKS=["У Старого озера","За красным краем","Железо для поста"]
const GOALS=["Добыть целый фитилёк","Найти раненого","Доставить два тюка"]
const OFFERS=[
    "Кузнец ищет целый фитилёк. За первый кристалл даст 70 медяков. Увидите тёплый шов — позовите Талу.",
    "У восточного провала остался раненый проводник. Лекари дадут 77 медяков, если выведете его к подъёму.",
    "Дальнему караулу нужны два тюка чёрной косы. За железо на посту обещали 98 медяков и усилить доспехи."
]
const GUIDES=[
    "Идите на северо-запад к двум зарубкам. За дозором будет настил через воду.",
    "Возьмите повязку или подведите Саву. Идите на восток, затем на юг вдоль края.",
    "За развилкой идите на юго-запад. Тала снимет два тюка с одной жилы. Ищите ржавый след под стеной."
]
const PATHS=[
    ["fork","turn","high","niche","bridge","arch","bank","guard","watch","shallows","hall","south","cut","gate","mouth"],
    ["cliff","lip","pit"],
    ["gate","cut","shelf","hall","west","ledge","first"]
]
const NAMES=[
    ["Развилка","Колено","Дозор","К настилу","Настил","Горб","Старое озеро","У воды","Глухой берег","Отмель","Большой зал","Две глыбы","Срез","К подъёму","Подъём"],
    ["Обрыв","Красный край","Проводник"],
    ["Развилка","Срез","Полка","Большой зал","Западный ход","У разлома","Пост у спуска"]
]
const BONUS=[0,77,98]
var path_id=0
var road=[]
var index=0
var next=Vector2.ZERO
var distance=0.
var destination=""
var helped=false
var delivered=false
var guide={}
var follower={}
var guard={}
var wait=0.
var pursuing=false
var escort_path=PackedVector2Array()
var recruit_delay=0.
var west_mob=false
var noted={}
var pay=0

func setup(j):
    path_id=int(j.c.state.path_id)
    var g=j.g
    if not j.c.state.aided:
        guide={"type":"wound","id":"guide","at":g.places.pit,"pos":g.places.pit,"live":false}
        j.nodes.append(guide)
        follower={"id":-3,"costume":2,"pos":guide.pos,"face":Vector2(.6,-.8),"hp":0.,"packed":false,"moving":false}
    make_road(j)
    for f in j.nodes:
        if f.type=="stair":
            guard=f
            guard.type="post"
    if path_id==2:west_guards(j)

func west_guards(j):
    if west_mob:return
    west_mob=true
    for data in [["ledge","slope",5,2],["westbank","west",4,1],["slope","first",4,1]]:
        var a=j.g.places[data[0]]
        var b=j.g.places[data[1]]
        j.b.spawn_pack(a,a.lerp(b,.35) if j.g.clear(a,b) else b,data[2],data[3])

func make_road(j):
    var last=j.g.places.mouth
    var seq=PATHS[path_id]
    var g=j.g
    for k in seq.size():
        var dest=g.places[seq[k]]
        for q in g.path(last,dest):
            var n=maxi(1,ceili(q.distance_to(last)/6.))
            for part in n:
                road.append([last.lerp(q,(part+1.)/n),k])
            last=q
    next=road.front()[0]
    destination=NAMES[path_id][0]

func navigate(j):
    var here=j.hero().pos
    if (helped and path_id==1) or (delivered and path_id==2):
        destination="По следам  ·  H"
        next=j.footsteps[maxi(0,j.footsteps.size()-2)]
        distance=here.distance_to(j.g.places.mouth)
        return
    if index<road.size():
        # Advance at turns only when the next part of the track can be seen.
        for k in range(index,mini(index+8,road.size())):
            var sample=road[k]
            if j.close_to(here,sample[0],8.):
                if k+1<road.size() and not j.g.clear(here,road[k+1][0]):continue
                index=k+1
        if index+1<road.size():
            # Rejoin a later bend after taking an alternative walk.
            for k in range(index+1,road.size()):
                if k>road.size()-6 and path_id==0 and index<road.size()/2:break
                if j.close_to(here,road[k][0],5.5):index=k
    var target=mini(index,road.size()-1)
    var leg=road[target][1]
    var dest=PATHS[path_id][leg]
    destination=NAMES[path_id][leg]
    next=road[target][0]
    for k in range(target,mini(target+6,road.size())):
        if here.distance_to(road[k][0])<13. and road[k][1]<=leg and j.g.clear(here,road[k][0]):next=road[k][0]
        else:break
    # A player with eight keys can graze an inside corner of a signposted turn.
    # Aim at the visible approach to the bend instead of across the wall.
    if not j.g.clear(here,next):
        var approach=[]
        for k in range(target-1,maxi(-1,target-7),-1):
            if j.g.clear(here,road[k][0]):
                approach.append(road[k][0])
                break
        if here.distance_to(next)<15.:
            var corner=j.g.path(here,next)
            if not corner.is_empty() and here.distance_to(corner[0])<9. and j.g.clear(here,corner[0]):
                approach.push_front(corner[0])
        if not approach.is_empty():next=approach.front()
    distance=here.distance_to(j.g.places[dest])
    if not noted.has(dest) and distance<21.:
        noted[dest]=true
        var hint={
            "high":"Олеш    Проводница у ящиков. Спросим про озеро?",
            "niche":"Олеш    Видишь брёвна? Нам через воду, на север.",
            "bank":"Тала    У берега тянет теплом. Проверь скалу на повороте.",
            "watch":"Тала    Здесь сухой шов. Подойди к скале и нажми R.",
            "hall":"Сава    У поста есть чистое полотно.",
            "shelf":"Тала    На северной стене ищите рыжую пыль. Я возьму кайло.",
            "cliff":"Рута    Дальше провал. Идём вдоль красных скал.",
            "lip":"Олеш    Следы крови ведут на юг. Кто-то ещё идёт за нами.",
            "pit":"Сава    Дайте мне подойти. Если некогда — используйте повязку.",
            "first":"Радан    Караул у ящиков примет сразу два тюка."
        }
        if hint.has(dest):j.notice(hint[dest])
    if index>=road.size():
        if path_id==0:destination="Подъём"
        if j.g.clear(here,j.g.places[PATHS[path_id].back()]):next=j.g.places[PATHS[path_id].back()]

func actors(j):
    if not guide.is_empty() and (guide.live or helped):
        j.seen_actors.append(follower)
    if guard.live:
        j.seen_actors.append({"id":-4,"costume":0,"pos":guard.pos,"face":Vector2(.35,-.65),"packed":false})

func use(j,f):
    if f.type=="post":
        if delivered or j.c.state.forged:
            j.notice("Караул    На втором ярусе обвал. Дальше прохода нет.")
        elif j.bag.get("iron",0)<2:
            j.notice("Караул    На крепи нужны два тюка чёрной косы.")
        else:
            delivered=true
            j.bag.iron-=2
            if j.bag.iron==0:j.bag.erase("iron")
            j.update_mass()
            j.notice("Караул    Железо приняли. Вот расписка для кузнеца.")
            j.messages.append("Вернитесь в Устье за 98 м. и новыми пластинами.")
        return
    if helped:return
    if j.hero().id!=5 and j.meds<=0:
        j.notice("Повязок нет. Подведите Саву и нажмите F.")
        return
    if j.hero().id!=5:j.meds-=1
    helped=true
    follower.hp=1.
    pursuing=true
    recruit_delay=1.6
    j.notice("Яр    Идти смогу. Только не оставляйте меня здесь.")
    j.messages.append("Сзади стая! Защитите проводника, затем H к подъёму.")

func tick(j,dt):
    if not west_mob and j.hero().pos.distance_squared_to(j.g.places.west)<75.*75.:west_guards(j)
    if not helped:return
    var a=follower.pos
    var target=j.hero().pos
    var gap=a.distance_to(target)
    guide.pos=a
    guide.at=a
    follower.moving=false
    if pursuing:
        recruit_delay-=dt
        if recruit_delay<=0.:
            pursuing=false
            var point=j.g.nearest(a+Vector2(-12,5),10.)
            if point.is_finite():j.b.spawn_pack(point,a,5,2)
    if gap<2.8 and j.g.ray(a,target):return
    wait-=dt
    if wait<=0. or escort_path.is_empty():
        wait=.27
        escort_path=j.g.path(a,target)
    while not escort_path.is_empty() and a.distance_to(escort_path[0])<.02:escort_path.remove_at(0)
    if escort_path.is_empty():return
    var step=escort_path[0]-a
    follower.pos=j.g.move_body(a,step.limit_length(dt*(5.6 if gap>6. else 4.5)))
    follower.face=step.normalized()
    follower.moving=true
    guide.pos=follower.pos
    guide.at=follower.pos

func reward(j,rescue):
    pay=0
    var s=j.c.state
    if rescue:return
    if helped and not s.aided:
        s.aided=true
        pay+=BONUS[1]
    if delivered and not s.forged:
        s.forged=true
        pay+=BONUS[2]
    if j.bag.has("rare"):s.wick=true
    if pay>0:
        var share=floori(pay/7.)
        s.fund+=share
        s.purse+=share
        s.paid="Награда %d м.   ·   Лично %d м."%[pay,share]
