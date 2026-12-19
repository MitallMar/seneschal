extends SceneTree
const B=preload("res://battle.gd")
func go(s,pro,plan):
	var b=B.new(s,pro,0,1)
	b.paused=false
	if plan=="quiet":
		b.order("go",Vector2(9,15.95))
		b.order("go",Vector2(24,15.95),-1,true)
		b.order("mine",Vector2.ZERO,-1,true)
		b.order("go",Vector2(23,15.95),-1,true)
		b.order("go",Vector2(9,15.95),-1,true)
		b.order("back",Vector2.ZERO,-1,true)
	elif plan=="stand":
		b.order("go",Vector2(11.25,8))
	elif plan=="target":
		b.order("attack",Vector2.ZERO,3)
	elif plan=="roof":
		b.order("aid",Vector2.ZERO,1)
	else:
		b.order("mine")
	for i in 1000:
		b.tick()
		if plan=="roof" and b.stats.help and b.stats.orders==1:
			b.order("go",Vector2(11.1,8.6))
		if plan=="fight" and b.contact and b.stats.orders==1:
			b.order("stop")
			b.order("shield")
			b.order("storm",Vector2.ZERO,3)
			b.order("pin",Vector2.ZERO,3)
		if plan=="run" and b.contact and b.stats.orders==1:
			b.order("back")
		if b.result!="":break
	print(s," ",pro," ",plan," ",snapped(b.clock,.1)," ",b.result," hp=",b.units.map(func(u):return u.hp)," ",b.stats," ore=",b.obtained)
	if plan in ["quiet","stand","fight"]:
		print(b.units.map(func(u):return [u.p.snapped(Vector2(.1,.1)),u.state,u.q.size()]))
func _initialize():
	for p in ["quiet","run","straight","stand","target","fight"]:
		for pro in [false,true]:
			go(0,pro,p)
	go(1,true,"fight")
	go(2,true,"roof")
	quit()
