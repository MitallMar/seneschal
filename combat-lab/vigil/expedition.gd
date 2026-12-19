extends RefCounted
## All orders address the same actors on the dry surface of Cavern14.
const L=preload("res://land.gd")
const W=preload("res://wild.gd")
const Watch=preload("res://watch.gd")
const Combat=preload("res://contact.gd")
const NAMES=["Сава","Мира","Рен","Ива","Ульф","Лея"]
const ROLES=["Страж","Разведчица","Маг","Стрелок","Страж","Следопыт"]
const ORDERS=["Все за кирки","Один пост","Два поста","С дозорным"]
const CALLS=["Свисток","Флажок","Голос"]
const POLICIES=["По приказу","Затаиться","Дать бой"]
const PATHS=["Верхом","Низом"]
const PHASE={"ready":"На пороге","recon":"Разведка","out":"Переход","work":"Добыча","rest":"Привал","night":"Ночлег","hide":"В укрытии","hold":"Остановка","back":"Возвращение","fight":"Бой","end":"Итог"}
const JOB={"idle":"Ждёт","work":"Добыча","post":"Часовой","scout":"В дозоре","sleep":"Спит","rest":"Привал","hide":"Укрытие","go":"Переход","back":"К выходу","fight":"В бою","down":"Упал","lost":"Оставлен","aid":"Помогает"}
const OFFSETS=[Vector2(-1.1,-2.),Vector2(1.1,-2.),Vector2(-2.2,0),Vector2(2.2,0),Vector2(-1.1,2.),Vector2(1.1,2.)]
const ROUTE_TOP=L.NEAR
const ROUTE_LOW=L.LOW
const MAX_LOAD=14000
const FORMAT=304
var land
var wild
var watch=Watch.new()
var combat=Combat.new()
var s={}
var people=[]
var m={}
var flags={}

func _init(seed_value=3417,site=1,formation=1,opts={},map=null):
	land=map if map!=null else L.new()
	flags={"world":"live","noise":-1,"posts":true,"sight":true,"bad":false,"reverse":false,"veterans":true,
		"rotate":true,"sensitive":false,"route":0,"call":0,"policy":0,"lamp":true,"hours":8,"scout_first":false,"payload":MAX_LOAD,"arrival":true,"fallback":true,"old_posts":false}
	flags.merge(opts,true)
	wild=W.new(land,seed_value,flags.world)
	m={"commands":0,"auto":0,"manual":0,"alerts":0,"reports":0,"false":0,"meet":0,"ambush":0,
		"buffers":[],"cross":0,"battles":0,"avoided":0,"leads":[],"wounds":0,"downs":0,"lost":0,"harm":0,
		"dug":0,"dropped":0,"delivered":0,"delay":0,"work_time":0,"hand_time":0,"post_time":0,
		"rotations":0,"scout_first":0,"guards_first":0,"marks":0,"breaks":0,"slept":0,
		"night_attacks":0,"road_attacks":0,"signals_lost":0,"last_work":0,"reports_on_road":0,
		"previews":[],"automatic_dodges":0,"field_pauses":0,"spent_away":0,"encounters":0,
		"skirmishes":0,"records":[],"flanks":0,"aid":0,"dressing":0,"rallies":0,"automatic_restarts":0,"recon_reports":0,"recon_marks":0,"cancelled_shots":0,"bouts":0,"cover":0,"arrows":0,"spells":0,"first_alarm":-1,"first_attack":-1}
	s={"format":FORMAT,"seed":seed_value,"site":site,"plan":formation,"route":flags.route,
		"t":0,"phase":"ready","left":0,"span":flags.hours*3600,"paused":true,"stop":"Перед выходом",
		"result":"","goods":0,"kits":4,"lamp":flags.lamp,"sensitive":flags.sensitive,"call":flags.call,"policy":flags.policy,
		"rotate":flags.rotate,"rotation":0,"swap_at":0,"next_mark":0,"noise":0,"active":0,
		"magic_until":0,"magic":Vector2.ZERO,"blood_until":0,"blood":Vector2.ZERO,
		"centre":L.HOME,"saved":{},"auto_return":false,"shield":0,"stun":0,
		"feed":[],"truth":[],"foot":[],"pending":[],"reports":{},"last_track":{},"alert_id":-1,
		"ep":{},"custom":{},"effects":[],"precheck":flags.scout_first,"rally":L.HOME,
		"resume_lamp":flags.lamp,"brigade":0,"manual_hide":false,"noise_stop":-1000,
		"field_note":{},"brief":{},"field_track":"","signs":[],"arrived":false,"gangs":{},"latest":{},
		"report_at":{},"event_id":0,"last_shots":[],"station":L.HOME,"recon_back":false,"credit":0,"packets":0,"watches":0,"fight_since":-1,"last_harm":-999,"seen_now":[],"linked_now":[],"last_receipt":{},"deferred":"","duty_ids":[],"start_wounds":0}
	for i in 6:
		var hp=[130,90,80,92,120,88][i]
		people.append({"id":i,"name":NAMES[i],"p":L.HOME+OFFSETS[i],"body":land.point(L.HOME+OFFSETS[i]),"hp":hp,"max":hp,
			"wound":false,"lost":false,"xp":flags.veterans and i in [0,1,2,5],
			"tired":0,"power":100,"skill":0,"swing":0,"job":"idle","path":[],"next":[],
			"face":Vector2.UP,"heading":Vector2.UP,"stride":0.0,"last_step":-5,"stagger":0,"post":L.HOME,"post_id":-1,"turn":0,"watch_at":0,"channel":-1,
			"busy":0,"target":-1,"carry":-1,"carrier":-1,"risk":0,"ready":0,"wall_from":0,"aid":-1,"fraction":0,"alarm":0,"bleed":0,"action":{},"dressed":false,"fallback":0})
	for g in wild.packs:combat.prepare(g)
	log_note("Выберите жилу и посты. Enter отправит артель в путь.","hint")

