extends SceneTree
const B=preload("res://battle.gd")
const T=preload("res://trial.gd")
var passed=0
var failed=0
func check(ok,label):
	if ok:
		passed+=1
	else:
		failed+=1
	print("OK " if ok else "FAIL ",label)

func advance(b,seconds):
	for i in roundi(seconds/B.DT):
		b.tick()
		if b.result!="" or b.paused:break

func init_lab():
	for level in 3:
		var b=B.new(level)
		check(b.team.size()==3 and b.units.all(func(u):return u.hidden or b.ground.walkable(u.p)),"legal spawn %d"%level)
		for a in b.units:
			if not a.hidden:
				check(b.units.all(func(v):return v==a or v.hidden or a.p.distance_to(v.p)>.95),"spawn clearance %d / %d"%[level,a.id])
		b.paused=false
		advance(b,60)
		check(b.stats.hits==0 and b.result=="" and not b.contact and not b.obtained,"no idle victory or attack %d"%level)

func orders():
	var b=B.new()
	b.selected=1
	b.order("go",Vector2(7,8))
	b.order("go",Vector2(8,15.9),-1,true)
	check(b.team[0].q.is_empty() and b.team[1].q.size()==2,"individual selection and append")
	check(not b.order("go",Vector2(13,12)) and b.team[1].q.size()==2,"invalid click preserves queue")
	for i in 8:b.order("guard",Vector2.ZERO,-1,true)
	b.selected=-1
	check(not b.order("go",Vector2(6,7),-1,true) and b.team[0].q.is_empty(),"overflow rejected atomically")
	b.order("stop")
	check(b.team.all(func(u):return u.q.is_empty()),"stop group")
	b.order("mine")
	b.order("back",Vector2.ZERO,-1,true)
	var before=var_to_str(b.units)
	for i in 100:b.tick()
	check(b.clock==0 and before==var_to_str(b.units),"tactical freeze")
	b.paused=false
	advance(b,10)
	check(b.paused and b.stats.hits==0 and b.team.all(func(u):return u.q.size()==2),"threat preserves mine and return")
	var at=b.clock
	before=var_to_str(b.units)
	for i in 100:b.tick()
	check(before==var_to_str(b.units) and b.clock==at,"auto freeze")
	b.paused=false
	advance(b,4)
	check(b.stats.auto==1 and b.stats.alerts==1 and b.stats.first-at>=1.0,"one alert and intervention window %.2f"%(b.stats.first-at))
	var c=B.new(0,true,0,2)
	c.order("mine")
	c.paused=false
	advance(c,2)
	check(c.contact and not c.paused and c.team.all(func(u):return u.q.is_empty()),"stop distinct from pause")
	var d=B.new(0,true,0,1)
	d.order("mine")
	d.paused=false
	advance(d,2)
	check(d.contact and not d.paused and d.team.all(func(u):return u.q.size()==1),"report distinct from stop")
	d.order("back")
	advance(d,9)
	check(d.result=="Отход без добычи" and not d.obtained,"withdraw")

func terrain():
	var b=B.new()
	check(not b.ground.ray(Vector2(15,9),Vector2(15,16)),"rock opaque")
	check(b.ground.ray(Vector2(11,9),Vector2(11,16)),"open side")
	var path=b.ground.path(Vector2(15,9),Vector2(15,16))
	check(path.size()>=3 and path[-1]==Vector2(15,16),"detour")
	var hunter=b.foes[0]
	check(b.foes.filter(func(e):return e.seen).size()==1,"concealed pair")
	check(not b.order("attack",Vector2.ZERO,4),"no attack on concealed target")
	b.team[0].p=Vector2(14,15)
	b.team[1].p=Vector2(15,15)
	b.team[2].p=Vector2(16,15)
	b.sight()
	check(not hunter.seen,"no sight through wall")
	b.team[0].p=Vector2(13,8)
	b.sight()
	hunter.awake=true
	b.reflex(b.team[1])
	check(hunter.seen and hunter.hp==hunter.cap and b.stats.attacks==0,"ally sight not shared for shot")
	b.team[1].p=Vector2(10.9,8)
	b.reflex(b.team[1])
	check(hunter.hp==hunter.cap-15 and b.team[1].energy==83,"out of cover")
	var shell=B.new(1)
	var e=shell.foes[0]
	e.awake=true
	e.aim=0
	e.wind=.05
	e.p=Vector2(15,9)
	shell.team[0].p=Vector2(15,15)
	shell.enemy_turn(e)
	check(shell.stats.hits==0,"projectile checks cover at impact")
	shell.team[0].p=Vector2(12,9)
	e.face=Vector2.LEFT
	shell.harm(shell.team[0],e,25)
	check(e.hp==e.cap-6,"frontal armour")
	shell.team[0].p=Vector2(18,9)
	shell.harm(shell.team[0],e,25)
	check(e.hp==e.cap-31,"flank bypass")
	e.face=Vector2.RIGHT
	shell.harm(shell.team[0],e,25,true)
	check(e.hp==e.cap-56,"magic bypass")

