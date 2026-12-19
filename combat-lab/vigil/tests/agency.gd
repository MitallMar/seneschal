extends "res://tests/verify.gd"
## Short interventions on the same relief and with the ordinary command API.
func close_action():
	var x=world()
	x.order("go")
	advance(x)
	advance(x)
	var id=x.s.alert_id
	check(x.known(x.find_pack(id)),"delivered and currently seen during alarm")
	var t=x.s.t
	var goods=x.s.goods
	check(x.order("attack",5,Vector2.ZERO,id) and x.s.phase=="fight" and x.s.saved.phase=="work","direct attack breaks work and enters real-time fight")
	check(x.s.paused and x.people[5].target==id and x.people[4].job=="post","personal target leaves other guard on duty")
	x.order("fight")
	x.order("shield")
	var starting=x.people[0].p
	x.s.paused=false
	var closest=INF
	var options=[]
	for i in 115:
		if x.s.paused:break
		x.run(1)
		for g in x.wild.packs:
			if not x.known(g):continue
			for u in x.people:
				closest=minf(closest,u.p.distance_to(g.p))
		var available=x.wild.packs.filter(func(g):return x.combat.clear_shot(x,x.people[1],g) and x.combat.clear_shot(x,x.people[2],g))
		if available.size()>0:options.append([x.s.t-t,available[0].id,available[0].hp])
	print("CROSS ",x.s.t-t," shot windows ",options.slice(0,6)," gap ",closest," hero distance ",starting.distance_to(x.people[0].p))
	check(not options.is_empty() and x.m.battles>0 and closest<22 and starting.distance_to(x.people[0].p)>5 and x.m.arrows>0,"support meets the pack within trained sentry range")
	var melee=world(0)
	melee.order("go")
	advance(melee)
	advance(melee)
	melee.order("fight")
	melee.s.paused=false
	var gap=INF
	var attacks=0
	for tick in 96:
		if melee.s.paused:break
		melee.run(1)
		for animal in melee.wild.packs:
			if animal.bite>=0:attacks+=1
			for member in melee.people:gap=minf(gap,animal.p.distance_to(member.p))
	print("CLOSEST ",gap," windups ",attacks)
	check(gap<=2.75 and attacks>0 and melee.m.harm>0,"melee reaches bite range without posts")
	check(x.s.paused and x.s.stop=="После боя" and x.s.goods==goods,"fight stops on the original floor with the same cargo")
	x.order("resume")
	advance(x,120)
	check(x.s.phase=="work" and x.s.active==4 and x.s.goods>goods,"continued pick work produces physical cargo")
	var y=world()
	y.order("go")
	advance(y)
	advance(y)
	y.order("fight")
	y.order("shield")
	advance(y,options[0][0] if not options.is_empty() else 16)
	var g=y.find_pack(options[0][1] if not options.is_empty() else 0)
	y.halt("Контроль")
	var hp=g.hp
	check(y.order("magic",-1,Vector2.ZERO,g.id) and g.hp==hp,"spell queued on pause with no free damage")
	var clone=world()
	var path=folder.path_join("skill-case.dat")
	check(y.save_to(path) and clone.load_from(path),"save the pending spell")
	advance(y,5)
	advance(clone,5)
	check(y.snapshot()==clone.snapshot() and y.s.magic_until>y.s.t and y.people[2].skill>y.s.t,"one cast after replay")
	var caster=clone.people[2]
	var before=clone.s.magic
	var spent=caster.power
	check(not clone.order("magic",-1,Vector2.ZERO,g.id) and caster.power==spent and clone.s.magic==before,"no repeated cast before recovery")

func interruption():
	var x=world()
	var u=x.people[1]
	var g=x.wild.packs[0]
	var p=Vector2(133.75,323.75)
	var clear_p=Vector2(133.75,315.25)
	var blocked=Vector2(153.75,323.75)
	u.p=p
	g.p=clear_p
	x.s.phase="hold"
	x.s.centre=p
	x.position_actors()
	x.watch.observe(x)
	check(x.order("pin",-1,Vector2.ZERO,g.id),"aim before target crosses corner")
	var hp=g.hp
	g.p=blocked
	x.s.t+=2
	x.combat.release_shot(x,u)
	check(g.hp==hp and u.skill==0 and u.power==100 and x.m.cancelled_shots==1,"obstruction at release cancels shot")
	var y=world()
	var scout=y.people[1]
	var enemy=y.wild.packs[0]
	scout.p=p
	scout.job="post"
	scout.face=Vector2.UP
	scout.channel=1
	y.s.phase="work"
	y.s.centre=blocked
	enemy.p=clear_p
	y.position_actors()
	y.watch.observe(y)
	check(enemy.id in y.s.seen_now and not y.known(enemy) and not y.s.reports.has(enemy.id),"observer sees but blocked flag does not reveal the enemy")
	scout.channel=0
	y.watch.observe(y)
	check(not y.known(enemy) and y.s.pending.size()==1,"whistle delivery is not instant")
	y.s.t+=2
	y.watch.observe(y)
	check(y.known(enemy) and y.s.reports[enemy.id].source==scout.name,"whistle restores the report")
	scout.channel=1
	y.watch.observe(y)
	check(not y.known(enemy) and y.s.reports.has(enemy.id),"old report does not disclose movement out of contact")

