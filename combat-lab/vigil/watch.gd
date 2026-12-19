extends RefCounted
## Only the report and current observation buffers are for the field UI.
const DIRS=["восток","юго-восток","юг","юго-запад","запад","северо-запад","север","северо-восток"]
const SIGNS=["цепочка лап","рябь в лужах","борозды","стружка"]
func bearing(v):
	return DIRS[posmod(roundi(v.angle()*4.0/PI),8)]

func centre(x):
	if x.s.phase in ["out","back","ready","recon"] or (not x.s.saved.is_empty() and x.s.saved.phase in ["out","back","recon"]):
		for u in x.people:
			if x.alive(u) and not u.job in ["scout","post"]:return u.p
	return x.s.centre

func nearby(x):
	for r in x.s.reports.values():
		if r.urgent and r.active and x.s.t-r.at<32:return true
	return x.s.t-x.s.last_harm<22

func create_episode(g,t):
	return {"id":g.id,"gang":g.gang,"kind":g.kind,"roam":g.roam,"contact_at":-1,"phase":"","opened":t,"seen":-1,"last":t,"contact":false,"danger":false,"strike":-1,
		"alarm":false,"warning":-1,"idle_at":-1,"done":false,"engaged":false,"first":"","near":INF,"point":g.p,"end_at":-1,"crossed":false}

func meet(x,g,e,d):
	e.near=minf(e.near,d)
	if not e.contact and d<=32 and g.kind!=3:
		e.contact=true
		e.contact_at=x.s.t
		e.phase=x.s.saved.get("phase",x.s.phase)
		if x.s.t-x.s.gangs.get(g.gang,-1000)>120:x.m.encounters+=1
		x.s.gangs[g.gang]=x.s.t
		x.m.meet+=1
		x.trace("Сближение с человеком на 32 м. %s"%g.p.snapped(Vector2.ONE),g.id)

func clash(x,g):
	var e=x.s.ep[g.id]
	if not e.contact:meet(x,g,e,0)
	if e.engaged:
		if x.s.phase!="fight" and x.s.t-x.s.last_harm>22 and x.s.t-e.get("last_clash",0)>26:
			x.log_note("Возобновилась атака. "+x.wild.KIND[g.kind]+".","danger")
			if x.s.policy==0:x.halt("Ближняя угроза",true)
			else:x.combat.form(x)
		e.last_clash=x.s.t
		return
	e.engaged=true
	e.last_clash=x.s.t
	e.strike=x.s.t
	x.m.battles+=1
	if x.m.first_attack<0:x.m.first_attack=x.s.t
	if x.s.t-x.s.latest.get(g.gang,-1000)>120:x.m.skirmishes+=1
	x.s.latest[g.gang]=x.s.t
	if x.s.phase=="night" or x.s.saved.get("phase","")=="night":x.m.night_attacks+=1
	if x.s.phase in ["out","back"] or x.s.saved.get("phase","") in ["out","back"]:x.m.road_attacks+=1
	var lead=0 if e.warning<0 or (e.idle_at>=0 and x.s.t-e.idle_at>=90) else maxi(0,x.s.t-e.warning)
	if lead<8 and g.aggressive:x.m.ambush+=1
	x.m.leads.append(lead)
	x.trace("Начало боя. Фора по доставленному докладу %d с."%lead,g.id)
	if x.s.phase!="fight" and x.s.t-x.s.get("last_clash_pause",-200)>8:
		x.s.last_clash_pause=x.s.t
		e.alarm=true
		x.s.alert_id=g.id
		x.log_note("Атака рядом! "+x.wild.KIND[g.kind]+".","danger")
		if x.s.policy==0 or x.s.phase in ["out","back"]:
			x.halt("Ближняя угроза",true)
		else:x.combat.form(x)

