extends "res://tests/verify.gd"
## Controlled probes at a real wall, a light source, a track and a nest.
## Separate from the observational campaign. Test fixtures never enter the game.
const P=Vector2(133.75,323.75)
const THROUGH=Vector2(153.75,323.75)
const OPEN=Vector2(133.75,306.25)

func base():
	var x=world()
	x.s.t=120
	x.s.phase="work"
	x.s.centre=P
	x.s.lamp=false
	return x

func senses():
	var x=base()
	var h=x.wild.packs[0]
	h.p=THROUGH
	x.s.lamp=true
	x.combat.perceive(x,h,P)
	check(not h.aggressive,"stone masks light")
	h.p=OPEN
	x.combat.perceive(x,h,P)
	check(h.aggressive and h.current_cue=="свет" and h.memory==P,"light along an open approach")
	var y=base()
	var dog=y.wild.packs[0]
	dog.p=P
	y.s.foot.append([45,P+Vector2(0,-6.)])
	y.combat.perceive(y,dog,y.mine())
	check(dog.trail_time==45 and dog.current_cue=="след" and dog.memory==y.s.foot[0][1],"follow a local trace instead of present captain")
	y.s.blood=P+Vector2(0,8.)
	y.s.blood_until=y.s.t+30
	y.combat.perceive(y,dog,y.mine())
	check(dog.current_cue=="запах крови" and dog.memory==y.s.blood,"fresh blood diverts a hunter")
	y.s.magic=P+Vector2(2,0)
	y.s.magic_until=y.s.t+15
	y.combat.perceive(y,dog,y.mine())
	check(dog.current_cue=="вспышку магии" and dog.memory==y.s.magic,"flash points to caster rather than vein")
	var z=base()
	var ear=z.wild.packs[6]
	ear.p=P
	z.s.noise=4
	for j in 2:
		z.s.t+=1
		z.combat.perceive(z,ear,z.mine())
	check(not ear.aggressive and ear.noise_count==2,"two sounds not enough for Listener")
	z.s.t+=1
	z.combat.perceive(z,ear,z.mine())
	check(ear.aggressive and ear.memory==z.mine() and ear.current_cue=="повторные удары","third repeated impact attracts Listener")
	var nest=z.wild.packs[8]
	z.combat.perceive(z,nest,z.mine())
	check(not nest.aggressive and nest.p==nest.home and nest.state=="кладка","nest protector holds territory despite remote tools")
	var actor=z.people[0]
	actor.p=nest.home-Vector2(0,8.)
	z.combat.beast(z,nest,z.mine())
	check(nest.state=="погоня" and nest.p!=nest.home,"intruder inside nest radius starts pursuit")

func loss_of_sight():
	var x=base()
	var h=x.wild.packs[0]
	h.p=P
	var a=x.people[0]
	a.p=OPEN
	x.combat.beast(x,h,P)
	var last=h.memory
	check(h.state=="погоня" and last==OPEN,"visible target sets memory")
	a.p=THROUGH
	x.s.t+=1
	x.combat.beast(x,h,P)
	check(h.memory==last and h.state=="проверка" and h.memory!=a.p,"lost target not tracked through wall")
	x.s.t+=70
	x.combat.beast(x,h,P)
	check(not h.aggressive and h.state=="назад" and h.avoid>x.s.t,"failed search ends in return")
	h.hp=8
	x.combat.release(x,h,"ранение")
	check(h.state=="отход" and h.goal==h.home and h.avoid>x.s.t+3600,"badly hurt hound abandons hunt for den")
	var y=base()
	var foe=y.wild.packs[5]
	foe.p=P
	var observer=y.people[0]
	observer.p=OPEN
	observer.job="idle"
	y.s.lamp=true
	foe.state="засада"
	var chance=y.watch.detect(y,observer,foe,P.distance_to(OPEN))
	foe.state="переход"
	check(chance<2 and y.watch.detect(y,observer,foe,P.distance_to(OPEN))>=2,"still ambusher is harder to distinguish at equal distance")
	observer.job="post"
	observer.p=P
	observer.face=Vector2.UP
	foe.p=OPEN
	var rested=y.watch.detect(y,observer,foe,17.5)
	observer.face=Vector2.DOWN
	var facing_away=y.watch.detect(y,observer,foe,17.5)
	check(rested>=2 and facing_away<2,"watch sector follows chosen direction")
	observer.face=Vector2.UP
	observer.p=y.mine()
	var dist=observer.p.distance_to(foe.p)
	observer.xp=false
	observer.tired=100000
	var fatigued=y.watch.detect(y,observer,foe,dist)
	observer.tired=0
	check(fatigued<2 and y.watch.detect(y,observer,foe,dist)>=2,"fatigue shortens the range")
	observer.tired=82000
	var rookie=y.watch.detect(y,observer,foe,dist)
	observer.xp=true
	check(rookie<2 and y.watch.detect(y,observer,foe,dist)>=2,"skill extends sight at the same fatigue")

func ecology():
	var x=base()
	var w=x.wild
	var h=w.packs[0]
	var prey=w.packs[7]
	h.p=P
	prey.p=OPEN
	var at=prey.p
	var ids=w.packs.map(func(g):return g.id)
	w.changes(120)
	check(h.state=="охота на скребка" and h.goal==at and prey.state=="уходит от борзых","prey and predator move without a player signal")
	var before=h.p
	w.routine(h,121,1)
	w.routine(prey,121,1)
	check(before.distance_to(h.p)<=1.53 and h.p!=before and at!=prey.p,"hunting is movement rather than relocation")
	var y=base()
	var second=y.wild.packs[3]
	var start=second.p
	var dst=y.wild.external[0].destination
	var first=y.wild.external[0].at
	var end=y.wild.external[-1].at
	y.wild.changes(first)
	check(second.opening==dst and second.home!=dst and second.p==start,"a free burrow is only an opportunity")
	y.wild.changes(end)
	check(second.home==dst and second.p==start and not second.occupied and not second.path.is_empty(),"external expedition changes destination only")
	for t in range(end+1,end+900):
		y.wild.routine(second,t,1)
		y.wild.changes(t)
		if second.occupied:break
	check(second.occupied and second.p.distance_to(dst)<1. and y.wild.packs.map(func(g):return g.id)==ids,"occupy on actual arrival without spawning")
	var z=base()
	z.wild.external=z.wild.external.filter(func(a):return a.action!="free")
	z.wild.changes(end)
	check(not z.wild.packs[3].vacant and z.wild.packs[3].home!=dst,"occupied burrow does not accept a replacement")

func _initialize():
	senses()
	loss_of_sight()
	ecology()
	print("CHECKS=",checks," FAILURES=",bad.size()," ",bad)
	quit(1 if not bad.is_empty() else 0)
