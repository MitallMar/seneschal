extends RefCounted
## Enemy decisions use only stimuli. The existence of a watch order is not a trigger.
const CHASE="погоня"
const CHECK="проверка"
const FLEE="отход"
const RETURN="назад"

func prepare(g):
	g.merge({"full":g.hp,"aggressive":false,"memory":g.p,"until":0,"cool":0,
		"stun":0,"pin":0,"bite":-1,"wind":0,"noise_count":0,"heard_at":-100,
		"avoid":0,"sniff":0,"current_cue":"","last_probe":-100,"trail_time":-1})

func mark(x,g,where,cause,life):
	var t=x.s.t
	if g.current_cue==cause and g.memory.distance_to(where)<3:
		if not g.path.is_empty():g.until=t+life
		return
	g.current_cue=cause
	g.hunt_until=0
	g.aggressive=true
	g.memory=where
	g.until=t+life
	x.wild.direct(g,t,where,CHECK)
	x.trace("%s · реакция на %s. %s → %s."%[x.wild.KIND[g.kind],cause,g.p.snapped(Vector2.ONE),where.snapped(Vector2.ONE)],g.id)

func closest(x,g,c):
	var best=INF
	var found=null
	var s=x.s
	for u in x.people:
		if not x.alive(u):continue
		var d=u.p.distance_to(g.p)
		if d>43 or d>=best:continue
		var r=[18,13,12,4][g.kind]
		if g.state==CHASE:r+=10
		if s.lamp and u.p.distance_to(c)<9:r+=8
		if u.job=="scout":r-=5
		if u.job=="hide" and u.path.is_empty() and not s.lamp:r=4
		if d>r or not x.land.clear(g.p,u.p):continue
		best=d
		found=u
	return found

func perceive(x,g,c):
	var s=x.s
	var pos=g.p
	g.last_probe=s.t
	if s.magic_until>s.t and pos.distance_to(s.magic)<(97 if g.kind==1 else 67):
		mark(x,g,s.magic,"вспышку магии",65)
		return
	if s.blood_until>s.t and pos.distance_to(s.blood)<(78 if g.kind in [0,2] else 34):
		mark(x,g,s.blood,"запах крови",80)
		return
	if g.kind==2:return
	if s.noise>0:
		var r=[15,27,0,0][g.kind]+s.noise*[5,7,0,0][g.kind]
		if pos.distance_to(x.mine())<=r and (pos.distance_to(x.mine())<=r*.72 or x.land.clear(pos,x.mine())):
			if s.t-g.heard_at>7:g.noise_count=0
			g.heard_at=s.t
			g.noise_count+=1
			if g.noise_count>=(3 if g.kind==1 else 1):
				mark(x,g,x.mine(),"повторные удары" if g.kind==1 else "стук кирок",65)
				return
	if s.lamp and pos.distance_to(c)<(43 if g.kind==0 else 31) and x.land.clear(pos,c):
		mark(x,g,c,"свет",50)
		return
	if g.kind==0 and s.t>=g.sniff:
		g.sniff=s.t+5
		for i in range(s.foot.size()-1,-1,-1):
			var f=s.foot[i]
			if f[0]<=g.trail_time:break
			if pos.distance_to(f[1])<10 and x.land.clear(pos,f[1]):
				g.trail_time=f[0]
				mark(x,g,f[1],"след",42)
				break

func release(x,g,why):
	g.aggressive=false
	g.bite=-1
	g.wind=0
	g.avoid=x.s.t+(14400 if g.hp<g.full*.45 else 1800)
	g.flank_done=false
	g.side_until=0
	g.current_cue=""
	g.until=0
	g.noise_count=0
	var goal=g.home if not g.roam else g.legs[g.index]
	var label=FLEE if g.hp<g.full*.45 else RETURN
	if label==FLEE:
		goal=g.home
		g.index=0
		g.activity=x.wild.purpose(g)
	x.wild.direct(g,x.s.t,goal,label)
	x.trace("%s · %s. Отход к %s."%[x.wild.KIND[g.kind],why,goal],g.id)

