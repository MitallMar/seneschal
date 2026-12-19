extends Node3D
const Trail=preload("res://party/trail.gd")
const Cluster=preload("res://finds/cluster.gd")
const Display=preload("res://finds/display.gd")
const TITLES:=["Друза","Жила","Глубокая жила","Россыпь","Старая выработка","Пустая порода"]
const DETAILS:=["Открытые грани. Нужна кирка.","Кристаллы в породе. Нужна кирка.","Под коркой крупные кристаллы.","Подобрать осколки руками.","Здесь уже работали киркой.","Блеск слюды. Кристаллов нет."]
const QUALITY:=["Сколы","Обычные","Чистые","Отборные"]
const ALERT:=["Пропустить","Сообщить","Стой","Пауза"]
const SKILL:=[3,2,1]
const KNOW:=[2,1,3]
const WATCH:=[1,3,2]
const MARK_TIME:=10.
var sites:Array[Dictionary]=[]
var bag:=preload("res://finds/bag.gd").new()
var display:=Display.new()
var game
var crew
var trail
var policy:=1
var outline:=false
var pickaxe:=true
var job:Dictionary={}
var selected:Dictionary={}
var actor:=0
var clock:=0.
var next_scan:=0.

func setup(scene):
	game=scene
	crew=game.party
	trail=crew.sight.trail
	game.hud.add_child(display)
	display.setup(self)
	# Curated route along the lake. Small clusters leave a ring of working space.
	if not game.world.field.tunnels:
		for p in [[251,149,0],[261,151,5],[250,134,3],[245,131,1],[244,121,2],[239,115,4],[242,105,0],[235,96,2],[233,86,1],[220,77,3],[267,162,2],[278,174,0]]:
			_place(Vector2(p[0],p[1]),p[2],6.)
	var rng:=RandomNumberGenerator.new()
	rng.seed=184706
	for i in 560:
		var at:=Vector2(rng.randf_range(3,497),rng.randf_range(3,497))
		if (game.world.field.tunnels or at.distance_to(Vector2(255,145))>44.) and not trail.blocked[_id(Trail.cell(at))]:
			_place(at,rng.randi_range(0,5),25.)
	_scan(false)
	display.refresh()

func _exit_tree():
	if is_instance_valid(display): display.queue_free()

func _id(c:Vector2i)->int:
	return c.y*Trail.N+c.x

func _reserved(p:Vector2)->bool:
	if not game.world.field.passages: return false
	if game.world.shore.reserved.has(Vector2i(p/2.5)): return true
	for key in ["dens","air"]:
		for v in game.world.field.plan[key]:
			var center:=Vector2(v[0]+.5,v[1]+.5)*2.5
			if p.distance_to(center)<float(v[2])+1.: return true
	return false

func _place(target:Vector2,kind:int,spacing:float):
	var best:=INF
	var p:=Vector2.INF
	for y in range(-5,6):
		for x in range(-5,6):
			var c:=Trail.cell(target)+Vector2i(x,y)
			if c.x<3 or c.y<3 or c.x>=597 or c.y>=597: continue
			var q:=Trail.point(c)
			var d:=target.distance_squared_to(q)
			if d>=best or trail.blocked[_id(c)] or _reserved(q): continue
			var free:=true
			for i in [1,-1,600,-600,599,-599,601,-601]:
				if trail.blocked[_id(c)+i]: free=false
			if not free: continue
			for w in crew.march.squad:
				if q.distance_to(w.pos)<(3.2 if kind==5 else 2.): free=false
			if not free: continue
			best=d
			p=q
	if not p.is_finite(): return
	for s in sites:
		if p.distance_to(s.p)<spacing: return
	var xyz:Vector3=trail.floor_at(p)
	if not xyz.is_finite(): return
	var obj:=Cluster.new()
	add_child(obj)
	obj.position=xyz
	obj.build(kind,sites.size())
	obj.visible=false
	var c:=Trail.cell(p)
	trail.blocked[_id(c)]=1
	trail.map.set_point_solid(c)
	sites.append({"p":p,"obj":obj,"kind":kind,"known":false,"checked":false,"until":0.,
		"left":int([6,5,4,5,0,0][kind]),"who":-1,"label":"?","charge":int([56,76,94,32,0,0][kind]),
		"grams":int([560,680,850,160,0,0][kind]),"seen":false})

func sightline(i:int,p:Vector2)->bool:
	var eye=crew.sight
	var v:Vector2=p-eye.origins[i]
	return v.length()<eye.radius and v.length()<=eye.rows[i][posmod(floori(v.angle()/eye.STEP),eye.SAMPLES)]

