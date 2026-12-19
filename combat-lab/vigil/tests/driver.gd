extends RefCounted
## Scripted captain. Decisions use the same visible pause reason, roster and
## report locations as the UI. No read of pack positions or future events.
var schedule=[]
var hands_off=false
var day=true
var first=true
var stalled=false
var notes=[]
var trace_path=[]
var first_message=""
var reference=0
var warning=-1
var response_mode="normal"

func launch(x,full=true):
	day=full
	hands_off=x.flags.world=="transit"
	schedule=["rest","night","back"] if full else ["back"]
	x.order("go")
	x.s.paused=false

func respond(x):
	var s=x.s
	if not s.paused or s.result!="":return
	var what=s.stop
	notes.append([s.t,s.phase,what,s.goods,x.m.harm])
	if what.begins_with("Предупреждение") or what=="Ближняя угроза":
		if first:
			first=false
			first_message=s.feed[-1][2]
			warning=s.t
		if not hands_off:
			var r=s.reports.get(s.alert_id,{})
			var far=not r.is_empty() and r.p.distance_to(x.watch.centre(x))>=27
			if what!="Ближняя угроза" and ((far and response_mode=="normal") or response_mode=="hide"):
				x.order("hide")
			else:
				x.order("fight")
				x.order("shield")
	elif what=="У жилы":pass
	elif what=="Конец разведки":
		if response_mode=="switch" and not s.brief.is_empty() and not s.brief.sighting.is_empty() and s.site!=0:
			x.order("site",-1,Vector2.ZERO,0)
		else:x.order("go")
	elif what in ["Снова тихо","После боя","Перевязка окончена"]:x.order("resume")
	elif what=="Нужна перевязка":
		if response_mode=="withdraw" and (s.kits<=1 or x.people.filter(func(u):return u.wound).size()>=3):x.order("back")
		else:x.order("aid")
	elif what=="Угроза остаётся":x.order("fight")
	elif what=="Бой затянулся":x.order("back")
	elif what=="Потеря":pass
	elif not schedule.is_empty():x.order(schedule.pop_front())
	else:x.order("back")
	s.paused=false

func execute(x,full=true):
	launch(x,full)
	for event in 150:
		if hands_off and reference==0:
			x.run(28800-x.s.t)
			if not x.s.paused:
				reference=hash(var_to_bytes([x.wild.causes,x.wild.packs,x.wild.tracks]))
				x.run(105000)
		else:x.run(105000)
		if x.s.result!="":return
		if not x.s.paused:break
		respond(x)
	stalled=true