func hit(x,u,amount,g):
	if not x.alive(u):return
	var s=x.s
	var shield=false
	for a in x.people:
		if x.alive(a) and a.wall_from<=s.t and a.risk>s.t and u.p.distance_to(a.p)<9 and x.land.clear(a.p,u.p):
			shield=true
			break
	if shield:
		x.m.cover+=1
		amount=roundi(amount*.22)
	elif u.job=="fight" and u.power>=8 and u.ready<=s.t:
		amount=roundi(amount*(.42 if u.id in [0,4] else .69))
		u.power-=8
	if s.t-s.last_harm>22 and s.phase not in ["fight","hide"] and s.policy==0 and not s.paused:
		x.log_note("Снова под ударом. Рядом с целью — "+u.name+".","danger")
		x.halt("Ближняя угроза",true)
	s.last_harm=s.t
	x.m.harm+=mini(amount,u.hp)
	u.hp=maxi(0,u.hp-amount)
	u.stagger=s.t+1
	g.heading=g.p.direction_to(u.p)
	s.effects.append([s.t+2,g.p,u.p,"hurt",amount])
	if u.hp<u.max*.7:
		if not u.wound:
			x.m.wounds+=1
			x.log_note(u.name+" · рана. Меньше ноша и скорость.","danger")
		u.wound=true
		s.blood=u.p
		s.blood_until=s.t+1800
	if not u.hp:
		if u.carry>=0:
			x.people[u.carry].carrier=-1
			u.carry=-1
		u.job="down"
		u.action.clear()
		u.aid=-1
		u.path.clear()
		u.bleed=s.t+300
		x.m.downs+=1
		x.log_note(u.name+" без сил. На помощь есть пять минут.","danger")
		x.halt("Нужна перевязка",true)

func hurt(x,g,damage,attacker,magic=false):
	if g.hp<=0:return
	if g.kind==2 and not magic:damage=maxi(1,roundi(damage*.42))
	g.hp=maxi(0,g.hp-damage)
	g.stagger=x.s.t+1
	attacker.heading=attacker.p.direction_to(g.p)
	if magic:x.m.spells+=1
	elif attacker.id not in [0,4]:x.m.arrows+=1
	x.s.effects.append([x.s.t+2,attacker.p,g.p,"magic" if magic else "hit",damage])
	if g.hp==0:
		g.path.clear()
		g.aggressive=false
		x.s.reports.erase(g.id)
		x.s.pending=x.s.pending.filter(func(m):return m.id!=g.id)
		x.log_note("Противник повержен. "+x.wild.KIND[g.kind]+".","good")
		x.trace("Противник перестал действовать.",g.id)
	elif g.hp<=g.full*(.39 if g.kind==0 else .22):
		release(x,g,"ранение")
		x.log_note("Противник отступает.","good")
	elif not g.aggressive:
		mark(x,g,attacker.p,"ответный удар",45)

func chase(x,g,target):
	var s=x.s
	var d=g.p.distance_to(target.p)
	if g.state!=CHASE:
		x.trace("%s · цель %s замечена в %.1f м. Начало погони."%[x.wild.KIND[g.kind],target.name,d],g.id)
		g.state=CHASE
		g.hunt_until=0
		g.bite=-1
		g.path.clear()
	g.aggressive=true
	g.memory=target.p
	g.until=s.t+25
	if d<=[2.05,3.25,2.2,1][g.kind] and x.land.clear(g.p,target.p,.18):
		if g.cool<=s.t and g.bite<0:
			x.watch.clash(x,g)
			g.bite=target.id
			g.wind=s.t+2
		return
	if g.pin>s.t:return
	if g.kind==0 and g.rank>0 and not g.flank_done and d>=6 and d<23:
		var direct=g.p.direction_to(target.p)
		var flank=target.p+direct.orthogonal()*(4.7 if g.rank==1 else -4.7)+direct*1.1
		g.flank_done=true
		if x.land.open(flank) and x.land.clear(g.p,flank,.5):
			g.path=[flank]
			g.side_until=s.t+8
			x.m.flanks+=1
			x.trace("Попытка обхода. Боковая точка "+str(flank.snapped(Vector2.ONE)),g.id)
	if g.path.is_empty() or (g.side_until<=s.t and g.path.back().distance_to(target.p)>1.3):
		g.path=x.land.route(g.p,target.p)
	x.wild.move(g,s.t,minf(d-1.42,[2.65,2.11,1.56,.86][g.kind]))

