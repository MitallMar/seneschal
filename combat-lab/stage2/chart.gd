extends "res://canvas.gd"
## Captain's view. The chart knows the terrain, assignments and received reports.
## Hidden positions are used only for visible combat targets, never for a track.
const Stone=preload("res://stone.gd")
const FULL=Vector2(1056,616)
const ZOOM=[1.0,1.8,3.0,5.0,8.0]
var base=Stone.new()
var x
var sel=-1
var aim=-1
var placing=""
var origin=Vector2.ZERO
var cursor=Vector2.ZERO
var scale_id=0
var offset=Vector2.ZERO
var picks=[]
var regions=[]
var fans={}
var blink=0.0

func _ready():
	size=FULL
	base.size=FULL
	base.show_behind_parent=true
	add_child(base)
	base.queue_redraw()

func ratio():return 2.2*ZOOM[scale_id]
func pt(v):return v*ratio()+offset
func world(v):return (v-offset)/ratio()

func translate_to(p):
	offset=p.clamp(FULL*(1.0-ZOOM[scale_id]),Vector2.ZERO)
	base.position=offset
	base.scale=Vector2.ONE*ZOOM[scale_id]
	queue_redraw()

func zoom_at(pos,step):
	var m=world(pos)
	scale_id=clampi(scale_id+step,0,ZOOM.size()-1)
	translate_to(pos-m*ratio())

func focus(p,level=2):
	scale_id=level
	translate_to(FULL*.5-p*ratio())

func visible_point(p,margin=30):
	return Rect2(Vector2.ZERO,FULL).grow(margin).has_point(p)

func route(points,col,width=1.6):
	var prev=null
	for v in points:
		var q=pt(v)
		if prev!=null:
			draw_dashed_line(prev,q,col,width,7,true,true)
			dot(q,width*1.65,col)
		prev=q

func draw_preview():
	var via=x.ROUTE_TOP if x.s.route==0 else x.ROUTE_LOW
	var points=[L.HOME]
	for p in via:
		if p.x<x.mine().x:points.append(p)
	points.append(x.mine())
	route(points,BRASS,2.4)
	for j in range(1,points.size()):
		var p=pt(points[j-1])
		var q=pt(points[j])
		var a=p.lerp(q,.5)
		var d=p.direction_to(q)
		line(a-9*d.rotated(.57),a,BRASS,2.4)
		line(a-9*d.rotated(-.57),a,BRASS,2.4)

func draw_fixed():
	var ready=x.s.phase=="ready"
	var home=pt(L.HOME)
	if visible_point(home):
		ring(home,27 if scale_id<2 else 50,Color(BRASS,.5),1.2)
		small_tag(home+Vector2(0,43),"Вход",BRASS,16)
	for j in 3:
		var p=pt(L.SITES[j])
		if not visible_point(p,150):continue
		var active=x.s.site==j
		var col=BRASS if active else TEXT
		if ready or not active:
			ring(p,22 if active else 18,Color(col,.75),2 if active else 1)
			jewel(p,12,BG)
			jewel(p,9,BRASS if active else MINT)
			var marker=p+Vector2(0,34)
			small_tag(marker,L.NAMES[j],col,17)
			regions.append([Rect2(marker-Vector2(63,18),Vector2(126,36)),j])
			regions.append([Rect2(p-Vector2(21,21),Vector2(42,42)),j])
			if ready and not active:
				mid(p+Vector2(0,-24),["тихий край","переходы","рядом гнездо"][j],15,PALE)
		else:
			ring(p,ratio()*6,Color(MINT,.45),1.5)
			if scale_id>=2:small_tag(p+Vector2(0,ratio()*6+18),L.NAMES[j],MINT,15)
	for region in [[Vector2(403,172),23,"Кладка?"],[Vector2(341,109),18,"Засада?"],[Vector2(271,31),15,"Логово?"]]:
		var a=pt(region[0])
		var r=region[1]*ratio()
		if not visible_point(a,r+65):continue
		for i in 12:
			draw_arc(a,r,i*TAU/12,(i+.62)*TAU/12,8,Color(RED,.55),1.4,true)
		var tag=a+Vector2(0,19 if region[0].y>140 else -20)
		small_tag(tag,region[2],Color("f1ab8d"),15)
		jewel(a,7,RED)
	if ready:
		for i in 3:
			var p=pt(L.WATER[i])
			if visible_point(p):mid(p+Vector2(0,29),"вода",15,SKY)
	if x.s.phase=="hide":
		var q=pt(x.s.rally)
		if visible_point(q):ring(q,8*ratio(),Color(MINT,.65))
	if x.s.phase=="work" and x.s.active>0:
		var radius=(15+5*x.s.noise)*ratio()
		var p=pt(x.mine())
		for j in 8:draw_arc(p,radius,j*TAU/8,(j+.23)*TAU/8,9,Color(BRASS,.3),1.5,true)