func finish(x,e):
	if e.done:return
	e.done=true
	e.end_at=x.s.t
	if e.kind!=3 and (e.seen>=0 or e.contact):
		x.m.records.append([e.id,e.gang,e.kind,e.roam,e.opened,e.seen,e.warning,e.contact_at,e.strike,e.end_at,e.phase,e.first,snappedf(e.near,.1)])
	if e.contact and not e.engaged:x.m.avoided+=1
	if e.contact:
		x.trace("Контакт завершён %s. Минимум %.1f м."%["боем" if e.engaged else "без боя",e.near],e.id)

func detect(x,u,g,d):
	var watching=x.flags.sight and u.job in ["post","scout"] and u.path.is_empty()
	var busy=u.job in ["work","sleep","aid"]
	var trained=1.0 if u.xp else .78
	var tired=1.0-u.tired/230000.0
	var cosine=u.face.dot(u.p.direction_to(g.p))
	var range_m=27.0
	if watching:range_m=60.0 if cosine>=.45 else (20.0 if cosine>-.25 else 9.0)
	elif u.job=="work":range_m=10.0
	elif u.job=="sleep":range_m=3.0
	elif u.job=="scout" and x.flags.sight:range_m=42.0
	elif u.job=="fight":range_m=48.0
	elif u.job=="hide":range_m=55.0 if u.xp else 33.0
	var light=1.0 if x.s.lamp else (.87 if watching else .65)
	var reach=range_m*trained*tired*light
	if g.state=="засада" and not g.aggressive:reach*=.64
	if g.kind==3:reach*=.72
	if d<=maxf(3.2,reach) and x.land.clear(u.p,g.p):
		return 3 if u.xp or d<=17 else 2
	if not g.path.is_empty():
		var heard=(32.0 if watching else (4.0 if busy else 14.0))*tired*(1.0-.075*x.s.noise)
		if d<heard and (d<heard*.55 or x.land.clear(u.p,g.p)):return 1
	return 0

func deliver(x,msg):
	var s=x.s
	if not s.ep.has(msg.id):return
	var e=s.ep[msg.id]
	if e.opened!=msg.opened or e.done:return
	var id=msg.id
	var old=s.reports.get(id,{})
	if not old.is_empty() and old.at>msg.at:return
	s.reports[id]=msg
	e.known=s.t
	var first=e.seen<0
	if first:
		e.seen=s.t
		e.first=msg.job
		x.m.reports+=1
		if s.phase in ["out","back"]:x.m.reports_on_road+=1
		if msg.job=="scout":x.m.scout_first+=1
		if msg.job=="post":x.m.guards_first+=1
		x.trace("Доклад %s, способ %s, задержка %d с."%[msg.source,msg.channel,s.t-msg.at],id)
	var same_place=not msg.active and not old.get("active",true) and old.get("p",Vector2.INF).distance_to(msg.p)<3 and msg.certainty>=2 and old.certainty>=2
	var warning=msg.urgent and not e.alarm and not same_place
	var improved=not old.is_empty() and old.certainty<2 and msg.certainty>=2
	if ((first and not same_place) or warning or improved) and (s.t-s.last_receipt.get(msg.gang,-500)>=9 or improved or (warning and not old.get("urgent",false) and s.t-s.last_receipt.get(msg.gang,-500)>3)):
		s.last_receipt[msg.gang]=s.t
		var words="%s · %s · %s · %s, %s"%( [msg.source,msg.channel,msg.title,msg.dir,["нет","неясно","вероятно","точно"][msg.certainty]] )
		x.log_note(words,"danger" if warning else ("good" if not msg.urgent else "hint"))
	if not warning:return
	e.seen=s.t
	e.warning=s.t
	e.first=msg.job
	e.alarm=true
	if x.m.first_alarm<0:x.m.first_alarm=s.t
	x.m.alerts+=1
	s.alert_id=id
	if msg.harmless:
		x.m["false"]+=1
		x.trace("Ложная тревога по шороху скребка.",id)
	var gang=msg.gang
	if s.phase in ["fight","hide"] or s.t-s.get("last_pause",-500)<10 or s.t-s.report_at.get(gang,-500)<48:
		return
	s.report_at[gang]=s.t
	s.last_pause=s.t
	if s.policy==1:
		if msg.p.distance_to(centre(x))>=27:
			x.hide(false)
		else:
			x.combat.form(x)
			x.combat.command(x,"shield",-1,0)
	elif s.policy==2:
		x.combat.form(x)
	else:
		x.halt("Предупреждение · "+msg.source,true)