func attack(x,g):
	var s=x.s
	if g.wind>s.t:return
	var target=x.people[g.bite]
	g.bite=-1
	g.cool=s.t+(6 if g.kind==2 else 5)
	if not x.alive(target) or not x.land.clear(g.p,target.p,.18) or g.p.distance_to(target.p)>[2.75,4.1,3.15,1.][g.kind]:return
	hit(x,target,[24,36,39,0][g.kind],g)

func beast(x,g,c):
	var s=x.s
	if g.hp<=0:return
	if g.state in ["логово","кормёжка","новая нора"] and g.rest>0 and s.t%60==0 and not g.aggressive:
		g.hp=mini(g.full,g.hp+1)
	if g.kind==3 or x.flags.world=="transit":
		x.wild.routine(g,s.t,1)
		return
	if g.stun>s.t:return
	if g.bite>=0:
		attack(x,g)
		return
	if g.state in [FLEE,RETURN]:
		x.wild.move(g,s.t,1.75 if g.state==FLEE else 1.0)
		if g.path.is_empty():
			g.rest=(14400+g.salt%3600) if g.state==FLEE else 2400
			g.state=g.activity
		return
	if s.t>=g.avoid:
		var target=closest(x,g,c)
		if target!=null and (g.kind!=2 or g.home.distance_to(target.p)<23):
			chase(x,g,target)
			return
		if g.state==CHASE:
			g.current_cue=""
			x.trace("Из виду потеряли, проверяют последнее место.",g.id)
			g.state=CHECK
			g.path=x.land.route(g.p,g.memory)
		if g.noise_count in [1,2] and s.t-g.heard_at>7:g.noise_count=0
		if not g.aggressive or s.t-g.last_probe>=6:
			perceive(x,g,c)
	if g.aggressive:
		if s.t>=g.until or (g.kind==2 and g.p.distance_to(g.home)>24):
			release(x,g,"след потерян")
			return
		if g.pin<=s.t:x.wild.move(g,s.t,1.43)
	else:
		x.wild.routine(g,s.t,1)

func engage(x):
	if x.s.phase=="fight":return
	x.remember()
	x.s.phase="fight"
	x.s.fight_since=x.s.t
	x.s.start_wounds=x.m.wounds
	x.m.bouts+=1

func form(x):
	engage(x)
	var r=x.s.reports.get(x.s.alert_id,{})
	var anchor=null
	if not r.is_empty() and x.s.t-r.at<35:
		for u in x.people:
			if not x.alive(u):continue
			if u.job=="scout" and u.p.distance_to(x.watch.centre(x))>23. and u.fallback>0:continue
			if anchor==null or u.p.distance_to(r.p)<anchor.distance_to(r.p):anchor=u.p
	for u in x.people:
		if not x.alive(u) or u.aid>=0:continue
		var goal=u.p
		if anchor!=null and u.p.distance_to(anchor)>(8. if u.id in [0,4] else 15.):
			var route=x.land.route(u.p,anchor)
			if not route.is_empty():
				var prev=route[route.size()-2] if route.size()>1 else u.p
				goal=anchor.move_toward(prev,3 if u.id in [0,4] else 11)
		x.assign(u,"fight",goal)
	x.log_note("Стрелки держат проход, стражи прикрывают.","hint")

