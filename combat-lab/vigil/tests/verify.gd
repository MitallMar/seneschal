extends SceneTree
const X=preload("res://expedition.gd")
const L=preload("res://land.gd")
const D=preload("res://tests/driver.gd")
var land=L.new()
var checks=0
var bad=[]
var folder=""
var examined=0
var invalid=0
var jumps=0

func check(ok,msg):
	checks+=1
	if ok:print("OK ",msg)
	else:
		print("FAIL ",msg)
		bad.append(msg)

func world(plan=2,site=1,flags={},code=3417):
	return X.new(code,site,plan,flags,land)

func advance(x,secs=99999):
	x.s.paused=false
	x.run(secs)

func walk(x):
	var prev=[]
	for u in x.people+x.wild.packs:prev.append(u.p)
	var limit=3400
	x.s.paused=false
	while not x.s.paused and x.s.t<limit:
		x.run(1)
		var cursor=0
		for u in x.people+x.wild.packs:
			var p=prev[cursor]
			if u.p!=p:
				examined+=1
				if u.p.distance_to(p)>3.72:jumps+=1
				if not land.open(u.p,L.BODY-.002) or u.body.distance_to(land.point(u.p))>.002:invalid+=1
			prev[cursor]=u.p
			cursor+=1

func terrain():
	var p=Vector2(133.75,323.75)
	var q=Vector2(153.75,323.75)
	var near=Vector2(133.75,306.25)
	check(land.open(p) and land.open(q) and land.open(near),"three real supports")
	check(not land.clear(p,q) and land.clear(p,near),"pillar occludes head-height ray")
	var path=land.route(p,q)
	check(path.size()>1 and path.back()==q,"walk around pillar")
	var x=world()
	var u=x.people[1]
	var g=x.wild.packs[0]
	x.s.centre=p
	x.s.phase="hold"
	u.p=p
	u.job="fight"
	g.p=q
	g.state="переход"
	check(x.watch.detect(x,u,g,p.distance_to(q))==0,"rock blocks observer")
	x.people[2].p=q+Vector2.RIGHT
	x.position_actors()
	x.watch.observe(x)
	check(g.id in x.s.seen_now,"second observer sees across the other side")
	var hp=g.hp
	check(not x.order("pin",-1,Vector2.ZERO,g.id) and g.hp==hp and u.power==100,"no arrow through real wall even after ally report")
	g.p=near
	x.position_actors()
	x.watch.observe(x)
	check(x.watch.detect(x,u,g,p.distance_to(near))>=2,"open sight control")
	check(x.order("pin",-1,Vector2.ZERO,g.id) and g.hp==hp,"no frozen-time damage on command")
	g.stun=x.s.t+5
	advance(x,1)
	check(g.hp==hp-30,"arrow through free air")
	check(land.point(p).y!=land.point(q).y,"height varies on physical terrain")
	var h=world()
	var observer=h.people[5]
	observer.p=p
	check(not h.watch.linked(h,observer,q,1) and h.watch.linked(h,observer,q,0),"flag blocked, whistle reaches")

func passage():
	var one=world()
	var fast=world()
	for x in [one,fast]:x.order("go")
	walk(one)
	advance(fast)
	check(one.snapshot()==fast.snapshot() and one.s.stop=="У жилы","time warp and normal approach agree")
	check(one.s.active==4 and one.people[5].p.distance_to(L.POSTS[1][0])<.75 and one.people[4].p.distance_to(L.POSTS[1][1])<.75,"four working, two physically on posts")
	var same=one.snapshot()
	one.run(777)
	check(one.snapshot()==same,"pause freezes clocks, paths and reactions")
	walk(one)
	advance(fast)
	check(one.snapshot()==fast.snapshot(),"identical state at first meaningful report")
	check(one.s.stop.begins_with("Предупреждение") and one.s.reports[one.s.alert_id].source=="Лея","northwest watcher warns")
	var t=one.s.t
	var r=one.recent_signal()
	check(r.channel=="Свисток" and t-r.at==2 and r.certainty==3,"source, confidence and signal delay")
	var path=folder.path_join("vigil-test.dat")
	var replay=world(0,0,{"world":"none"})
	check(one.save_to(path) and replay.load_from(path) and one.snapshot()==replay.snapshot(),"load on a received warning, including every individual")
	for x in [one,fast,replay]:
		x.order("hide")
		if x==one:walk(x)
		else:advance(x)
	check(one.snapshot()==fast.snapshot() and one.snapshot()==replay.snapshot(),"avoidance and tracks repeat after save")
	check(one.s.stop=="Снова тихо" and one.m.battles==0 and not one.s.lamp,"let three hunters through")
	one.order("resume")
	advance(one,120)
	check(one.s.phase=="work" and one.s.active==4 and one.s.lamp and one.s.left<28800,"resume previous time and light")
	var six=world(0)
	six.order("go")
	walk(six)
	walk(six)
	var reverse=world(2,1,{"reverse":true})
	reverse.order("go")
	advance(reverse)
	advance(reverse)
	print("ALARMS ",t," ",six.s.t," ",reverse.s.t)
	check(six.s.t>t+15 and reverse.s.t>t+12,"facing and watch win time on same seed")
	check(six.s.stop.begins_with("Предупреждение"),"workers still see imminent danger")
	var posed=six.people.map(func(a):return a.p)
	six.order("fight")
	six.order("shield")
	walk(six)
	check(six.m.skirmishes>0 and six.m.flanks>0,"individual attack and flank")
	check(six.people.any(func(a):return a.p.distance_to(posed[a.id])>1.),"fighters moved in the hall")
	var real=world()
	real.order("go")
	advance(real)
	advance(real)
	real.order("fight")
	var before=real.people[0].p
	advance(real,6)
	check(real.people[0].p.distance_to(before)>2 and real.people[0].p.distance_to(real.people[5].p)<before.distance_to(real.people[5].p),"support reaches towards distant guard on foot")
	check(real.save_to(path) and replay.load_from(path),"save mid-fight")
	real.run(500)
	replay.run(500)
	check(real.snapshot()==replay.snapshot(),"same attack, wounds and report count after reload")
	print("Examined ",examined," actor moves. Unsupported ",invalid," jumps ",jumps)
	check(examined>400 and invalid==0 and jumps==0,"floor height and movement bound during chase, avoidance and fight")

