extends RefCounted
const T = preload("res://trial.gd")
const Ground = preload("res://ground.gd")
const DT = .05
const EXIT = 5.3
var ground = Ground.new()
var units = []
var team = []
var foes = []
var scenario = 0
var veteran = true
var rule = 0
var alarm = 0
var paused = true
var result = ""
var clock = 0.0
var obtained = false
var kits = 2
var overhead = -1.0
var impact = Vector2.ZERO
var notices = {}
var events = []
var fx = []
var stats = {}
var contact = false
var at_gate = false
var serial = 0
var selected = -1

func actor(role,p,job):
	var row = T.ROLES[role]
	var u = {
		"id": units.size(), "role":role, "job":job, "name":row[1],
		"hp":row[2], "cap":row[2],"speed":row[3],"reach":row[4],
		"damage":row[5],"cost":row[6],"period":row[7],
		"p":p,"home":p,"face":Vector2.RIGHT if role<3 else Vector2.LEFT,
		"stride":0.0,"motion":false,"energy":100.0,"scar":false,
		"q":[],"state":"Готов" if role<3 else "Ждёт","cool":0.0,
		"guard":0.0,"wall":0.0,"pin":0.0,"stun":0.0,"special":0.0,
		"flash":0.0,"swing":0.0,"progress":0.0,"mem":p,"lost":0.0,
		"awake":false,"fled":false,"hidden":job=="drop","concealed":scenario==0 and job in ["rush","flank"],
		"side":0,"aim":-1,"wind":0.0,"seen":false,"warn":false
	}
	units.append(u)
	if role<3:
		team.append(u)
	else:
		foes.append(u)
	return u

func _init(level=0,trained=true,policy=0,notify=0):
	scenario = level
	veteran = trained
	rule = policy
	alarm = notify
	stats = {"orders":0,"auto":0,"manual":0,"attacks":0,"react":0,"hits":0,"falls":0,"help":0,"alerts":0,"first":-1.0,"harm":0,"retreat":0,"flank":0,"blocked":0}
	for i in 3:
		actor(i,T.START[i],"party")
	for f in T.PACK[scenario]:
		actor(f[0],Vector2(f[1],f[2]),f[3])
	if scenario == 2:
		team[1].p = Vector2(7.5,8)
		team[1].hp = 0
		team[1].scar = true
		team[1].state = "Нужна помощь"
	sight()
	log_line(T.BRIEF[scenario],"hint")

func log_line(s,kind="plain"):
	events.append([clock,s,kind])
	if events.size()>160:
		events.pop_front()

func once(key,s,kind="plain"):
	if not notices.has(key):
		notices[key] = true
		log_line(s,kind)

func signal_danger(key,s):
	if notices.has(key):
		return
	once(key,s,"danger")
	stats.alerts += 1
	if alarm==0:
		paused = true
		stats.auto += 1
	elif alarm==2:
		for u in team:
			if not u.q.is_empty() and u.q[0].cmd in ["go","mine"]:
				clear(u)
		log_line("Стой! Марш снят, боевые приказы остаются.","hint")

func active(u):
	return u.hp>0 and not u.hidden and not u.fled

func sees(u,p):
	return active(u) and u.p.distance_to(p)<=60 and ground.ray(u.p,p)

func sight():
	for e in foes:
		e.seen = false
		if active(e):
			if e.concealed:
				var scout = team[1]
				if e.awake or nearest(e,team,3.8)!=null:
					e.concealed = false
				elif veteran and sees(scout,e.p) and scout.p.distance_to(e.p)<11.6:
					e.concealed = false
					once("sign","Разведчик замечает ещё одну пару глаз в осыпи.","hint")
				else:
					continue
			for u in team:
				if sees(u,e.p):
					e.seen = true
					break

func selected_team():
	if selected<0:
		return team.filter(active)
	return [team[selected]] if active(team[selected]) else []

func clear(u):
	u.q.clear()
	u.progress = 0.0
	u.guard = 0.0
	u.state = "Готов" if active(u) else "Нужна помощь"