func snapshot():
	return {"state":s,"pack":wild.packs,"tracks":wild.tracks,"external":wild.external,
		"causes":wild.causes,"people":people,"metrics":m,"flags":flags}.duplicate(true)

func restore(data):
	if not data is Dictionary or not data.get("state",{}) is Dictionary or data.get("state",{}).get("format",-1)!=FORMAT:return false
	for k in ["state","pack","tracks","external","causes","people","metrics","flags"]:
		if not data.has(k):return false
	if not data.people is Array or data.people.size()!=6 or not data.pack is Array:return false
	if not data.state.has_all(s.keys().filter(func(k):return k not in ["last_pause","last_clash_pause"])):return false
	if not data.metrics is Dictionary or not data.metrics.has_all(m.keys()):return false
	for i in 6:
		if not data.people[i] is Dictionary or data.people[i].get("id",-1)!=i or not data.people[i].has_all(people[i].keys()):return false
	var copy=data.duplicate(true)
	s=copy.state
	wild.packs=copy.pack
	wild.tracks=copy.tracks
	wild.external=copy.external
	wild.causes=copy.causes
	people=copy.people
	m=copy.metrics
	flags=copy.flags
	return true

func save_to(path):
	var f=FileAccess.open(path,FileAccess.WRITE)
	if f==null:return false
	f.store_var(snapshot())
	f.flush()
	return f.get_error()==OK

func load_from(path):
	var f=FileAccess.open(path,FileAccess.READ)
	if f==null:return false
	return restore(f.get_var(false))

static func stamp(t):
	var n=int(t)+8*3600
	return "Д%d  %02d:%02d:%02d"%[1+int(n/86400),int(n/3600)%24,int(n/60)%60,n%60]

func log_note(message,kind="plain"):
	s.feed.append([s.t,kind,message])
	if s.feed.size()>128:s.feed.pop_front()

func trace(message,id=-1):
	s.truth.append([s.t,id,message])
	if s.truth.size()>640:s.truth.pop_front()

func halt(title,alarm=false):
	if s.result!="":return
	if s.paused and alarm:
		if s.stop=="Нужна перевязка":return
		if s.stop.begins_with("Предупреждение") and title not in ["Ближняя угроза","Потеря","Нужна перевязка"]:return
	if not s.paused and alarm:
		m.auto+=1
		if title not in ["У жилы","Смена окончена","Груз на пределе","Ночлег окончен","Привал окончен","Конец разведки"]:m.field_pauses+=1
	s.paused=true
	s.stop=title

func alive(u):
	return not u.lost and u.hp>0

func capacity():
	var cap=0
	for u in people:
		if alive(u):cap+=maxi(0,flags.payload-((13000 if u.hp*2<u.max else 8000) if u.wound else 0))
		elif not u.lost:cap-=11000
	return maxi(0,cap)

func find_pack(id):
	for g in wild.packs:
		if g.id==id:return g
	return null

func trim_load():
	var excess=s.goods-capacity()
	if excess>0:
		s.goods-=excess
		m.dropped+=excess
		log_note("Освободили руки для раненых. Оставили %.1f кг."%(excess*.001),"danger")