func fan_points(p,face,d):
	# A fan is an estimate for a standing watcher. Clip every ray against stone.
	var key=[p,face,d]
	if fans.has(key):return fans[key]
	var out=[p]
	for j in 41:
		var ray=face.rotated((j-20)*acos(.45)/20)
		var a=0.0
		var b=float(d)
		if x.land.clear(p,p+ray*b):a=b
		else:
			for n in 8:
				var m=(a+b)*.5
				if x.land.clear(p,p+ray*m):a=m
				else:b=m
		out.append(p+ray*a)
	if fans.size()>150:fans.clear()
	fans[key]=out
	return out

func fan(p,face,d,col):
	var ray=fan_points(p,face,d)
	var pts=PackedVector2Array()
	for v in ray:pts.append(pt(v))
	for n in range(2,pts.size()):
		if absf((pts[n-1]-pts[0]).cross(pts[n]-pts[0]))>.3:
			draw_colored_polygon(PackedVector2Array([pts[0],pts[n-1],pts[n]]),Color(col,.115))
	pts.append(pts[0])
	draw_polyline(pts,Color(col,.62),1.2,true)
	line(pt(p),pt(p+face*4),col,2)

func draw_orders():
	var ready=x.s.phase=="ready"
	var posts=x.posts()
	for id in posts:
		var u=x.people[id]
		var post=posts[id]
		var q=pt(post.p)
		var col=SKY if post.scout else MINT
		if not x.alive(u):continue
		if ready or (u.job in ["post","scout"] and u.path.is_empty()):
			var range_m=60*(1 if u.xp else .78)*(1.-u.tired/230000.)*(1 if x.s.lamp else .87)
			fan(post.p if ready else u.p,post.face,roundi(range_m),col)
		if visible_point(q) and (ready or (u.job in ["post","scout"] and not u.path.is_empty())):
			dot(q,12,BG)
			ring(q,11,col)
			mid(q+Vector2(0,5),str(id+1),14,col)
			if ready and scale_id>0:small_tag(q+Vector2(52,0),u.name,col)
	if placing!="":
		var p=origin if origin!=Vector2.ZERO else world(cursor)
		var face=p.direction_to(world(cursor)) if origin!=Vector2.ZERO else Vector2.UP
		if x.land.open(p):
			if face.length()>.1:fan(p,face,60,BRASS)
			var c=x.mine() if x.s.phase=="ready" else x.watch.centre(x)
			var u=x.people[sel]
			var channel=u.channel if u.channel>=0 else x.s.call
			var ok=x.watch.linked(x,{"p":p},c,channel)
			draw_dashed_line(pt(p),pt(c),MINT if ok else RED,1.6,6)
			ring(pt(p),13,BRASS,2)
			small_tag((pt(p)+Vector2(0,41)).clamp(Vector2(102,55),FULL-Vector2(102,52)),
				("Связь есть" if ok else "Вне связи")+" · %d м"%roundi(p.distance_to(c)),MINT if ok else RED,16)
			if origin!=Vector2.ZERO:
				line(pt(p),cursor,BRASS,2)
				dot(cursor,4,BRASS)
		else:ring(cursor,12,RED)
	for u in x.people:
		if u.path.is_empty() or u.lost:continue
		if u.id==sel or (sel<0 and (scale_id>=2 or u.id==0 or u.job in ["post","scout","hide","aid"])):
			route([u.p]+u.path,Color(TEAM[u.id],.82 if u.id==sel else .55),2 if u.id==sel else 1.4)