func linked(x,u,c,channel):
	var distance=u.p.distance_to(c)
	return distance<=12 or (distance<91 if channel==0 else (distance<65 and x.land.clear(u.p,c) if channel==1 else distance<38))

func send_report(x,g,e,u,q,c):
	var s=x.s
	if s.phase=="recon" and u.id==1 and q>=2 and g.kind!=3 and s.field_note.is_empty():
		s.field_note={"at":s.t,"p":g.p,"title":x.wild.KIND[g.kind],"dir":bearing(g.p-x.mine())}
		if u.xp and not s.recon_back:x.recall_scout()
	var channel=u.channel if u.channel>=0 else s.call
	var distance=u.p.distance_to(c)
	var delay=0
	var channel_name="рядом"
	if distance>12:
		channel_name=x.CALLS[channel]
		var works=linked(x,u,c,channel)
		if not works:
			if u.alarm<s.t:
				u.alarm=s.t+80
				x.m.signals_lost+=1
				x.trace("%s вне связи, %s не дошёл."%[u.name,channel_name],g.id)
				if s.phase=="recon" and u.id==1 and q>=2 and g.kind!=3:x.recall_scout()
			return
		delay=[2,4,1][channel]
	var title="Шорох" if q==1 else x.wild.KIND[g.kind]
	var urgent=(s.sensitive if q==1 else g.kind!=3) and (not g.path.is_empty() or g.aggressive or u.p.distance_to(g.p)<20)
	var msg={"at":s.t,"due":s.t+delay,"id":g.id,"gang":g.gang,"opened":e.opened,"source":u.name,"job":u.job,
		"p":g.p if q>=2 else g.p.snapped(Vector2(15,15)),"certainty":q,"channel":channel_name,
		"title":title,"hp":g.hp if q>=2 else 0,"full":g.full if q>=2 else 0,"dir":bearing(g.p-c),"urgent":urgent,"active":g.aggressive or not g.path.is_empty(),"harmless":g.kind==3}
	if delay<=0:deliver(x,msg)
	else:s.pending.append(msg)