func blows():
	for level in [0,1]:
		var b=B.new(level,true,2,1)
		for e in b.foes.slice(1):e.fled=true
		var m=b.foes[0]
		m.awake=true
		m.p=b.team[0].p+Vector2(1.3,0)
		m.home=m.p
		b.paused=false
		advance(b,1.3)
		check(b.stats.hits==1,"one windup = one hit %d"%level)
	var c=B.new()
	c.paused=false
	var u=c.team[1]
	c.harm(c.foes[0],u,20)
	check(u.hp==69,"open")
	c.order("shield")
	c.tick()
	c.harm(c.foes[0],u,20)
	check(u.hp==65 and c.stats.blocked==1,"wall protects allies")
	u.p=Vector2(8,8)
	c.harm(c.foes[0],u,20)
	check(u.hp==45,"leave wall")
	u.energy=0
	c.order("guard")
	c.tick()
	c.harm(c.foes[0],u,20)
	advance(c,2.1)
	check(u.hp==39 and u.energy>=47,"block and rest")
	advance(c,1.1)
	c.harm(c.foes[0],u,12)
	check(u.scar,"wound")
	var d=B.new()
	d.team[1].p=Vector2(8,9)
	d.team[1].energy=0
	d.order("pin",Vector2.ZERO,3)
	d.paused=false
	advance(d,1)
	check(d.foes[0].hp==82 and d.team[1].q.size()==1,"insufficient energy")
	advance(d,3)
	check(d.foes[0].hp==49 and d.foes[0].pin>4 and d.team[1].special>6,"pin on recovery")
	var mana=d.team[1].energy
	d.order("pin",Vector2.ZERO,3)
	d.paused=false
	d.tick()
	check(d.foes[0].hp==49 and d.team[1].energy>=mana,"no cooldown reset")
	var z=B.new(0,true,2,1)
	z.order("go",Vector2(11,8))
	z.paused=false
	advance(z,7)
	check(z.contact and z.stats.attacks==0,"hold fire")
	z.order("attack",Vector2.ZERO,3)
	advance(z,.5)
	check(z.stats.attacks>0,"direct command overrides policy")

func rescues():
	var b=B.new(2)
	b.order("aid",Vector2.ZERO,1)
	b.paused=false
	advance(b,1.7)
	check(b.team[0].progress>0 and b.kits==2 and b.team[1].hp==0,"in progress")
	b.order("stop")
	check(b.team[0].progress==0 and b.kits==2,"cancel safe")
	b.order("aid",Vector2.ZERO,1)
	advance(b,3)
	check(b.kits==1 and b.team[1].hp>0 and b.team[1].scar and b.stats.help==1,"rescued with wound")
	check(not b.order("aid",Vector2.ZERO,1),"no double aid")
	b.kits=0
	b.harm(b.foes[0],b.team[1],500)
	check(not b.order("aid",Vector2.ZERO,1),"no free bandage")
	for pro in [false,true]:
		var c=B.new(2,pro)
		c.team[0].p=Vector2(6.6,8)
		c.paused=false
		advance(c,3)
		check(c.stats.help==(1 if pro else 0),"aid initiative %s"%pro)
	for leave in [false,true]:
		var z=B.new(2,false,2)
		z.selected=0
		z.order("go",Vector2(11.25,8))
		z.paused=false
		advance(z,4)
		check(z.paused and z.overhead==2.6 and z.foes[1].hidden and z.stats.hits==0,"ceiling warning")
		if leave:z.order("go",Vector2(5,9))
		z.paused=false
		advance(z,2.65)
		check(not z.foes[1].hidden and z.stats.harm==(0 if leave else 30),"impact leave %s"%leave)
		advance(z,.75)
		check(z.stats.auto==1,"no second roof pause")

func compare():
	var score=[]
	for pro in [false,true]:
		var b=B.new(0,pro,0,1)
		b.order("go",Vector2(11.25,8))
		b.paused=false
		advance(b,24)
		check(b.stats.retreat>0 and b.stats.flank==1 and b.foes.all(func(e):return not b.active(e)),"flank and retreat %s"%pro)
		check(b.notices.has("sign")==pro,"early ambush identification %s"%pro)
		score.append(b.stats.harm)
	check(score[0]>score[1],"veteran advantage same order "+str(score))
	var c=B.new()
	c.order("mine")
	c.paused=false
	advance(c,5)
	c.order("stop")
	c.order("shield")
	c.order("storm",Vector2.ZERO,3)
	c.order("pin",Vector2.ZERO,3)
	c.paused=false
	advance(c,.15)
	check(c.foes[0].hp==0 and c.foes[1].stun>0,"storm splash and focused shot")
	advance(c,11)
	c.order("mine")
	advance(c,9)
	c.order("back")
	advance(c,10)
	check(c.result=="Образец доставлен" and c.stats.harm==0 and c.stats.auto==1,"active win")
	var stamp=var_to_str(c.units)
	c.tick()
	check(stamp==var_to_str(c.units) and not c.order("go",T.HOME),"terminal lock")

func third_trip():
	var b=B.new(2)
	b.order("aid",Vector2.ZERO,1)
	b.paused=false
	advance(b,4.0)
	b.order("go",Vector2(11.25,8))
	advance(b,3)
	b.order("go",Vector2(6.7,8.5))
	b.paused=false
	advance(b,2.8)
	check(b.stats.hits==0 and b.foes[1].seen,"evacuate landing zone")
	b.order("storm",Vector2.ZERO,4)
	b.order("pin",Vector2.ZERO,4)
	advance(b,6)
	b.order("attack",Vector2.ZERO,3)
	advance(b,5)
	if b.paused:b.paused=false
	advance(b,12)
	b.order("mine")
	advance(b,11)
	b.order("back")
	advance(b,11)
	print("roof trip ",b.result," ",b.stats," ",b.units.map(func(u):return u.hp))
	check(b.result=="Образец доставлен" and b.stats.help==1,"rescue to exit")

func _initialize():
	init_lab()
	orders()
	terrain()
	blows()
	rescues()
	compare()
	third_trip()
	print("PASSED=",passed," FAILED=",failed)
	quit(1 if failed>0 else 0)