func draw_party():
	var cluster={}
	for u in x.people:
		if u.lost:continue
		var p=pt(u.p)
		if not visible_point(p):continue
		if u.risk>x.s.t:
			ring(p,9*ratio(),SKY if u.wall_from<=x.s.t else PALE,2.6)
		if scale_id<2 and u.hp>0:
			var found=false
			for key in cluster:
				if key.distance_to(p)<24:
					cluster[key].append(u)
					found=true
					break
			if not found:
				cluster[p]=[u]
		else:cluster[p+Vector2(.001*u.id,0)]=[u]
	var used=[]
	for coord in cluster:
		var group=cluster[coord]
		var p=coord
		if scale_id>0:
			for step in 55:
				if not used.any(func(other):return other.distance_squared_to(p)<823):break
				p=coord+Vector2.from_angle(2.4*step)*sqrt(255.*(step+1))
			if p.distance_to(coord)>4:
				line(coord,p,Color(TEXT,.55),1)
				dot(coord,2,TEXT)
			used.append(p)
		var single=group.size()==1
		var u=group[0]
		var col=TEAM[u.id] if single else BRASS
		var chosen=sel==-1 or group.any(func(k):return k.id==sel)
		var dead=u.hp<=0
		if dead:col=RED
		if chosen:ring(p,17,Color(col,.66),1.8)
		if group.any(func(a):return a.wound):ring(p,20,RED,1.6)
		dot(p+Vector2(2,3),14,Color("071314aa"))
		dot(p,13,BG)
		ring(p,12.5,col,2.4)
		if single:
			var name="+" if dead else str(u.id+1)
			mid(p+Vector2(0,6),name,17,col)
			if u.job in ["post","scout"] and u.path.is_empty():
				var a=u.face
				draw_colored_polygon(PackedVector2Array([p+a*23,p+a.rotated(.32)*14,p+a.rotated(-.32)*14]),col)
			if scale_id>=3 or (scale_id>=1 and u.id==sel):
				var tag=p+Vector2(0,-26)
				rect(Rect2(tag-Vector2(15,2),Vector2(30,5)),BG)
				rect(Rect2(tag-Vector2(14,1),Vector2(28*u.hp/u.max,3)),MINT if not u.wound else RED)
			picks.append([p,u.id])
		else:
			mid(p+Vector2(0,5),"×%d"%group.size(),15,col)
			picks.append([p,-1])

func draw_intel():
	var s=x.s
	for id in s.reports:
		var r=s.reports[id]
		var age=s.t-r.at
		var g=x.find_pack(id) if id in s.seen_now and r.certainty>=2 and age<=6 else null
		if age>120 or (g!=null and g.hp<=0):continue
		var live=g!=null and age<=6
		var close=live and r.channel=="рядом"
		var p=pt(g.p if close else r.p)
		var col=RED if r.urgent else BRASS
		if not visible_point(p,60):
			if r.urgent and age<15:
				var edge=p.clamp(Vector2(24,62),FULL-Vector2(24,60))
				jewel(edge,12,RED)
			continue
		if not live:
			ring(p,clampf((age*.65+(10 if r.certainty==1 else 2))*ratio(),15,112),Color(col,.42))
			dot(p,11,INK)
			mid(p+Vector2(0,6),"?",17,col)
		else:
			if id==aim:ring(p,21,BRASS,2)
			dot(p,13,BG)
			jewel(p,12,col)
			if close and g.bite>=0 and x.alive(x.people[g.bite]):
				var to=pt(x.people[g.bite].p)
				line(p,to,Color(RED,.85),2.6)
				ring(to,23,RED,1.9)
			if close and (g.pin>s.t or g.stun>s.t):ring(p,16,PURPLE,2.4)
			var bar=p+Vector2(-16,15)
			rect(Rect2(bar,Vector2(32,5)),BG)
			rect(Rect2(bar+Vector2.ONE,Vector2(30*(g.hp if close else r.hp)/maxi(1,r.full),3)),RED)
		if age<32:
			ring(p,14+blink*8,Color(col,.8-.6*blink),1.6)
		var words=r.title+(" · %d с"%age if not close else "")
		small_tag((p+Vector2(0,-35)).clamp(Vector2(84,23),FULL-Vector2(84,29)),words,col,16)
		if live:picks.append([p,id+10])
	for fx in s.effects:
		var col=RED if fx[3]=="hurt" else (PURPLE if fx[3]=="magic" else MINT)
		line(pt(fx[1]),pt(fx[2]),col,2)
		small_tag(pt(fx[2])+Vector2(23,-22),"−"+str(fx[4]),col,14)