func mine():
	return L.SITES[s.site]

func template():
	var out=[]
	for j in s.plan:
		var p=L.POSTS[s.site][j]
		var face=L.HEADINGS[s.site][j].normalized()
		if flags.old_posts and s.site==2:
			p=[Vector2(171.25,298.75),Vector2(201.25,343.75),Vector2(166.25,283.75)][j]
			face=[Vector2(-.4,-1.),Vector2(1.,-.15),Vector2(-.3,-1.)][j].normalized()
		if flags.bad:
			p=land.nearest(mine()+Vector2(4,5+j*2))
			face=Vector2.RIGHT
		if flags.reverse:face=-face
		out.append({"p":p,"face":face,"scout":j==2})
	return out

func posts():
	if not s.custom.is_empty():return s.custom
	var out={}
	var team_order=[5,4,1,0,3,2]
	var row=template()
	if not s.duty_ids.is_empty():
		for i in s.duty_ids.size():out[s.duty_ids[i]]=row[i]
		return out
	for i in row.size():
		for j in 6:
			var id=team_order[(s.rotation+i+j)%6]
			if alive(people[id]) and not out.has(id):
				out[id]=row[i]
				break
	return out

func desired(u,p):
	var q=p+OFFSETS[u.id]
	if land.open(q):return q
	for angle in [.55,-.55,1.3,-1.3]:
		q=p+OFFSETS[u.id].rotated(angle)*.76
		if land.open(q):return q
	return p

func position_actors():
	for u in people+wild.packs:
		var before=Vector2(u.body.x,u.body.z)
		if u.p!=before:
			var d=before.distance_to(u.p)
			u.heading=before.direction_to(u.p)
			u.stride+=d*3.48
			u.body=land.point(u.p)
			u.last_step=s.t
		elif u.has("job") and u.path.is_empty() and u.job in ["post","scout","work"]:
			u.heading=u.face if u.job!="work" else u.p.direction_to(mine())

func assign(u,task,p,face=Vector2.UP):
	if not alive(u) or not land.open(p):return false
	var path=land.route(u.p,p) if u.p.distance_to(p)>.2 else []
	if path.is_empty() and u.p.distance_to(p)>.2:return false
	if task=="fight" and u.job in ["work","sleep"]:
		u.ready=s.t+(8 if u.job=="work" else 14)
	if task!="fight":u.action.clear()
	if task!="scout":u.fallback=0
	if task!="back" and u.carry>=0 and people[u.carry].carrier<0:u.carry=-1
	u.job=task
	u.path=path
	u.post=p
	u.face=face.normalized()
	u.next.clear()
	u.turn=0
	u.busy=0
	u.target=-1
	u.aid=-1
	u.watch_at=s.t
	return true

func duty(u,line):
	if not alive(u) or u.aid>=0:return
	if line.has(u.id):
		var post=line[u.id]
		if s.centre.distance_to(mine())>42:
			post={"p":land.nearest(s.centre+post.face*9,10.),"face":post.face,"scout":post.scout}
			if post.p==Vector2.INF:post.p=s.centre
		var task="scout" if post.scout else "post"
		assign(u,task if flags.posts else "idle",post.p,post.face)
	else:
		var job={"work":"work","rest":"rest","night":"sleep","hold":"idle"}.get(s.phase,"idle")
		assign(u,job,desired(u,s.centre))

func staff():
	s.duty_ids.clear()
	var line=posts()
	if s.custom.is_empty():s.duty_ids=line.keys()
	for u in people:duty(u,line)
	s.swap_at=s.t+7200

func rotate():
	var before=posts()
	s.duty_ids.clear()
	s.rotation=(s.rotation+maxi(1,before.size()))%6
	if not s.custom.is_empty():
		var line={}
		var used=before.keys()
		for i in used:
			var next=i
			for step in range(1,7):
				var candidate=(i+step)%6
				if alive(people[candidate]) and not before.has(candidate) and not line.has(candidate):
					next=candidate
					break
			line[next]=before[i]
		s.custom=line
	if s.phase in ["work","rest","night","hold"]:staff()
	m.rotations+=1
	log_note("Смена караула. В пути обзор слабее.","hint")

func waypoints(from,dst,back):
	var via=[]
	var near_a=from.x<102. and from.y>356.
	if s.site!=0 and (back!=near_a):
		via.assign(ROUTE_TOP if s.route==0 else ROUTE_LOW)
		if back:via.reverse()
	via.append(dst)
	return via