func _scan(announce:bool):
	for s in sites:
		var observer:=-1
		var best:=0.
		var seen:=false
		for i in 3:
			if not sightline(i,s.p): continue
			seen=true
			if not announce or s.known or policy==0: continue
			var reach:float=float([2.9,2.4,1.35,2.05,1.9,1.35][s.kind])*WATCH[i]
			if i==2 and s.kind<3: reach=maxf(reach,5.8+float(s.charge)*.018)
			var score:float=reach-crew.sight.origins[i].distance_to(s.p)
			if score>best:
				best=score
				observer=i
		s.seen=seen
		s.obj.visible=seen
		if observer>=0:
			_notify(s,observer)
			if display.tab=="site" and selected==s: display.refresh()
		s.obj.highlight(outline and s.known and seen and (not s.checked or s.left>0))

func _notify(s:Dictionary,i:int):
	s.known=true
	s.who=i
	s.until=clock+MARK_TIME
	var line:="Вижу блеск у камня."
	if i==2 and s.kind<3:
		line="Чувствую сильный заряд." if s.charge>80 else "Чувствую кристаллы."
		s.label="Кристаллы"
	elif s.kind==0 or (KNOW[i]>=2 and s.kind in [1,3]):
		s.label=TITLES[s.kind]
		line="Вижу кристаллы!"
	elif s.kind==4: line="Здесь кто-то работал."
	display.say(game.NAMES[i]+"   ·   "+line,s)
	if policy==2:
		crew.march.stop([0,1,2])
		if not job.is_empty() and job.walking: cancel()
	elif policy==3 and not crew.march.paused: game._pause()

func choose(s:Dictionary):
	selected=s
	actor=crew.chosen
	display.show_site()

func duration(s:Dictionary,i:int)->float:
	if not s.checked: return 3.4-.65*KNOW[i]
	if s.kind==3: return 1.4
	return 10.-2.*SKILL[i]

func yield_count(s:Dictionary,i:int)->int:
	return s.left if s.kind==3 else mini(s.left,SKILL[i]+1)

func begin():
	if selected.is_empty() or not job.is_empty(): return
	var s:=selected
	if s.checked:
		if s.left==0: return
		if s.kind!=3 and not pickaxe:
			display.say("Для добычи нужна кирка.")
			return
		if bag.mass()+s.grams>bag.LIMIT:
			display.say("Не хватает места. Откройте груз клавишей I.")
			return
	var w=crew.march.squad[actor]
	var options:=[]
	for dir in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.DOWN,Vector2i.UP,Vector2i(1,1),Vector2i(-1,1),Vector2i(1,-1),Vector2i(-1,-1)]:
		var q:=Trail.point(Trail.cell(s.p)+dir)
		if trail.free_at(q) and crew.march._available(q,PackedVector2Array(),[actor]): options.append(q)
	options.sort_custom(func(a,b): return a.distance_to(w.pos)<b.distance_to(w.pos))
	for q in options:
		if not crew.march.issue([actor],q,false).is_empty(): continue
		var label:="Осмотр"
		if s.checked: label="Сбор" if s.kind==3 else "Добыча"
		job={"site":s,"actor":actor,"walking":true,"label":label,"total":duration(s,actor),"done":0.}
		display.show_site()
		return
	display.say("Нет подхода. Разведайте путь или освободите место.")

func cancel(stop:=true):
	if job.is_empty(): return
	if stop: crew.march.stop([job.actor])
	job={}
	display.refresh()

func _complete():
	var s:Dictionary=job.site
	var i:int=job.actor
	job={}
	var extracting:bool=s.checked
	s.known=true
	s.checked=true
	s.until=clock+MARK_TIME
	s.label=TITLES[s.kind]
	var line:String=DETAILS[s.kind]
	if extracting:
		var quality:int=0 if s.kind==3 else SKILL[i]
		var count:=bag.add("Осколки" if s.kind==3 else "Кристаллы",quality,s.charge,s.grams,yield_count(s,i))
		s.left-=count
		line="Взято %d шт.  ·  %d г"%[count,count*s.grams]
		if not s.left:
			s.obj.exhaust()
			s.label="Исчерпано"
		elif bag.mass()+s.grams>bag.LIMIT: line+="  ·  Места мало"
	display.say(game.NAMES[i]+"   ·   "+line,s)
	display.refresh()

func advance(dt:float):
	clock+=dt
	if clock>=next_scan:
		next_scan=clock+.10
		_scan(true)
	if job.is_empty() or crew.march.paused: return
	var w=crew.march.squad[job.actor]
	if not w.orders.is_empty(): return
	var v:Vector2=job.site.p-w.pos
	if v.length()>1.4:
		cancel()
		return
	job.walking=false
	w.model.rotation.y=atan2(v.x,v.y)
	w.proxy.transform=w.model.transform
	job.done+=dt
	var work:=sin(job.done*6.)
	w.coat.rotation.x=.22+.12*work
	w.limbs[1][2].rotation.x=-.8+.65*work
	for i in w.parts.size(): w.mirrors[i].transform=w.parts[i].transform
	if job.done>=job.total: _complete()