func order(cmd,p=Vector2.ZERO,target=-1,append=false):
	if result!="":
		return false
	var who = selected_team()
	if cmd=="back":
		who = team.filter(active)
		p = T.HOME
	if T.POWERS.has(cmd):
		var caster = team[T.POWERS[cmd][2]]
		if not active(caster):
			log_line(caster.name+" не может встать.","danger")
			return false
		who = [caster]
	if cmd=="aid":
		if target<0 or target>2 or active(units[target]) or kits<=0:
			log_line("Помощь недоступна. Осталось повязок — %d."%kits,"danger")
			return false
		p = units[target].p
		if who.is_empty():
			who = team.filter(active)
		who.sort_custom(func(a,b):return a.p.distance_to(p)<b.p.distance_to(p))
		who = who.slice(0,1)
	if who.is_empty():
		log_line("Выберите того, кто ещё на ногах.","hint")
		return false
	if cmd=="mine":
		p = T.VEIN
	if cmd in ["attack","pin","storm"]:
		if target<3 or target>=units.size() or not units[target].seen:
			log_line("Цель скрыта скалой.","hint")
			return false
		p = units[target].p
	if cmd=="go" and not ground.walkable(p):
		log_line("Там скала. Укажите свободное место.","hint")
		return false
	if not append and cmd!="back":
		at_gate = false
	if cmd=="stop":
		for u in who:
			clear(u)
		stats.orders+=1
		return true
	var pending = []
	for u in who:
		if append and u.q.size()>=10:
			log_line("Очередь заполнена. Предел — 10.","hint")
			return false
		var point = p
		if cmd in ["go","mine","back"] and who.size()>1:
			var offset = [Vector2.ZERO,Vector2(-1.10,-1.10),Vector2(-1.15,1.10)][u.id]
			if ground.walkable(p+offset):
				point += offset
		pending.append({"cmd":cmd,"p":point,"target":target,"wait":0.0,"group":who.size()>1})
	for i in who.size():
		var u = who[i]
		if not append:
			clear(u)
		u.q.append(pending[i])
	stats.orders += 1
	return true

func complete(u):
	if not u.q.is_empty():
		u.q.pop_front()
	u.progress = 0.0

func walk(u,dest,pace=1.0):
	if u.pin>0 or u.p.distance_to(dest)<.055:
		return
	var way = ground.path(u.p,dest)
	if way.is_empty():
		return
	var stop = way[0]
	if u.p.distance_to(stop)<.0001 and way.size()>1:
		stop = way[1]
	var at = u.p
	var step = u.speed*DT*pace*(.79 if u.scar else 1.0)
	u.p = u.p.move_toward(stop,step)
	u.motion = true
	u.face = at.direction_to(u.p)
	u.stride += at.distance_to(u.p)*4.7

func nearest(u,targets,limit,visible=true):
	var chosen = null
	for v in targets:
		if not active(v):
			continue
		var d = u.p.distance_to(v.p)
		if d<=limit and (not visible or sees(u,v.p)):
			chosen = v
			limit = d
	return chosen

func defend(u):
	return u.guard>0 or u.wall>0

func covered(u):
	var g = team[0]
	return active(g) and g.wall>0 and g.p.distance_to(u.p)<3.3 and ground.ray(g.p,u.p)

func add_fx(a,b,style,n=0,span=.36):
	serial+=1
	fx.append({"id":serial,"a":a,"b":b,"style":style,"n":n,"t":span,"span":span})

func harm(from,u,amount,magic=false):
	if not active(u):
		return
	if u.role<3:
		stats.hits += 1
		if stats.first<0:
			stats.first = clock
		if defend(u) or covered(u):
			amount = maxi(1,roundi(amount*(.18 if covered(u) else .3)))
			stats.blocked+=1
		elif u.role==0:
			amount = roundi(amount*.78)
		stats.harm += mini(amount,u.hp)
	else:
		if u.role==4 and not magic and from!=null and u.face.dot(u.p.direction_to(from.p))>.38:
			amount = maxi(2,roundi(amount*.24))
			once("shell","Плита спереди. Бейте сбоку или грозой.","hint")
		if not u.awake:
			wake(u,from)
	u.flash = .18
	u.hp = maxi(0,u.hp-amount)
	add_fx(u.p,u.p,"hurt" if u.role<3 else "cut",amount,.64)
	if u.hp==0:
		clear(u)
		u.wall = 0
		u.wind = 0
		u.seen = false
		if u.role<3:
			stats.falls += 1
			u.scar = true
			log_line(u.name+" падает. Нужна повязка!","danger")
		else:
			log_line(u.name+" повержен"+("а." if u.role==3 else "."),"good")
	elif u.role<3 and u.hp<=u.cap*.35 and not u.scar:
		u.scar = true
		log_line(u.name+" ранен, идёт медленнее.","danger")