func journey(u,dst,back,task,remaining=null):
	var via=waypoints(u.p,dst,back)
	if remaining!=null:
		via=via.filter(func(p):return p==dst or remaining.has(p))
	if not assign(u,task,via[0]):return
	var prev=via[0]
	for j in range(1,via.size()):
		u.path.append_array(land.route(prev,via[j]))
		prev=via[j]
	u.post=dst

func onward(u,back,remaining=null):
	if not alive(u):return
	journey(u,desired(u,s.centre),back,"back" if back else "go",remaining)

func recall_scout():
	var scout=people[1]
	if s.phase!="recon" or s.recon_back or not alive(scout):return
	s.recon_back=true
	journey(scout,desired(scout,L.HOME),true,"go")

func march(back=false,legs=[]):
	s.deferred=""
	s.phase="back" if back else "out"
	s.centre=L.HOME if back else mine()
	s.station=s.centre
	s.left=0
	s.saved.clear()
	s.auto_return=false
	for u in people:
		if u.carry>=0 and people[u.carry].carrier<0:u.carry=-1
		onward(u,back,legs[u.id] if legs.size()==6 else null)
	if back:
		for fallen in people:
			if fallen.lost or fallen.hp>0 or fallen.carrier>=0:continue
			var helpers=people.filter(func(v):return alive(v) and v.carry<0)
			if helpers.is_empty():break
			helpers.sort_custom(func(a,b):return a.p.distance_to(fallen.p)<b.p.distance_to(fallen.p))
			var helper=helpers[0]
			helper.carry=fallen.id
			var detour=land.route(helper.p,fallen.p)
			detour.append_array(land.route(fallen.p,helper.p))
			detour.append_array(helper.path)
			helper.path=detour
		trim_load()
		log_note("К выходу. Несём %.1f кг."%(s.goods*.001),"hint")
	else:
		log_note("Идём в Сухую нишу у входа." if s.site==0 else "Идём к жиле «%s». Подход — %s."%[L.NAMES[s.site],PATHS[s.route].to_lower()],"hint")

func begin(task,duration):
	s.deferred=""
	s.phase=task
	s.left=duration
	s.centre=mine() if task=="work" else s.station
	s.saved.clear()
	s.auto_return=false
	if task=="night":
		s.lamp=false
		log_note("Отбой. Наблюдают часовые." if not posts().is_empty() else "Отбой. Спят все, караула нет.","hint")
	if task=="work":log_note("Смена началась. Шум зависит от работающих рук.","hint")
	if task=="rest":log_note("Привал. Посты остаются." if not posts().is_empty() else "Привал. Все отдыхают, караула нет.","hint")
	staff()

func remember():
	if s.saved.is_empty():
		s.saved={"phase":s.phase,"left":s.left,"lamp":s.lamp,"duty":s.swap_at,"station":s.station}
		if s.phase in ["out","back"]:
			s.saved.legs=people.map(func(a):return a.path.duplicate())
			s.saved.route=s.route

func resume():
	if s.saved.is_empty():
		begin("work",s.span)
		return
	var f=s.saved.duplicate()
	s.saved.clear()
	s.lamp=f.lamp
	s.station=f.get("station",s.station)
	s.auto_return=false
	if f.phase in ["out","back","recon"]:
		s.precheck=false
		march(f.phase=="back",f.get("legs",[]) if s.route==f.get("route",s.route) else [])
	elif f.phase in ["work","night","rest"]:
		begin(f.phase,maxi(1,f.left))
		s.swap_at=f.get("duty",s.swap_at)
	else:
		s.phase="hold"
		for u in people:assign(u,"idle",u.p)

func hide(manual=true):
	remember()
	s.phase="hide"
	s.lamp=false
	s.left=245
	s.manual_hide=manual
	s.auto_return=not manual
	var c=mine()
	if s.saved.phase in ["out","back","ready","recon"]:
		c=people.filter(alive)[0].p
	var p=L.HIDES[s.site]
	if c.distance_to(mine())>12:
		p=land.nearest(c+Vector2(-9,6),4.)
		if p==Vector2.INF:p=c
	s.rally=p
	var report=s.reports.get(s.alert_id,{})
	for u in people:
		if u.aid>=0:continue
		if s.saved.phase=="recon" and u.id!=1:
			assign(u,"hide",u.p)
			continue
		var to=desired(u,p)
		if u.job in ["post","scout"] and not report.is_empty():
			# The lookout clears the approach laterally rather than crossing it.
			var away=report.p.direction_to(u.p)
			var side=Vector2(-away.y,away.x)
			var reach=20 if u.job=="scout" else 17
			var best=-INF
			var approach=report.p.direction_to(c)
			for turn in [1,-1,.7,-.7,.45,-.45]:
				for retreat in [6.,-1.,13.]:
					var q=u.p+side*reach*turn+away*retreat
					if not land.open(q) or not land.clear(u.p,q,L.BODY):continue
					var score=absf(approach.cross(q-report.p))-.14*q.distance_to(c)
					if not land.clear(report.p,q):score+=11
					if score>best:
						best=score
						to=q
		assign(u,"hide",to)
	log_note("Гасим свет, оставляем работу, уходим в укрытие.","hint")

