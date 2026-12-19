extends RefCounted
## Background movement is independent of the party. No orders or player RNG here.
const L=preload("res://land.gd")
const KIND=["Борзые","Слушатель","Тягун","Скребок"]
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

func _init(map,seed_value,mode="live"):
	land=map
	if mode=="none":return
	var rng=RandomNumberGenerator.new()
	rng.seed=seed_value
	# All groups generated in stable order before removing controls.
	make_pack(rng,0,true,Vector2(271,31),[Vector2(223,46),Vector2(223,229),L.WATER[1],Vector2(379,221),Vector2(392,45),L.FEED[1]])
	make_pack(rng,0,true,Vector2(459,237),[L.FEED[2],Vector2(393,220),Vector2(390,49),L.WATER[2],Vector2(454,42)])
	make_pack(rng,1,true,Vector2(196,251),[Vector2(219,219),Vector2(215,51),L.WATER[0],Vector2(214,49),Vector2(214,228),L.WATER[1]])
	make_pack(rng,3,true,Vector2(53,249),[L.FEED[0],Vector2(85,228),Vector2(88,53),L.WATER[0],Vector2(93,56),Vector2(90,222)])
	make_pack(rng,2,false,Vector2(403,172),[])
	make_pack(rng,1,false,Vector2(341,109),[])
	if mode=="fixed":
		packs=packs.filter(func(g):return not g.roam)
	var displacement=rng.randi_range(6,19)*3600
	var burrow=Vector2(219,249) if rng.randi_range(0,4)!=0 else Vector2(93,243)
	if mode!="fixed":
		# Two replaceable records from other expeditions. No party reference.
		external=[{"at":displacement-1800,"id":1,"action":"free","destination":burrow},
			{"at":displacement,"id":1,"action":"evict","destination":burrow}]
	# Occasionally a thirsty pack uses the western trough rather than the eastern one.
	if mode!="fixed" and rng.randi_range(0,5)==0:
		packs[0].legs[2]=Vector2(90,222)
		packs[0].legs[1]=Vector2(87,43)

func make_pack(rng,kind,roam,home,stops):
	var legs=[home]+stops
	var start=rng.randi_range(0,legs.size()-1)
	var count=3 if kind==0 else 1
	var label=DEN if roam else (NEST if kind==2 else AMBUSH)
	var g={"id":packs.size(),"kind":kind,"roam":roam,"p":legs[start],"home":home,"legs":legs,
		"index":start,"path":[],"state":label,"goal":legs[start],"activity":label,
		"rest":rng.randi_range(0,4400),"salt":rng.randi_range(1,10000),"turn":0,
		"next_mark":0,"hp":count*[66,103,156,22][kind],"size":count,"vacant":false,"opening":Vector2.ZERO,"occupied":false,
		"hunt_until":0,"hunt_after":0}
	g.activity=purpose(g)
	g.state=g.activity
	packs.append(g)

func purpose(g):
	if not g.roam:return NEST if g.kind==2 else AMBUSH
	if g.index==0:return "новая нора" if g.vacant else DEN
	if g.legs[g.index] in L.WATER:return WATER
	if g.legs[g.index] in L.FEED:return FOOD
	return "засада" if g.kind!=3 else FOOD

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
				if packs.any(func(other):return other.id!=g.id and other.hp>0 and other.p.distance_to(g.home)<5):continue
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