func _draw():
	if not x:return
	picks.clear()
	regions.clear()
	if x.s.phase=="ready":draw_preview()
	elif x.s.phase!="end":
		if not x.s.lamp:rect(Rect2(Vector2.ZERO,FULL),Color("0a12244b"))
		elif x.s.phase in ["night","work","rest","hold"]:
			for i in range(7,0,-1):dot(pt(x.watch.centre(x)),ratio()*(4+i*3),Color("edbf7707"))
	draw_fixed()
	draw_signs()
	draw_orders()
	draw_party()
	draw_intel()
	rect(Rect2(Vector2.ZERO,FULL),Color.TRANSPARENT,LINE)
	var text="Колесо · масштаб     СКМ · сдвиг     F · отряд"
	if placing!="":
		text="Укажите место поста" if origin==Vector2.ZERO else "Второй щелчок · направление взгляда"
	elif x.s.phase=="ready":text="Выберите жилу на карте или справа"
	elif x.s.phase=="fight":text="ЛКМ · выбор цели   ПКМ · удар или шаг   Shift · очередь"
	var w=bold.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,16).x+32
	rect(Rect2(10,10,w,34),Color("0c191fe8"))
	label(Vector2(24,33),text,16,BRASS if placing!="" else PALE,bold)
	var scale_m=50 if scale_id<2 else 10
	var len=ratio()*scale_m
	var a=Vector2(22,FULL.y-27)
	rect(Rect2(a-Vector2(12,21),Vector2(len+85,36)),Color("0c191fe8"))
	line(a,a+Vector2(len,0),PALE,2)
	for t in [a,a+Vector2(len,0)]:line(t+Vector2.UP*5,t+Vector2.DOWN*4,PALE,2)
	label(a+Vector2(len+10,5),"%d м"%scale_m,16,PALE)
	var v=Vector2(FULL.x-38,42)
	dot(v,27,Color("0c191fea"))
	mid(v+Vector2(0,-8),"С",14,BRASS)
	jewel(v+Vector2(0,8),12,BRASS)
	var z="×%.1f"%ZOOM[scale_id] if scale_id else "Обзор"
	small_tag(Vector2(FULL.x-52,FULL.y-27),z,PALE,15)

func draw_signs():
	for sign in x.s.signs:
		var p=pt(sign.p)
		var dir=sign.dir
		if not visible_point(p) or dir.length()<.1:continue
		var side=dir.orthogonal()
		for i in 4:
			var a=p+dir*(i-2)*5+side*(2 if i%2 else -2)
			line(a,a+dir*2.6,BRASS,2.5)
		var b=p+dir*16
		line(b,b-dir.rotated(.6)*7,BRASS,1.6)
		line(b,b-dir.rotated(-.6)*7,BRASS,1.6)
		if scale_id>1 or cursor.distance_to(p)<24:
			var minutes=1+int((sign.age+x.s.t-sign.at)/60)
			small_tag(p+Vector2(0,31),"След · до %d мин"%minutes,BRASS,15)