func formation(which):
	s.custom.clear()
	s.duty_ids.clear()
	s.rotation=0
	s.plan=which
	if s.phase in ["work","night","rest","hold"]:staff()
	log_note(ORDERS[which]+(". Посты действуют до смены или отмены." if which>0 else ". Наблюдение только вблизи."),"hint")

func place(id,p,face,scouting=false):
	if not alive(people[id]) or not land.open(p) or face.length()<.1:return false
	if s.custom.is_empty():s.custom=posts().duplicate(true)
	s.custom[id]={"p":p,"face":face.normalized(),"scout":scouting}
	if s.phase in ["work","night","rest","hold"]:
		assign(people[id],"scout" if scouting else "post",p,face)
	log_note("%s получает отдельный сектор."%NAMES[id],"hint")
	return true

func recall(id):
	if s.custom.is_empty():s.custom=posts().duplicate(true)
	s.custom.erase(id)
	if s.custom.is_empty():
		s.plan=0
		s.duty_ids.clear()
	if s.phase in ["work","night","rest","hold"]:
		var job={"work":"work","night":"sleep","rest":"rest"}.get(s.phase,"idle")
		assign(people[id],job,desired(people[id],s.centre))
	log_note("Пост снят. "+NAMES[id]+" возвращается.","hint")

func order(cmd,id=-1,p=Vector2.ZERO,arg=0,append=false):
	if s.result!="":return false
	var who=people.filter(alive) if id<0 else [people[id]]
	match cmd:
		"plan":formation(arg)
		"site":
			if arg<0 or arg>2:return false
			s.site=arg
			s.arrived=false
			s.custom.clear()
			s.duty_ids.clear()
			if s.phase!="ready":march()
		"route":s.route=1-s.route
		"precheck":
			if s.phase!="ready":return false
			s.precheck=not s.precheck
		"go":
			if s.precheck and alive(people[1]):
				s.field_note={}
				s.brief={}
				s.field_track=""
				s.recon_back=false
				s.phase="recon"
				s.left=0
				journey(people[1],L.POSTS[s.site][2],false,"scout")
				people[1].face=L.HEADINGS[s.site][2].normalized()
				log_note("Мира идёт впереди. До доклада остальные ждут у входа.","hint")
			else:march()
		"work":
			if s.phase in ["ready","recon","out","back"] or people.filter(alive)[0].p.distance_to(mine())>44:march()
			else:begin("work",s.span)
		"post","scout":
			if s.phase in ["fight","hide"]:return false
			if id<0 or not place(id,p,arg,cmd=="scout"):return false
		"recall":
			if id<0:return false
			recall(id)
		"shift":rotate()
		"swap":s.rotate=not s.rotate
		"call":
			if id<0:s.call=(s.call+1)%3
			else:people[id].channel=(people[id].channel+2)%4-1
		"policy":s.policy=(s.policy+1)%3
		"light":s.lamp=not s.lamp
		"sensitive":s.sensitive=not s.sensitive
		"rest","night":
			if s.phase in ["ready","out","back","recon"]:return false
			if s.phase=="hold" and s.saved.get("phase","") in ["out","back","recon"]:
				s.station=people.filter(alive)[0].p
			begin(cmd,3600 if cmd=="rest" else 28800)
		"hide":hide()
		"resume":resume()
		"back":march(true)
		"drop":
			var dropped=mini(12000,s.goods)
			if not dropped:return false
			s.goods-=dropped
			m.dropped+=dropped
			log_note("Оставили %.1f кг, чтобы идти быстрее."%(dropped*.001),"hint")
		"stop","move":
			if id>=0 and not alive(people[id]):return false
			if cmd=="move" and not land.open(p):return false
			if (id<0 or s.phase in ["out","back","recon"]) and not append:
				remember()
				s.phase="hold"
			for u in who:
				var at=desired(u,p) if id<0 else p
				if cmd=="move" and append:
					var from=u.path.back() if not u.path.is_empty() else u.p
					var leg=land.route(from,at)
					if leg.is_empty():return false
					u.action.clear()
					u.aid=-1
					u.path.append_array(leg)
					u.job="go"
					u.post=at
				elif not assign(u,"go" if cmd=="move" else "idle",at if cmd=="move" else u.p):return false
		_:
			if not combat.command(self,cmd,id,arg):return false
	m.commands+=1
	return true

