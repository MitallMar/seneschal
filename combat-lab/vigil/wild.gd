extends RefCounted
## Background movement is independent of the party. No orders or player RNG here.
const L=preload("res://land.gd")
const KIND=["Борзая","Слушатель","Тягун","Скребок"]
const IDS=["combat_hounds","combat_ear","combat_drag","combat_scrape"]
const WATER="водопой"
const FOOD="кормёжка"
const DEN="логово"
const AMBUSH="засада"
const NEST="кладка"
const LOST="чужой отряд у логова"
const PATH="переход"
const STILL=["логово","водопой","кормёжка","засада","кладка","переход","чужой отряд у логова","новая нора"]
var land
var packs=[]
var tracks=[]
var causes=[]
var external=[]

const NEST_POINT=Vector2(196.25,323.75)
const AMBUSH_POINT=Vector2(171.25,301.25)
const DEN_POINT=Vector2(71.25,236.25)
const WATER_POINT=Vector2(71.25,158.75)
const FORAGE=Vector2(81.25,276.25)
const BURROW=Vector2(198.75,403.75)

func _init(map,seed_value,mode="live"):
	land=map
	if mode=="none":return
	var rng=RandomNumberGenerator.new()
	rng.seed=seed_value
	# All routes and initial positions exist before the first order. Only
	# forage, dens, throats of tunnels and water are destinations, never a post.
	make_group(rng,0,0,true,DEN_POINT,[FORAGE,Vector2(158.75,393.75),BURROW,Vector2(206.25,246.25),WATER_POINT,Vector2(93.75,196.25)])
	make_group(rng,1,0,true,BURROW,[Vector2(176.25,448.75),Vector2(166.25,381.25),Vector2(203.75,261.25),Vector2(232.5,179.5),Vector2(222.5,243.)])
	make_group(rng,2,1,true,Vector2(31.25,341.25),[Vector2(65.,327.),Vector2(171.25,308.75),WATER_POINT,FORAGE,Vector2(163.75,406.25),Vector2(71.,452.)])
	make_group(rng,3,3,true,Vector2(44.,396.),[Vector2(80.,390.),Vector2(90.,363.),Vector2(71.,448.),Vector2(45.,403.),Vector2(89.,453.),Vector2(84.,396.)])
	make_group(rng,4,2,false,NEST_POINT,[])
	make_group(rng,5,1,false,AMBUSH_POINT,[])
	if mode=="fixed":
		packs=packs.filter(func(g):return not g.roam)
		return
	var displacement=rng.randi_range(6,19)*3600
	var burrow=Vector2(88.75,372.5) if rng.randi_range(0,4)==0 else Vector2(123.75,211.25)
	for event in ["free","evict"]:
		for g in packs:
			if g.gang!=1:continue
			external.append({"at":displacement-(1800 if event=="free" else 0),"id":g.id,"action":event,
				"destination":spot(burrow,g.rank)})
	if rng.randi_range(0,5)==0:
		for g in packs:
			if g.gang==0:
				g.legs[2]=spot(Vector2(51.,425.),g.rank)

func spot(anchor,rank):
	var shift=[Vector2.ZERO,Vector2(-1.5,-1.7),Vector2(1.7,-2.8)][rank]
	var p=land.nearest(anchor+shift,24.)
	assert(p!=Vector2.INF,"Точка в породе "+str(anchor))
	return p

func make_group(rng,gang,kind,roam,home,stops):
	var start=rng.randi_range(0,stops.size())
	var first_rest=rng.randi_range(0,4400)
	var salt=rng.randi_range(1,10000)
	# A Listener may feed beyond the upper fork instead of sweeping the entry hall.
	if gang==2 and salt%3==0:stops[-1]=Vector2(63.75,261.25)
	for rank in (3 if kind==0 else 1):
		var legs=[]
		for point in [home]+stops:legs.append(spot(point,rank))
		var g={"id":packs.size(),"gang":gang,"rank":rank,"kind":kind,"roam":roam,"p":legs[start],
			"home":legs[0],"legs":legs,"index":start,"path":[],"state":"","goal":legs[start],"activity":"",
			"rest":first_rest+rank*2,"salt":salt,"turn":0,"next_mark":0,"hp":[64,106,155,22][kind],
			"vacant":false,"opening":Vector2.ZERO,"occupied":false,"hunt_until":0,"hunt_after":0,
			"side_until":0,"flank_done":false,"last_target":-1,"trail":0.0,"body":land.point(legs[start]),
			"heading":Vector2.DOWN,"stride":0.,"last_step":-5,"stagger":0,"last_cry":-120}
		g.activity=purpose(g)
		g.state=g.activity
		packs.append(g)