func signals():
	var x=world(0,0)
	var u=x.people[0]
	var g=x.wild.packs[7]
	u.p=L.SITES[0]
	x.s.phase="work"
	x.s.centre=u.p
	u.job="post"
	u.face=Vector2.DOWN
	g.p=u.p+Vector2(0,-12.)
	g.path=[g.p+Vector2.RIGHT]
	x.s.t=100
	var e=x.watch.create_episode(g,x.s.t)
	x.s.ep[g.id]=e
	var q=x.watch.detect(x,u,g,12.)
	check(q==1,"scrape behind watcher is sound only")
	x.s.paused=false
	x.watch.send_report(x,g,e,u,q,u.p)
	check(not x.s.paused and x.m.reports==1,"uncertain report without default pause")
	x.s.sensitive=true
	x.watch.send_report(x,g,e,u,q,u.p)
	check(x.s.paused and x.m["false"]==1,"sensitive watch stops at false alarm")
	x.s.paused=false
	x.watch.send_report(x,g,e,u,q,u.p)
	check(not x.s.paused and x.m.auto==1,"no duplicate alarm")
	x.watch.finish(x,e)
	x.s.t+=320
	e=x.watch.create_episode(g,x.s.t)
	x.s.ep[g.id]=e
	x.watch.send_report(x,g,e,u,q,u.p)
	check(x.m.auto==2,"return is a distinct contact")
	var y=world(2,1,{"world":"none"})
	y.order("go")
	advance(y)
	var guard=y.people[5]
	var f=y.posts()[5]
	y.order("shift")
	check(guard.job=="work" and y.m.rotations==1,"post relief")
	y.order("post",2,f.p,f.face)
	y.order("call",2)
	advance(y,60)
	check(y.people[2].job=="post" and y.people[2].p.distance_to(f.p)<1 and y.people[2].channel==0,"direct post with personal channel")
	y.order("recall",2)
	check(not y.posts().has(2) and y.people[2].job=="work","recall to pick")
	y.order("stop")
	y.s.paused=true
	y.order("move",0,L.POSTS[1][0])
	y.order("move",0,L.POSTS[1][2],0,true)
	var queue=y.people[0].path.duplicate()
	y.run(180)
	check(queue.size()>1 and queue==y.people[0].path,"pause holds individual waypoints")
	y.order("stop",0)
	check(y.people[0].path.is_empty(),"cancel queue")

func rescue():
	var x=world(2,1,{"world":"none"})
	x.order("go")
	advance(x)
	advance(x,1200)
	var p=x.people[1]
	p.hp=0
	p.job="down"
	p.bleed=x.s.t+300
	p.wound=true
	x.order("aid")
	x.order("shift")
	x.run(90)
	check(x.m.aid==1 and p.hp>0 and x.s.kits==3,"bandage completes during relief")
	var q=x.people[4]
	q.hp=0
	q.job="down"
	q.bleed=x.s.t+300
	q.wound=true
	var from=q.p
	x.order("back")
	x.run(1)
	check(q.p.distance_to(from)<=1.6,"no teleport at extraction")
	x.run(2000)
	check(x.m.delivered>0 and x.m.lost==0 and q.p.distance_to(L.HOME)<10,"carrier brings casualty back to entrance")
	var y=world(0,0,{},3756)
	D.new().execute(y)
	check(y.m.delivered>60000 and y.m.encounters==0 and y.m.slept==28800 and y.m.breaks==3600,"quiet day, break, night and delivery with wildlife")

func _initialize():
	folder=OS.get_cmdline_user_args()[0]
	terrain()
	passage()
	signals()
	rescue()
	print("CHECKS=",checks," FAILURES=",bad.size()," ",bad)
	quit(1 if not bad.is_empty() else 0)