func daily(u,dt):
	if not alive(u):return
	var moving=not u.path.is_empty()
	if moving:
		var load_factor=1.0-.4*minf(1.0,float(s.goods)/maxi(1,capacity()))
		var speed=1.42 if u.job=="scout" else 1.14
		if u.job in ["back","go","hide","fight","aid"]:speed*=load_factor
		speed*=1.-u.tired/160000.
		if u.wound:speed*=.68
		if u.carry>=0:speed*=.72
		if u.job in ["go","back"] and s.phase in ["out","back"]:
			for mate in people:
				if alive(mate) and mate.job==u.job and not mate.path.is_empty() and mate.p.distance_to(s.centre)>u.p.distance_to(s.centre)+10:
					speed*=.32
					break
		if u.job=="hide":speed*=1.22
		L.travel(u,speed)
		if u.carry>=0:
			var v=people[u.carry]
			if v.lost or v.hp>0:u.carry=-1
			elif v.carrier==u.id or (v.p.distance_to(u.p)<.8 and land.clear(u.p,v.p,.18)):
				v.carrier=u.id
				v.p=u.p
		if u.path.is_empty() and u.job=="go" and s.phase!="out":u.job="idle"
		if u.id==0 and s.t>=s.next_mark:
			s.foot.append([s.t,u.p])
			s.next_mark=s.t+30
		if not u.path.is_empty():u.tired=mini(100000,u.tired+2)
		return
	var stress=0
	match u.job:
		"work":
			stress=3
			if s.phase=="work" and s.goods<capacity():
				s.active+=1
				m.hand_time+=dt
				# Integer thousandths of a gram carried between ticks.
				var rate=(500 if s.lamp else 294)*(.62 if u.wound else 1.0)
				for k in dt:
					u.fraction+=int(rate*(1.0-minf(100000,u.tired+3*k)/205000.0))
				var amount=mini(int(u.fraction/1000),capacity()-s.goods)
				u.fraction%=1000
				s.goods+=amount
				m.dug+=amount
		"post","scout":
			stress=2 if u.job=="scout" else 1
			m.post_time+=dt
			if u.job=="scout" and s.t>=u.watch_at:
				if u.fallback>0:
					if watch.nearby(self):
						u.watch_at=s.t+30
						return
					u.fallback=0
					u.turn=-1
				u.turn+=1
				u.watch_at=s.t+100
				var offset=Vector2(-u.face.y,u.face.x)*[0,12,0,-12][u.turn%4]
				var p=u.post+offset
				if land.open(p) and land.clear(u.p,p,L.BODY):
					u.path=land.route(u.p,p)
		"sleep":stress=-5
		"rest":stress=-4
		"fight":stress=4
		_:stress=-1
	u.tired=clampi(u.tired+stress*dt,0,100000)
	if u.job!="fight":u.power=mini(100,u.power+dt)

func all_in():
	for u in people:
		if alive(u) and not u.path.is_empty():return false
	return true

func end(reason):
	for u in people:
		if not u.lost and u.hp==0 and (u.p.distance_to(L.HOME)>9 or not people.any(alive)):
			u.lost=true
			m.lost+=1
	s.result=reason
	s.phase="end"
	s.paused=true
	s.stop=reason
	log_note(reason,"end")
	for e in s.ep.values():watch.finish(self,e)

