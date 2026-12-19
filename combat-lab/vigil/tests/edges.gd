extends "res://tests/verify.gd"
## Reproduce the first full-series failures, including coincident events.
func probe(id,plan,trace=false):
	var x=world(plan,1,{},id)
	var d=D.new()
	d.launch(x)
	var n=0
	while n<108 and x.s.t<76500 and x.s.result=="":
		n+=1
		x.run(79000-x.s.t)
		if x.s.result!="":break
		if not x.s.paused:break
		if trace and x.s.t>=29000:print("PAUSE ",x.s.t," ",x.s.stop," ",x.s.phase," ",x.s.left," ",x.s.saved.get("phase",""))
		d.respond(x)
		if trace and id==5790 and x.s.t==61907:
			for step in 480:
				x.run(1)
				if x.s.paused:break
				if step in [0,20,60,90,120,190,300,355,399,420,460,465,470,475,476,477,478,479]:
					var u=x.people[2]
					var b=x.people[5]
					print("BACK ",x.s.t," ",u.p," ",u.path.slice(0,1)," ⇔ ",b.p," ",b.path.slice(0,1)," ",u.wound," ",b.wound)
	print("RESULT ",id," ",x.s.t," ",x.s.result," g ",x.m.delivered," auto ",x.m.auto)
	return x

func corner():
	var x=world(1,1,{"world":"none"})
	var point=Vector2(88.75,356.25)
	x.s.phase="back"
	x.s.goods=51955
	var pair=[x.people[2],x.people[5]]
	for j in 2:
		var u=pair[j]
		u.wound=true
		u.hp=[8,59][j]
		u.tired=93000
		u.job="back"
		u.p=[Vector2(88.9181,355.5863),Vector2(88.86138,356.477)][j]
		u.path=[point,Vector2(91.25,366.25)]
	x.position_actors()
	for t in 9:
		for u in pair:x.daily(u,1)
		x.separate(pair)
		x.position_actors()
	check(pair.all(func(u):return not u.path.has(point)),"both slow walkers pass a shared 45 cm turn")
	var a=world(0,1,{"world":"none"})
	a.order("go")
	advance(a)
	a.s.left=1
	a.s.paused=false
	a.halt("Предупреждение · Мира",true)
	a.calendar(1)
	check(a.s.deferred=="Смена окончена" and a.s.stop.begins_with("Предупреждение"),"urgent signal comes first")
	a.order("fight")
	advance(a)
	a.order("resume")
	advance(a,2)
	check(a.s.paused and a.s.stop=="Смена окончена" and a.s.deferred=="","work end is delivered once on stand-down")

func _initialize():
	corner()
	var trace="trace" in OS.get_cmdline_user_args()
	var a=probe(4999,0,trace)
	check(a.m.breaks==3600 and a.m.slept==28800 and a.s.result=="Груз доставлен","4999 work end survives simultaneous alarm")
	var b=probe(5790,1,trace)
	check(b.s.t<70000 and b.s.result=="Груз доставлен","5790 wounded pair gets through the bottleneck")
	print("CHECKS=",checks," FAILURES=",bad.size()," ",bad)
	quit(1 if not bad.is_empty() else 0)