func purpose(g):
	if not g.roam:return NEST if g.kind==2 else AMBUSH
	if g.index==0:return "новая нора" if g.vacant else DEN
	if g.legs[g.index].distance_to(WATER_POINT)<8:return WATER
	if g.legs[g.index].distance_to(FORAGE)<8 or g.kind==3:return FOOD
	return "лежка у перехода"

func reason(g,t,what,at):
	causes.append([t,g.id,what,g.p,at])
	if causes.size()>500:causes.pop_front()

func direct(g,t,p,label):
	var path=land.route(g.p,p)
	if path.is_empty():return false
	g.goal=p
	g.path=path
	g.state=label
	reason(g,t,label,p)
	return true

func changes(t):
	while not external.is_empty() and external[0].at<=t:
		var event=external.pop_front()
		for g in packs:
			if g.id!=event.id or not g.roam or g.hp<=0:continue
			if not land.open(event.destination):continue
			if event.get("action","evict")=="free":
				g.opening=event.destination
				reason(g,t,"чужой отряд оставил дальнюю нору",event.destination)
				continue
			if event.destination!=g.opening:
				reason(g,t,"запасная нора занята, путь прежний",event.destination)
				continue
			g.hunt_until=0
			g.vacant=true
			g.occupied=false
			g.home=event.destination
			g.legs[0]=g.home
			g.index=0
			g.activity="новая нора"
			if not g.get("aggressive",false):
				direct(g,t,g.home,LOST)
			else:
				reason(g,t,"возврат к прежней норе закрыт",g.home)
	if t%12==0:
		for g in packs:
			if g.vacant and not g.occupied and g.p.distance_to(g.home)<1 and not g.get("aggressive",false) and g.hp>0:
				if packs.any(func(other):return other.gang!=g.gang and other.hp>0 and other.p.distance_to(g.home)<5):continue
				g.occupied=true
				g.opening=Vector2.ZERO
				reason(g,t,"заняли освободившуюся нору",g.home)
			if g.kind==0 and g.hp>0 and t>=g.hunt_after and g.hunt_until==0 and not g.get("aggressive",false) and g.get("avoid",0)<=t:
				for prey in packs:
					if prey.kind!=3 or prey.hp<=0 or prey.p.distance_to(g.p)>24 or not land.clear(g.p,prey.p):continue
					if not direct(g,t,prey.p,"охота на скребка"):continue
					g.hunt_until=t+42
					g.hunt_after=t+3600
					prey.index=(prey.index+1)%prey.legs.size()
					prey.activity=purpose(prey)
					direct(prey,t,prey.legs[prey.index],"уходит от борзых")
					break
	while not tracks.is_empty() and t-tracks[0].at>5400:
		tracks.pop_front()

func move(g,t,metres):
	if g.path.is_empty():return
	if g.next_mark<=t:
		tracks.append({"at":t,"id":g.id,"kind":g.kind,"p":g.p,"dir":g.p.direction_to(g.path[0])})
		g.next_mark=t+35
	L.travel(g,metres)

func routine(g,t,dt):
	if not g.roam or g.hp<=0:return
	if g.hunt_until>0:
		if not g.path.is_empty() and t<g.hunt_until:
			move(g,t,dt*1.52)
			return
		g.hunt_until=0
		direct(g,t,g.legs[g.index],"возврат с охоты")
	if g.path.is_empty():
		g.rest-=dt
		if g.rest>0:return
		g.index=(g.index+1)%g.legs.size()
		g.activity=purpose(g)
		direct(g,t,g.legs[g.index],PATH)
	move(g,t,dt*[1.16,.83,.54,.73][g.kind])
	if g.path.is_empty():
		g.turn+=1
		g.state=g.activity
		# Stateless dwell times make identical trajectories directly comparable.
		g.rest=([95,66,100,50][g.kind]+((g.salt*179+g.turn*307)%142))*60
		reason(g,t,g.activity,g.p)

func baseline(t,dt):
	changes(t)
	for g in packs:routine(g,t,dt)