func calendar(dt):
	if not people.any(alive):
		end("Некому возвращаться")
		return
	if s.t>=72*3600:
		end("Трое суток истекли")
		return
	match s.phase:
		"out":
			if all_in():
				begin("work",s.span)
		"recon":
			var scout=people[1]
			if alive(scout) and not s.recon_back and scout.p.distance_to(scout.post)<1.0:
				recall_scout()
			elif not alive(scout) or (s.recon_back and scout.path.is_empty()):
				s.precheck=false
				s.phase="hold"
				s.saved={"phase":"out","left":0,"lamp":s.lamp}
				if alive(scout):
					s.brief={"sighting":s.field_note.duplicate(),"tracks":s.field_track,"at":s.t}
					if not s.field_note.is_empty():
						m.recon_reports+=1
						var f=s.field_note
						log_note("Мира · %s, %s, %d м от жилы. Давность до %d мин."%[f.title,f.dir,roundi(f.p.distance_to(mine())),1+int((s.t-f.at)/60)],"danger")
					if s.field_track!="":
						m.recon_marks+=1
						log_note(s.field_track+" На момент осмотра.","hint")
					if s.field_track=="" and s.field_note.is_empty():
						log_note("Мира вернулась. На осмотренном пути примет не нашла.","hint")
				else:log_note("Мира не вернулась. Нужна помощь.","danger")
				halt("Конец разведки",true)
		"back":
			if people.all(func(u):return not alive(u) or u.p.distance_to(L.HOME)<=8):
				trim_load()
				m.delivered=s.goods
				end("Груз доставлен" if s.goods>0 else "Возврат без груза")
		"night","work","rest":
			if s.phase=="work":
				m.work_time+=dt
				m.last_work=s.t
				if flags.arrival and not s.arrived and s.active>0 and people.all(func(u):return u.job not in ["post","scout"] or u.path.is_empty() or u.turn>0):
					s.arrived=true
					log_note("Кирки в деле. Караул занял рубежи." if posts().size()>0 else "Все приступили к работе. Дальнего наблюдения нет.","good")
					halt("У жилы",true)
				if s.active==0:m.delay+=dt
			if s.phase=="night":m.slept+=dt
			if s.phase=="rest":m.breaks+=dt
			s.left-=dt
			if s.left<=0 or (s.phase=="work" and s.goods>=capacity()):
				var label={"work":"Смена окончена","night":"Ночлег окончен","rest":"Привал окончен"}[s.phase]
				if s.phase=="work" and s.goods>=capacity():label="Груз на пределе"
				s.phase="hold"
				s.left=0
				for u in people:
					if u.job in ["work","sleep","rest"]:assign(u,"idle",u.p)
				log_note(label+". Выберите дальнейшее дело.","good")
				halt(label,true)
				# A more urgent event may have claimed this same second.
				if s.stop!=label:s.deferred=label
			elif s.rotate and s.t>=s.swap_at and (s.plan>0 or not s.custom.is_empty()):rotate()
		"hold":
			if s.deferred!="" and not s.paused:
				var label=s.deferred
				s.deferred=""
				log_note(label+". Выберите дальнейшее дело.","good")
				halt(label,true)
		"hide":
			m.delay+=1
			s.left-=dt
			if s.left<=-180 and (s.manual_hide or s.auto_return):
				s.manual_hide=false
				s.auto_return=false
				log_note("Укрытие под наблюдением. Меняем позицию или встречаем удар.","danger")
				halt("Угроза остаётся",true)
			elif s.left<=0 and not watch.nearby(self):
				if s.auto_return:
					m.automatic_dodges+=1
					log_note("Прошли мимо. Возвращаемся к поручениям.","good")
					resume()
				elif s.manual_hide:
					s.manual_hide=false
					log_note("Стихло. Можно продолжать.","good")
					halt("Снова тихо",true)
		"fight":
			m.delay+=1
			if s.t-s.fight_since>=360:
				s.fight_since=s.t
				halt("Бой затянулся",true)
			elif not watch.nearby(self) and s.t-s.fight_since>25:
				if s.policy!=0 and s.start_wounds==m.wounds and not s.saved.is_empty() and s.saved.phase in ["work","rest","night"] and people.all(func(a):return a.hp>0 or a.lost):
					m.automatic_restarts+=1
					log_note("Угрозы не видно. Продолжаем поручение.","good")
					resume()
					return
				log_note("Контакт потерян. Проверьте раненых.","good")
				s.phase="hold"
				for u in people:
					if u.job=="fight":assign(u,"idle",u.p)
				halt("После боя",true)

# Bound batching to stationary intervals. The clock uses exactly this schedule
# at all playback rates. No path, lunge, posted signal or rotation is skipped.
func horizon():
	if not s.phase in ["night","work","rest"] or not s.pending.is_empty() or not s.effects.is_empty():return 1
	var d=12-s.t%12
	if s.left<=d or s.swap_at-s.t<=d and s.rotate and (s.plan>0 or not s.custom.is_empty()):return 1
	if s.phase=="work" and (s.active==0 or capacity()-s.goods<6*d):return 1
	for u in people:
		if not u.path.is_empty() or (u.hp==0 and not u.lost) or u.aid>=0 or u.job=="fight" or (u.job=="scout" and u.watch_at<=s.t+d):return 1
	for g in wild.packs:
		if g.hp<=0:continue
		if not g.path.is_empty() or g.hunt_until>0 or g.aggressive or g.bite>=0 or (g.roam and g.rest<=d) or g.noise_count in [1,2]:return 1
		if g.avoid>s.t and g.avoid<=s.t+d:return 1
	if not wild.external.is_empty() and wild.external[0].at<=s.t+d:return 1
	return d