func enemy_for(x,u,distance):
	var target=null
	for g in x.wild.packs:
		if g.hp<=0 or (u.target<0 and (g.kind==3 or g.state in [FLEE,RETURN])):continue
		if u.target>=0 and (u.target!=g.id or not x.known(g)):continue
		if u.target<0 and not g.aggressive and u.job!="fight":continue
		var d=u.p.distance_to(g.p)
		if d<distance and x.land.clear(u.p,g.p,.18 if u.id in [0,4] else .0) and g.id in x.s.seen_now:
			target=g
			distance=d
	return target

func assist(x,u):
	var v=x.people[u.aid]
	if x.s.kits<=0 or (v.hp>0 and (v.dressed or not v.wound)) or v.lost:
		u.aid=-1
		u.job="idle"
		return
	if u.p.distance_to(v.p)>2.0 or not x.land.clear(u.p,v.p):
		u.busy=0
		if u.path.is_empty():u.path=x.land.route(u.p,v.p)
		return
	u.path.clear()
	if u.busy==0:u.busy=x.s.t+(14 if v.hp<=0 else 28)
	if u.busy>x.s.t:return
	x.s.kits-=1
	var raised=v.hp<=0
	if raised:
		x.m.aid+=1
		v.hp=roundi(v.max*.45)
		v.bleed=0
	else:
		x.m.dressing+=1
		v.hp=mini(roundi(v.max*.8),v.hp+roundi(v.max*.27))
		v.dressed=true
	if v.carrier>=0:
		x.people[v.carrier].carry=-1
		v.carrier=-1
	v.job="idle"
	v.path.clear()
	u.job="idle"
	u.aid=-1
	x.log_note(v.name+(" снова на ногах." if raised else " · повязка наложена. Рана ещё сказывается."),"good")
	if x.s.phase in ["work","night","rest"]:
		x.duty(u,x.posts())
		x.duty(v,x.posts())
	elif x.s.phase in ["out","back"]:
		x.onward(u,x.s.phase=="back")
		x.onward(v,x.s.phase=="back")
	elif x.s.phase=="fight":
		x.assign(u,"fight",u.p)
		x.assign(v,"fight",v.p)
	elif x.s.phase=="hold" and not x.people.any(func(a):return a.aid>=0):
		x.halt("Перевязка окончена",true)

func hero(x,u):
	var s=x.s
	if u.lost:return
	if u.hp==0:
		if u.carrier<0 and s.t>=u.bleed:
			u.lost=true
			x.m.lost+=1
			u.job="lost"
			x.log_note("Потеря · "+u.name+".","danger")
			x.halt("Потеря",true)
		return
	if u.aid>=0:
		assist(x,u)
		return
	if u.job=="fight":u.power=mini(100,u.power+2)
	if not u.action.is_empty():
		release_shot(x,u)
		return
	if u.ready>s.t or u.swing>s.t or u.power<13:return
	if not u.path.is_empty():
		if u.job!="fight" or not enemy_for(x,u,2.65 if u.id in [0,4] else 21.):return
		u.path.clear()
	var ready=u.job=="fight"
	var free=u.job in ["post","scout","idle"]
	if not ready and not free and s.t-s.last_harm>9:return
	var reach=[2.65,30,24,32,2.65,27][u.id]
	var limit=reach if ready else (minf(22,reach) if free and u.xp else minf(6,reach))
	var g=enemy_for(x,u,limit)
	if not g:
		if ready and u.target>=0 and x.known(x.find_pack(u.target)):
			u.path=x.land.route(u.p,x.find_pack(u.target).p)
		elif ready and u.id in [0,4]:
			var near=enemy_for(x,u,14)
			if near:u.path=x.land.route(u.p,near.p)
		if ready and u.target>=0 and not x.known(x.find_pack(u.target)):u.target=-1
		return
	x.watch.clash(x,g)
	u.power-=13
	u.swing=s.t+[4,5,6,5,4,5][u.id]
	hurt(x,g,[23,15,20,17,21,14][u.id],u,u.id==2)

