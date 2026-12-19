extends SceneTree
const X=preload("res://expedition.gd")
const Driver=preload("res://tests/driver.gd")
var land=X.L.new()
var checks=0
var failures=0

func check(ok,label):
	checks+=1
	if not ok:
		failures+=1
		print("FAIL ",label)
	else:print("OK ",label)

func game(plan=2,site=1,flags={},seed_value=3417):
	return X.new(seed_value,site,plan,flags,land)

func checkpoint():
	var x=game()
	var y=game()
	for w in [x,y]:
		w.order("go")
		w.s.paused=false
	# Same points in game time with different render and command batches.
	for i in 2000:x.run(1)
	y.run(2000)
	check(x.snapshot()==y.snapshot(),"1 vs 2000 · work and posts")
	var path=OS.get_cmdline_user_args()[0]+"/check.save"
	check(x.save_to(path),"save work")
	var z=game(0,0,{"world":"none"})
	check(z.load_from(path) and z.snapshot()==x.snapshot(),"restore work on different world")
	x.run(20000)
	z.run(3600)
	while not y.s.paused and y.s.t<3600:y.run(1)
	check(x.s.paused and x.s.stop.begins_with("Предупреждение") and x.m.auto==1,"first meaningful change stops")
	check(x.snapshot()==y.snapshot() and x.snapshot()==z.snapshot(),"same alert and no skipped approach")
	var copy=x.snapshot()
	x.run(9999)
	check(copy==x.snapshot(),"pause freezes time and AI")
	check(x.save_to(path) and z.load_from(path),"save on warning")
	for w in [x,z]:
		w.order("hide")
		w.s.paused=false
		w.run(600)
	check(x.snapshot()==z.snapshot() and z.m.alerts==1 and z.m.battles==0 and z.s.stop=="Снова тихо","resume once, no duplicate alarm, passage")
	for w in [x,z]:
		w.order("resume")
		w.s.paused=false
		w.run(600)
	check(x.snapshot()==z.snapshot() and x.s.active==4,"resume same posts")
	var original=game(0)
	original.order("go")
	original.s.paused=false
	original.run(6000)
	original.order("fight")
	original.order("shield")
	original.s.paused=false
	original.run(4)
	check(original.save_to(path) and z.load_from(path),"save during first fight")
	original.run(250)
	z.run(250)
	check(original.snapshot()==z.snapshot(),"replay same lunge and effects")
	check(not x.restore({"state":{"format":-2}}),"reject incompatible snapshot")

func channels():
	var x=game()
	x.s.phase="work"
	x.s.centre=x.mine()
	var u=x.people[5]
	u.p=Vector2(222,115)
	u.job="post"
	u.face=Vector2.UP
	var g=x.wild.packs[0]
	g.p=Vector2(222,70)
	g.state="переход"
	check(x.watch.detect(x,u,g,45)>=2,"watch sector")
	u.face=Vector2.DOWN
	check(x.watch.detect(x,u,g,45)==0,"rear blind spot")
	u.face=Vector2.UP
	u.tired=100000
	check(x.watch.detect(x,u,g,45)==0,"fatigue limits sight")
	u.tired=0
	u.xp=false
	g.p=Vector2(222,64)
	check(x.watch.detect(x,u,g,51)==0,"less training")
	u.xp=true
	u.p=Vector2(192,115)
	g.p=Vector2(192,70)
	check(x.watch.detect(x,u,g,45)==0,"rock blocks view")
	u.job="work"
	g.p=Vector2(192,110)
	check(x.watch.detect(x,u,g,5)>0,"obvious at pick")
	g.p=Vector2(192,69)
	u.p=Vector2(192,60)
	var e=x.watch.create_episode(g,0)
	x.s.ep[g.id]=e
	x.s.t=1
	x.s.call=1
	x.watch.send_report(x,g,e,u,3,Vector2(192,116))
	check(x.s.pending.is_empty() and x.m.signals_lost==1,"flag behind rock fails")
	x.s.call=0
	x.watch.send_report(x,g,e,u,3,Vector2(192,116))
	check(x.s.pending.size()==1 and x.s.pending[0].due==3,"whistle relays after delay")
	var y=game()
	var a=y.wild.packs[3]
	a.p=Vector2(88,121)
	a.path=[Vector2(89,122)]
	y.s.t=10
	var ep=y.watch.create_episode(a,10)
	y.s.ep[a.id]=ep
	y.s.paused=false
	y.watch.send_report(y,a,ep,y.people[0],1,y.people[0].p)
	check(not y.s.paused and y.m.alerts==0 and y.m.reports==1,"uncertain sound, report only")
	y.s.sensitive=true
	y.watch.send_report(y,a,ep,y.people[0],1,y.people[0].p)
	check(y.s.paused and y.m["false"]==1,"sensitive watch false alarm")
	y.s.paused=false
	y.watch.send_report(y,a,ep,y.people[0],1,y.people[0].p)
	check(y.m.auto==1 and not y.s.paused,"same signal debounced")
	y.watch.finish(y,ep)
	y.s.t+=300
	var repeat=y.watch.create_episode(a,y.s.t)
	y.s.ep[a.id]=repeat
	y.watch.send_report(y,a,repeat,y.people[0],1,y.people[0].p)
	check(y.m.auto==2,"return after separation can alert again")