func observe(x):
	var s=x.s
	var c=centre(x)
	for i in range(s.pending.size()-1,-1,-1):
		if s.pending[i].due<=s.t:
			deliver(x,s.pending[i])
			s.pending.remove_at(i)
	s.seen_now.clear()
	s.linked_now.clear()
	for g in x.wild.packs:
		var e=s.ep.get(g.id,{})
		if g.hp<=0:
			if not e.is_empty():finish(x,e)
			continue
		var distance=c.distance_to(g.p)
		var d=INF
		var source=null
		var best=0
		var reliable=false
		var margin=INF
		for u in x.people:
			if not x.alive(u):continue
			var r=u.p.distance_to(g.p)
			if r>65:continue
			d=minf(d,r)
			var q=detect(x,u,g,r)
			if q<=0:continue
			var reachable=linked(x,u,c,s.call if u.channel<0 else u.channel)
			if q>=2:
				if not g.id in s.seen_now:s.seen_now.append(g.id)
				if reachable and not g.id in s.linked_now:s.linked_now.append(g.id)
				if u.job=="scout" and u.xp and x.flags.fallback and s.phase in ["work","rest","night"] and r<38. and g.kind!=3 and (not g.path.is_empty() or g.aggressive):
					rally(x,u,g,c)
			if (reachable and not reliable) or (reachable==reliable and (q>best or q==best and r<margin)):
				reliable=reachable
				source=u
				margin=r
				best=q
		var active=g.aggressive or not g.path.is_empty()
		if not e.is_empty() and not e.done:
			if not active:
				if e.idle_at<0:e.idle_at=s.t
			elif e.idle_at>=0:
				if s.t-e.idle_at>=90:
					# Knowing where an animal rested is not a fresh motion alert.
					if e.engaged or (e.contact and d>32):finish(x,e)
					else:
						e.warning=-1
						e.alarm=false
						e.seen=-1
						e.first=""
						e.known=-1
				e.idle_at=-1
			if e.alarm and s.t-e.get("known",s.t)>210 and (active or d>64):finish(x,e)
		if d>64:
			if not e.is_empty() and s.t-e.last>120:finish(x,e)
			continue
		if e.is_empty() or e.done:
			e=create_episode(g,s.t)
			s.ep[g.id]=e
			if not active:e.idle_at=s.t
		e.last=s.t
		meet(x,g,e,d)
		if distance<=18 and not e.crossed and g.kind!=3 and s.phase in ["work","night","rest"]:
			e.crossed=true
			x.m.cross+=1
			var lead=maxi(0,s.t-e.warning) if e.warning>=0 else 0
			x.m.buffers.append(lead)
			x.m.previews.append([g.id,s.t,lead,e.first])
			x.trace("Рабочий круг 18 м. От сигнала прошло %d с."%lead,g.id)
		if best<=0:continue
		var last=s.reports.get(g.id,{})
		if not last.is_empty() and s.t-last.at<6 and last.opened==e.opened and last.certainty>=best and ((last.urgent and e.alarm) or not active):
			continue
		if s.pending.any(func(p):return p.id==g.id) and source.p.distance_to(c)>12:continue
		send_report(x,g,e,source,best,c)
	if s.t%12==0:
		for trace in x.wild.tracks:
			if s.t-s.last_track.get(trace.id,-5000)<1800:continue
			for u in x.people:
				if not x.alive(u) or u.job not in ["post","go","back","scout"]:continue
				if u.p.distance_squared_to(trace.p)<(256 if u.xp else 64) and x.land.clear(u.p,trace.p):
					s.last_track[trace.id]=s.t
					x.m.marks+=1
					var words="%s · %s · след на %s, давность до %d мин."%[u.name,SIGNS[trace.kind],bearing(trace.dir),1+int((s.t-trace.at)/60)]
					var connected=linked(x,u,c,s.call if u.channel<0 else u.channel)
					if s.phase=="recon" and u.id==1 and not connected:
						s.field_track=words
					elif connected:
						x.log_note(words,"hint")
						s.signs.append({"at":s.t,"p":trace.p,"dir":trace.dir,"age":s.t-trace.at,"from":u.name})
					break

func rally(x,u,g,c):
	# A trained roaming scout reports and falls back along the surveyed path.
	# Nothing here examines the animal's destination or future route.
	if u.fallback>0 or u.p.distance_to(c)<23. or x.flags.world=="transit":return
	if g.heading.dot(g.p.direction_to(u.p))<-.18 and not g.aggressive:return
	var station=c
	var dist=u.p.distance_to(c)
	for peer in x.people:
		if not x.alive(peer) or peer.job!="post" or peer.p.distance_to(c)>26:continue
		if peer.p.distance_to(u.p)<dist:
			station=peer.p
			dist=peer.p.distance_to(u.p)
	var p=x.desired(u,station)
	var path=x.land.route(u.p,p)
	if path.is_empty():return
	u.path=path
	u.fallback=x.s.t+150
	u.watch_at=u.fallback
	x.m.rallies+=1
	x.trace("Дозорный "+u.name+" отходит под защиту своих к "+str(p.snapped(Vector2.ONE))+".",g.id)