func command(x,cmd,id,arg):
	var s=x.s
	var who=x.people.filter(x.alive) if id<0 else [x.people[id]]
	if who.is_empty():return false
	match cmd:
		"fight":form(x)
		"aid":
			if s.kits<=0:return false
			var pending=x.people.filter(func(v):return x.alive(v) and v.aid>=0).map(func(a):return a.aid)
			who=who.filter(func(v):return x.alive(v) and v.aid<0)
			var fallen=x.people.filter(func(u):return not u.lost and u.hp==0 and not u.id in pending)
			if fallen.is_empty() and s.phase in ["hold","work","rest","night"]:
				fallen=x.people.filter(func(u):return x.alive(u) and not u.dressed and u.wound and not u.id in pending and u.aid<0)
				fallen.sort_custom(func(a,b):return float(a.hp)/a.max<float(b.hp)/b.max)
			if fallen.is_empty() or who.is_empty() or pending.size()>=s.kits:return false
			var v=fallen[0]
			who.sort_custom(func(a,b):return a.p.distance_to(v.p)<b.p.distance_to(v.p))
			var healer=who[0]
			if not x.assign(healer,"aid",v.p):return false
			if v.hp>0 and healer.id!=v.id:x.assign(v,"idle",v.p)
			healer.aid=v.id
			x.log_note(v.name+" · перевязка своей раны." if v.id==healer.id else "Перевязка · %s. Помогает %s."%[v.name,healer.name],"hint")
		"attack":
			var g=x.find_pack(arg)
			who=who.filter(func(v):return x.alive(v) and v.aid<0)
			if g==null or not x.known(g) or who.is_empty():return false
			engage(x)
			s.alert_id=arg
			for u in who:
				x.assign(u,"fight",u.p)
				u.target=arg
			x.log_note("Цель — "+x.wild.KIND[g.kind]+".","danger")

		"shield","pin","magic":
			var i=["shield","pin","magic"].find(cmd)
			var u=x.people[i]
			if not x.alive(u) or u.skill>s.t or u.power<32 or u.aid>=0 or not u.action.is_empty():return false
			if i==0:
				u.wall_from=maxi(s.t+(8 if u.job in ["work","sleep"] else 0),u.ready)
				u.risk=u.wall_from+18
				u.power-=32
				u.skill=s.t+50
				x.log_note("Заслон в радиусе 9 м через %d с на 18 с."%(u.wall_from-s.t),"good")
			else:
				var g=x.find_pack(arg)
				if not clear_shot(x,u,g):return false
				engage(x)
				x.assign(u,"fight",u.p)
				s.alert_id=g.id
				u.target=g.id
				u.action={"id":g.id,"due":maxi(s.t,u.ready)+i,"spell":i==2}
				x.log_note("%s · %s через %d с. Нужна видимость."%[u.name,"вспышка" if i==2 else "стрела",u.action.due-s.t],"hint")
		_:return false
	return true

func clear_shot(x,u,g):
	return g!=null and x.known(g) and x.land.clear(u.p,g.p) and x.land.point(u.p).distance_to(x.land.point(g.p))<=36

func release_shot(x,u):
	if u.action.due>x.s.t:return
	var g=x.find_pack(u.action.id)
	var spell=u.action.spell
	u.action.clear()
	if not clear_shot(x,u,g) or u.power<32:
		x.m.cancelled_shots+=1
		x.log_note(u.name+" · срыв приёма. Проверьте луч и силы.","hint")
		u.target=-1
		return
	x.watch.clash(x,g)
	u.power-=32
	u.skill=x.s.t+50
	u.swing=x.s.t+5
	if spell:
		x.s.magic_until=x.s.t+48
		x.s.magic=u.p
		g.stun=x.s.t+9
		g.bite=-1
		hurt(x,g,56,u,true)
	else:
		g.pin=x.s.t+14
		hurt(x,g,30,u)

func advance(x,dt):
	var c=x.watch.centre(x)
	for g in x.wild.packs:
		if dt>1 and g.roam and g.hp>0:g.rest-=dt-1
		beast(x,g,c)
	if x.flags.world!="transit":
		for u in x.people:hero(x,u)