func wake(e,u):
	if e.awake or not active(e):
		return
	e.awake = true
	e.mem = u.p
	e.lost = 0.0
	e.cool = .45
	contact = true
	if e.job!="drop":
		for v in foes:
			if active(v) and not v.awake and v.p.distance_to(e.p)<8.5:
				v.awake = true
				v.mem = u.p
				v.cool = .55
				v.lost = 0.0
				if v.job=="flank" and scenario==0:
					v.side = 1
		signal_danger("pack",["Стая бросилась к нам! Смотрите за тылом.","У жилы поднялась охрана!","Борзая идёт на шум!"][scenario])

func swing(u,e,automatic):
	if u.cool>0 or u.energy<u.cost:
		u.state = "Ловит дыхание" if u.energy<u.cost else "Целится"
		return
	u.face = u.p.direction_to(e.p)
	u.cool = u.period
	u.swing = .32
	u.energy-=u.cost
	u.state = ["Удар","Стрела","Искра"][u.id]
	add_fx(u.p,e.p,["slash","arrow","bolt"][u.id])
	stats.attacks += 1
	if automatic:
		stats.react += 1
		once("reflex%d"%u.id,u.name+(" держит дистанцию и бьёт по нападающему." if u.reach>2.5 and u.p.distance_to(e.p)>2.45 else " отвечает на ближнюю угрозу."),"detail")
	harm(u,e,u.damage)

func rescue(u,v,auto):
	if active(v) or kits<=0:
		if not auto:
			complete(u)
		return
	if u.p.distance_to(v.p)>1.35 or not ground.ray(u.p,v.p):
		u.state = "Спешит на помощь"
		walk(u,v.p)
		return
	u.progress += DT
	u.state = "Перевязка %.1f"%maxf(0,2.4-u.progress)
	if u.progress>=2.4:
		v.hp = roundi(v.cap*.48)
		v.energy = 55.0
		v.guard = 1.8
		v.state = "Под защитой"
		kits-=1
		stats.help+=1
		log_line(v.name+" снова на ногах. Рана осталась.","good")
		add_fx(u.p,v.p,"aid",v.hp,.9)
		u.progress = 0.0
		if not auto:
			complete(u)

func reflex(u):
	u.state = "На страже" if rule!=2 else "Ждёт приказа"
	if rule==2:
		u.progress = 0.0
		return
	var pro = veteran and rule==0
	# A lookout's sight is not the attacking unit's own line of fire.
	var target = nearest(u,foes.filter(func(e):return e.awake and e.seen and not (pro and e.warn)),maxf(5.4,u.reach) if pro else 2.45)
	if pro and kits>0 and target==null and not foes.any(func(e):return active(e) and e.awake and not e.warn and sees(u,e.p) and e.p.distance_to(u.p)<9.0):
		for v in team:
			if not active(v) and u.p.distance_to(v.p)<3.25 and sees(u,v.p) and nearest(v,team,3.25,false)==u:
				once("firstaid","Вблизи тихо. "+u.name+" начинает перевязку.","detail")
				rescue(u,v,true)
				return
	u.progress = 0.0
	if target==null:
		return
	if u.p.distance_to(target.p)<=u.reach:
		swing(u,target,true)
	elif u.role==0 and pro and target.p.distance_to(team[2].p)<4.8 and active(team[2]):
		once("cover","Страж перехватывает тварь рядом с магом.","detail")
		u.state = "Перехват у мага"
		walk(u,target.p)