func wounds():
	var x=world(2,1,{"world":"none"})
	x.order("go")
	advance(x)
	advance(x,27000)
	x.order("stop")
	x.halt("После боя")
	var target=x.people[3]
	target.hp=28
	target.wound=true
	var start=x.capacity()
	check(x.order("aid",1) and x.people[1].aid==3,"bandage walking wounded with selected helper")
	advance(x)
	check(x.s.stop=="Перевязка окончена" and target.wound and target.dressed and target.hp>40 and x.s.kits==3 and x.capacity()>start,"bandage helps without erasing wound")
	check(not x.order("aid"),"no repeat dressing for unlimited health")
	var heavy=x.snapshot()
	var y=world()
	y.restore(heavy)
	var amount=x.s.goods
	check(y.order("drop") and y.s.goods==amount-12000 and y.m.dropped==12000,"leave 12 kg or less")
	x.order("back")
	y.order("back")
	advance(x)
	advance(y)
	check(x.s.t>y.s.t and x.m.delivered>y.m.delivered and x.m.delivered<=x.m.dug,"lighter return is faster and carries less")
	var z=world(2,1,{"world":"none"})
	z.order("go")
	advance(z)
	var fallen=z.people[4]
	fallen.hp=0
	fallen.wound=true
	fallen.bleed=z.s.t+300
	fallen.job="down"
	var picked_up=z.s.goods
	z.order("back")
	z.order("back")
	check(z.people.filter(func(a):return a.carry==fallen.id).size()==1,"one carrier after repeated evacuation order")
	var peak=0.
	z.s.paused=false
	for i in 800:
		var old=fallen.p
		z.run(1)
		peak=maxf(peak,old.distance_to(fallen.p))
		if z.s.paused:break
	print("CARRY peak ",peak," result ",z.s.result," lost ",z.m.lost," g ",z.m.delivered," at ",fallen.p)
	check(peak<=1.5 and z.s.result=="Груз доставлен" and z.m.delivered==picked_up and fallen.p.distance_to(L.HOME)<=8 and z.m.lost==0,"wounded actor moves with carrier")

func time_and_world():
	var x=world(2,1,{"world":"none"})
	x.order("go")
	advance(x)
	var y=world()
	y.restore(x.snapshot())
	y.s.paused=false
	x.s.paused=false
	var target=x.s.swap_at+180
	while x.now()<target:x.run(1)
	while y.now()<target:y.run(mini(317,target-y.now()))
	check(x.snapshot()==y.snapshot() and x.m.rotations==1,"single seconds and large updates agree across relief")
	var a=world(2,1,{"world":"none"})
	a.order("go")
	advance(a)
	a.s.paused=false
	a.run(21000,true,true)
	check(a.s.t==a.s.swap_at-7200 and a.travelling() and a.m.rotations==1,"acceleration stops when relief starts walking")
	var b=world()
	b.order("go")
	advance(b)
	advance(b,555)
	var before=b.snapshot()
	b.order("recall",5)
	check(b.wild.packs==before.pack and b.wild.external==before.external and b.s.t==before.state.t,"recall never creates or repositions a pack")
	var c=world(2,2,{"scout_first":true})
	c.order("go")
	advance(c)
	check(c.s.stop=="Конец разведки" and c.s.brief.get("sighting",{}).size()>0 and c.people[1].p.distance_to(L.HOME)<5. and c.m.dug==0,"scout reports on physical return")
	check(c.people[0].p.distance_to(L.HOME)<5. and c.m.recon_reports==1,"main body waits until report")
	var d=world(2,1,{"world":"none","route":1})
	d.order("go")
	check(d.people[0].path.has(L.LOW[1]),"southern path includes alternate hall")
	advance(d)
	check(d.s.t>200 and d.s.active==4,"southern route arrives at same work site")

func _initialize():
	folder=OS.get_cmdline_user_args()[0]
	close_action()
	interruption()
	wounds()
	time_and_world()
	print("CHECKS=",checks," FAILURES=",bad.size()," ",bad)
	quit(1 if not bad.is_empty() else 0)
