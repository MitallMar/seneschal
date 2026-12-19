extends SceneTree
const B=preload("res://battle.gd")
var failures=0

func update(b,n):
	for i in n:
		b.tick()
		if b.result!="":break

func bypass():
	var bad=[]
	var grid=[]
	for x in [7,8,9,10]:
		for z in [15.2,15.7,16.2,16.7]:
			for y in [22,23,24,25,26,27]:
				var b=B.new(0,true,0,1)
				b.paused=false
				for p in [Vector2(x,z),Vector2(y,z)]:
					b.order("go",p,-1,true)
				b.order("mine",Vector2.ZERO,-1,true)
				for p in [Vector2(y,z),Vector2(x,z)]:
					b.order("go",p,-1,true)
				b.order("back",Vector2.ZERO,-1,true)
				update(b,620)
				if b.result!="Образец доставлен" or b.contact:
					bad.append([x,z,y,b.result,b.contact])
				else:
					grid.append(b.clock)
	print("bypass ",grid.size()," / ",grid.size()+bad.size()," time ",grid.min(),"..",grid.max()," bad ",bad.slice(0,6))
	if bad.size()>0:failures+=1

func terrain():
	var stuck=[]
	var count=0
	var illegal=0
	var rng=RandomNumberGenerator.new()
	rng.seed=3417
	var b=B.new(0,true,2,1)
	for e in b.foes:e.fled=true
	b.paused=false
	for i in 180:
		var p = Vector2(rng.randf_range(1,31),rng.randf_range(1,17))
		if not b.ground.walkable(p):continue
		count+=1
		b.order("go",p)
		for frame in 340:
			b.tick()
			if b.team.any(func(u):return not b.ground.walkable(u.p)):illegal+=1
			if b.team.all(func(u):return u.q.is_empty()):break
		if b.team.any(func(u):return not u.q.is_empty()):
			stuck.append([p,b.team.map(func(u):return [u.p,u.q.size()])])
	print("moves ",count," stuck ",stuck.size()," illegal ",illegal," cases ",stuck.slice(0,4))
	if stuck.size()+illegal>0:failures+=1

func tactic(k):
	var b=B.new(1,true,0,1)
	b.paused=false
	if k=="idle":
		update(b,1200)
	elif k=="rush":
		b.order("mine")
		b.order("back",Vector2.ZERO,-1,true)
		update(b,650)
	elif k=="bow":
		b.selected=1
		b.order("attack",Vector2.ZERO,3)
		update(b,960)
	else:
		b.order("mine")
		for i in 600:
			b.tick()
			if b.contact:break
		b.order("stop")
		if k!="stand":
			b.order("shield")
			b.order("storm",Vector2.ZERO,3)
			b.order("pin",Vector2.ZERO,4)
			if k in ["press","side"]:
				if k=="side":
					b.selected=0
					b.order("go",Vector2(28.3,6.6),-1,true)
					b.selected=-1
				b.order("attack",Vector2.ZERO,3,true)
		for i in 800:
			b.tick()
			if k in ["press","side"] and i in [125,250,375] and b.foes[0].seen:
				b.order("shield")
				b.order("storm",Vector2.ZERO,3)
				b.order("attack",Vector2.ZERO,3,true)
			if b.foes.all(func(e):return not b.active(e)):break
		if k!="stand" and b.foes.all(func(e):return not b.active(e)):
			b.order("mine")
			b.order("back",Vector2.ZERO,-1,true)
			update(b,530)
	print("shell ",k," ",b.result," ",snapped(b.clock,.1)," hp ",b.units.map(func(u):return [u.hp,u.state])," kits ",b.kits," harm ",b.stats.harm," orders ",b.stats.orders)
	if k in ["idle","bow","rush"] and b.result=="Образец доставлен":failures+=1
	if k=="side" and b.result!="Образец доставлен":failures+=1
	if k=="rush" and (b.obtained or not b.notices.has("guarding")):failures+=1
	if k=="press" and b.stats.harm<=57:failures+=1

func _initialize():
	for k in ["idle","rush","bow","stand","powers","press","side"]:tactic(k)
	bypass()
	terrain()
	print("FAILURES=",failures)
	quit(1 if failures>0 else 0)