func act(u):
	if u.guard>0:
		u.state = "Защита %.1f"%u.guard
		return
	if u.q.is_empty():
		reflex(u)
		return
	var o = u.q[0]
	var cmd = o.cmd
	var point = o.p
	u.state = T.COMMANDS[cmd]
	if cmd in ["go","mine","back"]:
		var near = u.p.distance_to(point)
		var arrived = near<=.14
		if near<.95 and ground.ray(u.p,point):
			for other in units:
				if other.id!=u.id and active(other) and other.p.distance_to(point)<.78:
					arrived = true
		if not arrived:
			var pace = 1.0
			if o.group and cmd!="back":
				for mate in team:
					if active(mate) and not mate.q.is_empty() and mate.q[0].p.distance_to(point)<2 and mate.p.distance_to(point)>u.p.distance_to(point)+3:
						pace = .60
			walk(u,point,pace)
			return
		if cmd=="back":
			at_gate = true
		if cmd=="mine" and not obtained:
			for sentry in foes:
				if sentry.role==4 and sentry.awake and sentry.stun<=0 and sees(sentry,T.VEIN) and not covered(u):
					once("guarding","Панцирник сторожит жилу. Нужен заслон или оглушение.","danger")
					complete(u)
					return
			u.progress+=DT
			u.state = "Добыча %.1f"%maxf(0,2-u.progress)
			if u.progress<2:
				return
			obtained = true
			log_line("Образец взят. Вернитесь втроём ко входу.","good")
		complete(u)
		return
	if cmd=="aid":
		rescue(u,units[o.target],false)
		return
	if cmd=="guard":
		u.guard = 3.0
		complete(u)
		return
	if T.POWERS.has(cmd):
		var skill = T.POWERS[cmd]
		if u.special>0 or u.energy<skill[3]:
			u.state = "Ждёт %.1f с"%maxf(u.special,(skill[3]-u.energy)/10.0)
			if o.target>=0 and not active(units[o.target]):
				complete(u)
			return
		if cmd=="shield":
			u.wall = 4.5
			add_fx(u.p,u.p,"shield",0,.8)
			log_line("Заслон на 4,5 с. Держитесь внутри круга.","good")
		else:
			if not approach(u,o,skill[4]):
				return
			var enemy = units[o.target]
			u.face = u.p.direction_to(enemy.p)
			u.swing = .34
			if cmd=="pin":
				enemy.pin = 4.5
				enemy.wind = 0.0
				enemy.stun = .9
				add_fx(u.p,enemy.p,"arrow")
				harm(u,enemy,33)
			elif cmd=="storm":
				add_fx(u.p,enemy.p,"storm",0,.7)
				for v in foes:
					if active(v) and v.p.distance_to(enemy.p)<=3.4 and ground.ray(enemy.p,v.p):
						v.stun = 2.3
						v.wind = 0.0
						harm(u,v,51,true)
		u.energy-=skill[3]
		u.special = skill[5]
		u.cool = maxf(u.cool,.7)
		complete(u)
		return
	if cmd=="attack" and approach(u,o,u.reach):
		swing(u,units[o.target],false)
		if not active(units[o.target]):
			complete(u)

func approach(u,o,reach):
	var e = units[o.target]
	if not active(e):
		complete(u)
		return false
	if not e.seen:
		o.wait += DT
		u.state = "Ищет цель"
		if o.wait>1.3:
			complete(u)
			once("lost%d"%e.id,"Цель пропала. Погоня прекращена.","hint")
		return false
	o.wait = 0.0
	o.p = e.p
	if not sees(u,e.p) or u.p.distance_to(e.p)>reach:
		u.state = "Выходит на удар"
		walk(u,e.p)
		return false
	return true

