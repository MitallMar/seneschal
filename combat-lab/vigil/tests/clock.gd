extends "res://tests/verify.gd"
## Same expedition, first at one second per instruction, then fast, then
## serializing and re-opening at every automatically detected event.
func journey(x,granular,reopen):
	var d=D.new()
	d.launch(x)
	var stops=[]
	for index in 100:
		var limit=x.s.t+90000
		while not x.s.paused and x.now()<limit:
			x.run(1 if granular else 3600,true,true)
		if x.s.result!="":break
		if not x.s.paused:
			check(false,"reached expected decision")
			return stops
		var clock=x.s.t
		var count=x.m.auto
		if reopen:
			var file=folder.path_join("every-stop.dat")
			if not x.save_to(file) or not x.load_from(file):
				check(false,"read after stop")
				break
		stops.append([clock,x.s.phase,x.s.stop,x.s.goods,count,hash(var_to_bytes(x.snapshot()))])
		d.respond(x)
	return stops

func _initialize():
	folder=OS.get_cmdline_user_args()[0]
	var one=world()
	var fast=world()
	var loaded=world()
	var normal=journey(one,true,false)
	var accelerated=journey(fast,false,false)
	var replay=journey(loaded,false,true)
	print("CLOCK stops ",normal.size()," end ",one.s.t," g ",one.m.delivered," contacts ",one.m.meet," rests ",one.m.breaks," sleep ",one.m.slept," shifts ",one.m.rotations)
	check(one.s.result=="Груз доставлен" and one.m.dug>=one.m.delivered and one.m.delivered>0,"full day to delivery")
	check(one.m.slept==28800 and one.m.breaks==3600 and one.m.rotations>=5,"work, relief, rest and night counted")
	check(one.m.auto==normal.size() and one.m.aid>0,"every automatic stop including first aid")
	check(normal==accelerated,"same full state digest at each decision, normal versus fast")
	check(one.snapshot()==fast.snapshot(),"identical state at the entrance after acceleration")
	check(replay==normal and loaded.snapshot()==one.snapshot(),"every pause saved and reloaded no duplicate")
	var pending=world()
	pending.order("go")
	advance(pending)
	advance(pending,2264-pending.now())
	check(pending.s.pending.size()>0 and not pending.s.paused,"first whistle in flight")
	var recipient=world()
	var file=folder.path_join("whistle.dat")
	check(pending.save_to(file) and recipient.load_from(file),"serialize before delivery")
	advance(recipient,20)
	advance(pending,20)
	check(recipient.s.t==2266 and recipient.m.auto==2 and recipient.snapshot()==pending.snapshot(),"restored whistle delivered once")
	var static_world=world(2,1,{"world":"none"})
	static_world.order("go")
	advance(static_world)
	advance(static_world,205)
	var credit=static_world.s.credit
	var at=static_world.now()
	static_world.settle()
	check(credit>0 and static_world.s.t==at and static_world.s.credit==0,"manual change settles elapsed quiet time")
	var goods=static_world.m.dug
	static_world.order("hide")
	advance(static_world,80)
	check(static_world.s.t==at+80 and static_world.m.dug==goods,"no retroactive mining during concealment")
	print("CHECKS=",checks," FAILURES=",bad.size()," ",bad)
	quit(1 if not bad.is_empty() else 0)