func stimuli():
	for kind in ["noise","lamp","blood","magic","track","none"]:
		var x=game()
		var s=x.s
		s.t=10
		s.phase="work"
		s.centre=x.mine()
		s.lamp=false
		var g=x.wild.packs[2 if kind=="noise" else 0]
		g.p=Vector2(222,100)
		match kind:
			"noise":s.noise=6
			"lamp":s.lamp=true
			"blood":
				s.blood=x.mine()
				s.blood_until=30
			"magic":
				s.magic=x.mine()
				s.magic_until=30
			"track":s.foot=[[9,Vector2(222,97)]]
		x.combat.perceive(x,g,s.centre)
		if kind=="noise":
			check(not g.aggressive,"listener waits for repetition")
			for i in 2:
				s.t+=1
				x.combat.perceive(x,g,s.centre)
		check(g.aggressive==(kind!="none"),kind+" cause "+g.current_cue)
		if kind=="track":
			var place=g.memory
			s.t+=60
			x.combat.beast(x,g,s.centre)
			check(g.memory==place and not g.aggressive and g.state=="назад","last evidence expires")
	var x=game()
	var g=x.wild.packs[0]
	g.p=Vector2(222,110)
	g.hp=65
	x.combat.hurt(x,g,2,x.people[0])
	check(g.state=="отход" and g.goal==g.home and not g.aggressive,"retreat to den")
	var p=g.p
	x.order("recall",5)
	check(g.p==p and x.wild.packs.size()==6,"removing a watch cannot spawn")
	var v=x.wild.packs[1]
	var at=v.p
	x.wild.changes(86400)
	check(v.p==at and v.vacant and v.goal==v.home and not v.path.is_empty(),"displacement is a journey")

func assignments():
	var x=game(2,1,{"world":"none"})
	x.order("go")
	x.s.paused=false
	x.run(1000)
	check(x.s.active==4 and x.people[5].job=="post" and x.people[4].job=="post","two posts")
	x.order("shift")
	check(x.people[5].job=="work" and x.m.rotations==1,"relieve first pair")
	x.order("post",2,Vector2(219,120),Vector2.RIGHT)
	x.order("call",2)
	x.run(60)
	check(x.people[2].p==Vector2(219,120) and x.people[2].face==Vector2.RIGHT and x.people[2].channel==0,"individual sector and channel")
	x.order("recall",2)
	x.run(60)
	check(x.people[2].job=="work" and not x.posts().has(2),"recall")
	x.order("night")
	x.run(30000)
	check(x.s.paused and x.s.stop=="Ночлег окончен" and x.m.slept==28800 and x.m.rotations>=4,"night boundary and relief")
	x.order("rest")
	x.s.paused=false
	x.run(5000)
	check(x.m.breaks==3600 and x.s.paused,"rest exactly an hour")
	var goods=x.s.goods
	x.order("drop")
	check(x.m.dropped>0 and x.s.goods+x.m.dropped==goods,"load conservation")
	var y=game(0,0,{"world":"none"})
	var guide=Driver.new()
	guide.execute(y)
	check(y.m.delivered==y.m.dug and y.m.work_time==28800 and y.m.battles==0 and y.m.alerts==0,"full quiet day")
	check(y.m.delivered>60000 and y.s.result=="Груз доставлен","load reaches gate")

func regress():
	# A stationary animal is not a new threat every time the patrol returns.
	var x=game(0,2,{"world":"fixed"})
	x.s.centre=x.mine()
	x.s.phase="work"
	var g=x.wild.packs[0]
	var u=x.people[4]
	u.p=Vector2(384,166)
	var e=x.watch.create_episode(g,100)
	x.s.ep[g.id]=e
	x.s.t=100
	x.watch.send_report(x,g,e,u,3,u.p)
	check(x.m.alerts==1,"first close nest warning")
	x.watch.finish(x,e)
	x.s.t+=320
	e=x.watch.create_episode(g,x.s.t)
	x.s.ep[g.id]=e
	x.watch.send_report(x,g,e,u,3,u.p)
	check(x.m.alerts==1,"stationary nest is remembered")
	g.aggressive=true
	x.watch.send_report(x,g,e,u,3,u.p)
	check(x.m.alerts==2,"movement at known nest matters")
	var a=game(2,1,{"world":"none"})
	a.order("go")
	a.s.paused=false
	a.run(700)
	a.order("back")
	var v=a.people[4]
	v.hp=0
	v.bleed=a.s.t+300
	v.job="down"
	v.path.clear()
	a.order("aid")
	a.run(1500)
	check(a.s.result=="Груз доставлен" and v.hp>0 and a.s.kits==3,"aid on return resumes both paths")
	var b=game(2,1,{"world":"none"})
	b.order("go")
	b.s.paused=false
	b.run(800)
	var w=b.people[5]
	w.hp=0
	w.bleed=b.s.t+300
	w.job="down"
	b.order("aid")
	b.order("shift")
	b.run(70)
	check(b.s.kits==3 and w.hp>0 and b.s.active==4,"relief preserves ongoing first aid")
	var z=game(2,1,{"scout_first":true})
	z.order("go")
	z.s.paused=false
	z.run(2500)
	check(z.s.stop=="Конец разведки" and z.people[1].p.distance_to(X.L.HOME)<7 and z.s.t>260,"scout reports on actual return")
	var d=game(2)
	d.order("go")
	d.s.paused=false
	d.run(10000)
	d.order("move",0,Vector2(217,150))
	d.order("move",0,Vector2(221,162),0,true)
	var path=d.people[0].path.duplicate()
	d.run(10000)
	check(path.size()>=2 and d.people[0].path==path,"pause keeps manual queue")
	d.order("stop",0)
	check(d.people[0].path.is_empty() and d.people[5].job=="post","stop only selected")
	var pth=OS.get_cmdline_user_args()[0]+"/control.save"
	check(d.save_to(pth) and a.load_from(pth) and a.snapshot()==d.snapshot(),"multi-context control reload")

func _initialize():
	checkpoint()
	channels()
	stimuli()
	assignments()
	regress()
	print("CHECKS=",checks," FAILURES=",failures)
	quit(1 if failures>0 else 0)