func enemy_turn(e):
	if e.stun>0:
		e.state = "Оглушён"
		return
	if not e.awake:
		var invader = nearest(e,team,8.0 if e.role==4 else (4.8 if e.job=="flank" else 6.25))
		if invader==null:
			return
		wake(e,invader)
	if e.role==3 and e.hp<=18:
		e.wind = 0.0
		e.state = "Бежит"
		if not e.warn:
			e.warn = true
			stats.retreat += 1
			if e.seen:
				once("flee","Раненая борзая уходит к норе.","good")
		var hole = Vector2(30,2)
		walk(e,hole,1.14)
		if e.p.distance_to(hole)<.5:
			e.fled = true
		return
	if e.wind>0:
		e.wind = maxf(0,e.wind-DT)
		if e.wind<=.001:
			e.wind = 0.0
			var victim = units[e.aim]
			e.cool = e.period
			if sees(e,victim.p) and active(victim) and e.p.distance_to(victim.p)<=e.reach+.48:
				e.swing = .32
				add_fx(e.p,victim.p,"stone" if e.role==4 else "bite")
				harm(e,victim,e.damage)
			else:
				add_fx(e.p,e.p,"miss")
		return
	var quarry = nearest(e,team,12.0)
	if e.role==4 and e.state=="К жиле" and quarry!=null and e.p.distance_to(quarry.p)<=e.reach:
		e.state = "Готовится"
	if e.side>0:
		# Follow the call around the long rock, without tracking through it.
		if quarry!=null and e.p.distance_to(quarry.p)<3.3:
			e.side = 0
		else:
			var mark = Vector2(21.3,15.2) if e.side==1 else Vector2(10.3,15.1)
			e.state = "В обход"
			walk(e,mark,1.13)
			if e.p.distance_to(mark)<.25:
				e.side+=1
				if e.side>2:
					e.side = 0
					stats.flank+=1
					if e.seen:
						once("rear","Обход с юга! Борзая за спиной.","danger")
			return
	if e.job=="flank" and active(team[2]) and sees(e,team[2].p) and e.p.distance_to(team[2].p)<8:
		quarry = team[2]
	if e.role!=4 and active(team[0]) and team[0].wall>0 and sees(e,team[0].p) and e.p.distance_to(team[0].p)<4.4:
		quarry = team[0]
	if e.role==4 and quarry!=null and (quarry.p.distance_to(e.home)>11.5 or (e.p.distance_to(e.home)>=4.4 and quarry.p.distance_to(e.p)>e.reach and quarry.p.distance_to(e.home)>4.4)):
		quarry = null
	if quarry!=null:
		e.mem = quarry.p
		e.lost = 0
	else:
		e.lost += DT
	if e.lost>2.6 or e.state=="К жиле":
		e.state = "К жиле" if e.role==4 else "Назад"
		if e.p.distance_to(e.home)>.22:
			walk(e,e.home,.8)
		else:
			e.awake = false
			e.state = "Ждёт"
		return
	if quarry!=null and e.p.distance_to(quarry.p)<=e.reach:
		e.face = e.p.direction_to(quarry.p)
		e.state = "Готовится"
		if e.cool<=0:
			e.aim = quarry.id
			e.wind = 1.15 if e.role==4 else .65
			e.state = "Бросок" if e.role==4 else "Укус"
		return
	e.state = "Погоня" if quarry!=null else "Ищет"
	if e.role!=4 or e.p.distance_to(e.home)<4.4 or e.mem.distance_to(e.home)<4.4:
		walk(e,e.mem)

func roof():
	if scenario!=2 or overhead==0:
		return
	if overhead<0:
		for u in team:
			if active(u) and u.p.x>10.9:
				impact = u.p
				overhead = 2.6
				signal_danger("roof","Сверху сыплется песок! Выйдите из круга.")
				break
		return
	overhead = maxf(0,overhead-DT)
	if overhead<=.001:
		overhead = 0
		var e = foes[1]
		e.p = impact
		e.home = impact
		e.mem = impact
		e.hidden = false
		e.awake = true
		e.cool = 1.2
		contact = true
		log_line("Скок на земле. Встречайте его ударом!","danger")
		add_fx(impact,impact,"drop",0,.66)
		for u in team:
			if active(u) and u.p.distance_to(impact)<2.9 and ground.ray(impact,u.p):
				harm(e,u,39,true)

func separate():
	for i in units.size():
		var a = units[i]
		if not active(a):
			continue
		for j in range(i):
			var b = units[j]
			if not active(b):
				continue
			var d = a.p.distance_to(b.p)
			if d<.94:
				var push = a.p.direction_to(b.p) if d>.001 else Vector2.RIGHT
				for u in [a,b]:
					var dest = u.p+push*(.94-d)*(-.51 if u==a else .51)
					if ground.walkable(dest) and ground.ray(u.p,dest,ground.PAD):
						u.p = dest

func tick():
	if paused or result!="":
		return
	clock += DT
	for f in fx:
		f.t-=DT
	fx = fx.filter(func(f):return f.t>0)
	for u in units:
		u.motion = false
		for key in ["cool","guard","wall","pin","stun","special","flash","swing"]:
			u[key] = maxf(0,u[key]-DT)
		if active(u) and u.role<3:
			var regen = 23 if u.guard>0 else (3 if u.cool>.25 else 10)
			u.energy = minf(100,u.energy+regen*DT)
	for u in team:
		if active(u):
			act(u)
	roof()
	sight()
	for e in foes:
		if active(e):
			enemy_turn(e)
	separate()
	sight()
	if team.all(func(u):return not active(u)):
		result = "Отряд пал"
	elif (at_gate or (obtained and team.all(active))) and team.all(func(u):return not active(u) or (u.p.x<EXIT and absf(u.p.y-9)<3.5)):
		if team.all(active):
			result = "Образец доставлен" if obtained else "Отход без добычи"
		else:
			result = "Товарищ остался внизу"
	if result!="":
		paused = true
		log_line(result,"good" if result=="Образец доставлен" else "danger")