func tick(dt=1):
	if s.paused or s.result!="":return
	s.t+=dt
	if s.phase in ["out","back","recon"]:m.spent_away+=dt
	s.active=0
	for u in people:daily(u,dt)
	s.noise=(flags.noise if flags.noise>=0 else s.active) if s.active>0 else 0
	if s.noise>0:s.noise_stop=s.t
	while not s.signs.is_empty() and s.t-s.signs[0].at>1200:s.signs.pop_front()
	while not s.foot.is_empty() and s.t-s.foot[0][0]>1800:s.foot.pop_front()
	while not s.effects.is_empty() and s.effects[0][0]<s.t:s.effects.pop_front()
	wild.changes(s.t)
	separate(people)
	for u in people:
		if u.carrier>=0:u.p=people[u.carrier].p
	position_actors()
	watch.observe(self)
	combat.advance(self,dt)
	separate(wild.packs)
	position_actors()
	calendar(dt)

func now():
	return s.t+s.credit

func settle():
	# A manual intervention in a quiet interval must not apply retroactively.
	if s.paused or s.credit<=0:return
	var span=s.credit
	s.credit=0
	tick(span)

func travelling():
	for u in people:
		if alive(u) and not u.path.is_empty():return true
	return false

func run(seconds,stop_at_change=false,stop_on_movement=false):
	if s.paused or s.result!="":return s.t
	s.credit+=seconds
	while s.credit>0 and not s.paused and s.result=="":
		var dt=horizon()
		if s.credit<dt:break
		s.credit-=dt
		var previous=s.phase
		tick(dt)
		if (stop_at_change and previous!=s.phase) or (stop_on_movement and travelling()):
			s.credit=0
			break
	if s.paused:s.credit=0
	return s.t

func separate(team):
	# A brief sideways yield, only for a body which has just moved. Never drag
	# a sentry away from a post or slide a unit through a corner.
	for a in team:
		if a.hp<=0 or (a.has("job") and a.carrier>=0):continue
		var from=Vector2(a.body.x,a.body.z)
		if a.p==from:continue
		for b in team:
			if a.id==b.id or b.hp<=0 or a.p.distance_squared_to(b.p)>.95:continue
			var axis=a.p-b.p
			var sideways=from.direction_to(a.p).orthogonal()
			if axis.dot(sideways)<0:sideways=-sideways
			var p=a.p+sideways*minf(.49,1.-axis.length())
			if not a.path.is_empty():
				var turn=a.path[0]
				var remaining=from.distance_to(turn)-a.p.distance_to(turn)
				if remaining>0 and p.distance_to(turn)>=from.distance_to(turn)-.001:
					# Two burdened walkers must not orbit their shared corner.
					p=a.p.move_toward(p,remaining*.52)
				if not land.clear(p,turn,L.BODY):continue
			if not land.open(p) or not land.clear(from,p,L.BODY):continue
			a.p=p

func known(g):
	if g.hp<=0 or g.id not in s.linked_now:return false
	var r=s.reports.get(g.id,{})
	return not r.is_empty() and r.certainty>=2 and s.t-r.at<9

func recent_signal():
	var r=s.reports.get(s.alert_id,{})
	if not r.is_empty() and s.t-r.at<140:return r
	return {}

func point_of_interest():
	var live=people.filter(alive)
	if live.is_empty():return s.centre
	if s.phase=="end" and s.result in ["Груз доставлен","Возврат без груза"]:return L.HOME
	if s.phase in ["out","back","ready"]:return live[0].p
	if s.phase=="recon":return people[1].p
	if s.phase=="hide":return s.rally
	if s.phase=="fight":
		var near=live[0].p
		var d=INF
		for g in wild.packs:
			if not known(g):continue
			for u in live:
				if u.p.distance_to(g.p)<d:
					d=u.p.distance_to(g.p)
					near=u.p.lerp(g.p,.45)
		if d<40:return near
	if s.phase=="hold" or s.phase=="fight":
		var p=Vector2.ZERO
		for u in live:p+=u.p
		return p/live.size()
	return s.centre
