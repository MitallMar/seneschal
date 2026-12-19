extends "res://canvas.gd"
## Orders and observations projected onto the current 3D surface.
var game
var x
var cam
var fans={}
var zones=[]
var hover=""
var mouse=Vector2.ZERO
var badges=[]
var smart_colour=Color("ffe7ba")
const FIELD=Rect2(217,118,1100,620)
const DARK=Color("08151cec")
const FILM=Color("0c191fe6")
const ALERTS=["Ближняя угроза","Нужна перевязка","Угроза остаётся","Потеря"]
const TONES={"danger":RED,"hint":SKY,"good":MINT,"end":BRASS}
const JOB={"post":"Пост","work":"Кирка","sleep":"Спит","hide":"Укрытие","go":"Идёт","rest":"Отдых",
	"back":"К входу","scout":"Дозор","aid":"Помощь","fight":"В бою","idle":"Ждёт","lost":"Потеря","down":"Упал"}

func within(p,margin=0.):
	return FIELD.grow(margin).has_point(p)

func at(u,h=.0):
	return cam.unproject_position(game.rigs.at(u)+Vector3.UP*h)

func ground_ring(p,r,col,width=1.6,count=24):
	var pts=PackedVector2Array()
	for i in count+1:
		var q=p+Vector2.from_angle(i*TAU/count)*r
		var point=x.land.point(q,.045)
		if point.y< -1.6:point.y=x.land.height(p)+.045
		pts.append(cam.unproject_position(point))
	draw_polyline(pts,col,width,true)

func heading_arrow(a,b,col,w=2.):
	var side=a.direction_to(b)
	line(a,b,col,w)
	line(b,b-side.rotated(.57)*9,col,w)
	line(b,b-side.rotated(-.57)*9,col,w)

func trace_path(from,points,col):
	var prev=cam.screen(from,.08)
	for point in points:
		var atp=cam.screen(point,.08)
		if within(atp,500) or within(prev,500):
			draw_dashed_line(prev,atp,Color(BG,.78),4,9,true,true)
			draw_dashed_line(prev,atp,col,2,9,true,true)
			dot(atp,4,col)
		prev=atp

func view_fan(origin,face,d,col):
	if face.length_squared()<.2 or not within(cam.screen(origin),975):return
	var key=[origin,face,d]
	if not fans.has(key):
		var rays=[]
		for j in 35:
			var dir=face.rotated((j-17)*acos(.45)/17)
			var lo=0.
			var hi=float(d)
			if x.land.clear(origin,origin+dir*hi):lo=hi
			else:
				for n in 9:
					var v=(lo+hi)*.5
					if x.land.clear(origin,origin+dir*v):lo=v
					else:hi=v
			var tip=origin+dir*maxf(0,lo-.08)
			var point=x.land.point(tip,.09)
			if point.y< -1.6:point.y=x.land.height(origin)+.09
			rays.append(point)
		if fans.size()>210:fans.clear()
		fans[key]=rays
	var start=cam.screen(origin,.1)
	var old=start
	for point in fans[key]:
		var next=cam.unproject_position(point)
		if old!=start:
			if absf((old-start).cross(next-start))>1.:
				draw_colored_polygon(PackedVector2Array([start,old,next]),Color(col,.085))
			line(old,next,Color(col,.49),1.25)
		else:line(start,next,Color(col,.58),1.6)
		old=next
	line(start,old,Color(col,.58),1.6)
	heading_arrow(cam.screen(origin+face*1.1,.14),cam.screen(origin+face*3.2,.15),col,2.1)

func flag_post(p,face,col,number):
	var atp=cam.screen(p)
	if not within(atp,20):return
	var top=cam.screen(p,2.25)
	line(atp,top,BG,4)
	line(atp,top,col,2)
	draw_colored_polygon(PackedVector2Array([top,top+Vector2(24,7),top+Vector2(0,15)]),col)
	ring(atp,10,col)
	dot(top-Vector2(0,13),11,BG)
	mid(top-Vector2(0,8),str(number),15,col)
	heading_arrow(atp,cam.screen(p+face*2.),col,1.8)

func assignments():
	var s=x.s
	var display=s.phase=="ready" or (game.preview and s.phase in ["out","recon"])
	if display:
		var points=x.waypoints(L.HOME,x.mine(),false)
		var prev=L.HOME
		var path=[]
		for q in points:
			path.append_array(x.land.route(prev,q))
			prev=q
		trace_path(L.HOME,path,BRASS)
	for u in x.people:
		if not x.alive(u):continue
		if not u.path.is_empty() and (game.sel==u.id or (game.sel<0 and (u.id==0 or u.job in ["post","scout","aid"]))):
			trace_path(u.p,u.path,Color(TEAM[u.id],.83))
	var line=x.posts()
	for i in line:
		var u=x.people[i]
		var post=line[i]
		var col=SKY if post.scout else MINT
		if not x.alive(u):continue
		if display or (u.job in ["post","scout"] and not u.path.is_empty() and u.fallback<=0):flag_post(post.p,post.face,col,i+1)
		if display or (u.job in ["post","scout"] and u.path.is_empty()):
			var range_m=60*(1 if u.xp else .78)*(1.-u.tired/230000.)*(1 if s.lamp else .87)
			view_fan(post.p if display else u.p,post.face if display else u.face,roundi(range_m),col)
	if game.placing!="" and within(mouse,14):
		var hit=cam.ground(mouse)
		var p=game.origin if game.origin!=Vector2.ZERO else hit
		var face=p.direction_to(hit) if game.origin!=Vector2.ZERO else Vector2.UP
		if x.land.open(p):
			var u=x.people[game.sel]
			var c=x.mine() if s.phase=="ready" else x.watch.centre(x)
			var channel=u.channel if u.channel>=0 else s.call
			var works=x.watch.linked(x,{"p":p},c,channel)
			var col=BRASS if works else RED
			view_fan(p,face,60 if u.xp else 47,col)
			ground_ring(p,1.33,col,2)
			draw_dashed_line(cam.screen(c,.5),cam.screen(p,.5),col,1.65,7)
			if game.origin!=Vector2.ZERO:heading_arrow(cam.screen(p,.11),mouse,col)
			small_tag(mouse+Vector2(0,37),("Связь есть" if works else "Вне связи")+" · %d м"%roundi(c.distance_to(p)),col)
		else:
			ring(mouse,15,RED,2)
			small_tag(mouse+Vector2(0,36),"Здесь проход закрыт",RED)

func badge_pos(raw):
	var p=raw
	for i in 12:
		if not badges.any(func(q):return absf(p.x-q.x)<36 and absf(p.y-q.y)<28):break
		p=raw+Vector2.from_angle(i*2.39)*sqrt(840.*(i+1))
	badges.append(p)
	if p.distance_to(raw)>10:line(raw,p,Color(TEXT,.55),1)
	return p

func people():
	var s=x.s
	badges.clear()
	for u in x.people:
		if u.lost:continue
		var p=at(u,.085)
		if not within(p,150):continue
		var col=RED if u.hp<=0 else TEAM[u.id]
		var picked=game.sel<0 or game.sel==u.id
		var feet=game.rigs.at(u)
		var flat=Vector2(feet.x,feet.z)
		if picked:
			ground_ring(flat,.75,Color(BG,.69),3.7)
			ground_ring(flat,.75,Color(col,.86 if game.sel<0 else 1.),1.8 if game.sel<0 else 2.65)
		if u.risk>s.t:ground_ring(flat,9.,SKY if u.wall_from<=s.t else PALE,2.75,52)
		var q=badge_pos(at(u,2.35 if u.hp>0 else 1.36)-Vector2(0,9))
		dot(q,12,BG)
		ring(q,11,col,1.75)
		mid(q+Vector2(0,5),str(u.id+1) if u.hp>0 else "+",15,col)
		if u.hp<u.max or s.phase=="fight":
			rect(Rect2(q-Vector2(20,19),Vector2(40,6)),BG)
			rect(Rect2(q-Vector2(19,18),Vector2(38*u.hp/u.max,4)),RED if u.wound else MINT)
		if game.sel==u.id or p.distance_to(mouse)<29:
			small_tag(q+Vector2(0,-37),u.name+" · "+JOB.get(u.job,""),col,15)

func marks():
	for f in x.s.signs:
		var p=cam.screen(f.p,.15)
		if not within(p,0):continue
		var dir=p.direction_to(cam.screen(f.p+f.dir,.15))
		for j in 4:
			var q=p+dir*(j-2)*6+dir.orthogonal()*(2.5 if j%2 else -2.5)
			line(q,q+dir*3,BRASS,2.8)
		if mouse.distance_to(p)<24:small_tag(p-Vector2(0,26),"%s · след до %d мин"%[f.from,1+int((f.age+x.s.t-f.at)/60)],BRASS)
	for r in x.s.reports.values():
		var age=x.s.t-r.at
		if age>120:continue
		var g=x.find_pack(r.id)
		if not g or g.hp<=0:continue
		var seen=x.known(g)
		var col=RED if r.urgent or seen and g.kind!=3 else BRASS
		var p=at(g,.06) if seen else cam.screen(r.p,.16)
		if not within(p,-20):
			if r.urgent and age<18:
				var bound=p.clamp(FIELD.position+Vector2(34,32),FIELD.end-Vector2(34,32))
				var v=bound.direction_to(p)
				dot(bound,15,BG)
				heading_arrow(bound-v*8,bound+v*9,RED,2)
			continue
		if not seen:
			ring(p,clampf(age*.61+11,15,46),Color(col,.68))
			dot(p,11,INK)
			mid(p+Vector2(0,6),"?",17,col)
			if r.id==x.s.alert_id or p.distance_to(mouse)<30:small_tag(p-Vector2(0,34),r.title+" · %d с"%age,col)
			continue
		var a=game.rigs.at(g)
		ground_ring(Vector2(a.x,a.z),.96,Color(INK,.84),4)
		ground_ring(Vector2(a.x,a.z),.96,col,2)
		if game.aim==g.id:ground_ring(g.p,1.25,BRASS,2.)
		var b=badge_pos(at(g,1.94)-Vector2(0,9))
		rect(Rect2(b-Vector2(21,3),Vector2(42,7)),BG)
		rect(Rect2(b-Vector2(20,2),Vector2(40*g.hp/g.full,5)),col)
		jewel(b-Vector2(0,12),7,col)
		if g.bite>=0 and x.alive(x.people[g.bite]):
			var q=at(x.people[g.bite],.65)
			heading_arrow(at(g,1.),q,RED,2)
			ring(q,17,RED,2)
		if g.stun>x.s.t or g.pin>x.s.t:ring(b,17,PURPLE,2)
		if game.aim==g.id or p.distance_to(mouse)<36 or (r.id==x.s.alert_id and x.s.paused and x.s.phase!="fight"):
			small_tag(b-Vector2(0,40),r.title+" · %d"%g.hp,col)
	for f in x.s.effects:
		var col=RED if f[3]=="hurt" else (PURPLE if f[3]=="magic" else MINT)
		var a=cam.screen(f[1],1.28)
		var b=cam.screen(f[2],.96)
		line(a,b,Color(BG,.8),4.6)
		line(a,b,col,2.35)
		dot(b,4,col)
		var n=float(f[0]-x.s.t)
		var offset=b-Vector2(780,450)
		var place=badge_pos(b+Vector2(52. if offset.x>0 else -52.,-26+(n-2)*13))
		small_tag(place,"−"+str(f[4]),col,15)

func cues():
	var s=x.s
	if within(cam.screen(L.HOME),50):
		var q=cam.screen(L.HOME+Vector2(-4.37,7.88),.69)
		if within(q,-20):small_tag(q,"Вход   R",BRASS,16)
	for j in 3:
		var p=cam.screen(L.SITES[j],2.65)
		if not within(p,40):continue
		if p.distance_to(mouse)<75 or s.phase=="ready" or j!=s.site or s.phase in ["out","back"]:
			small_tag(p-Vector2(0,24),L.NAMES[j],BRASS if j==s.site else PALE,17)
	if game.preview or s.phase=="ready":
		for item in [[x.wild.NEST_POINT,"Вероятная кладка"],[x.wild.AMBUSH_POINT,"Место засады"],[x.wild.DEN_POINT,"Лежка?"]]:
			var p=cam.screen(item[0],1.8)
			if within(p,-25):small_tag(p,item[1],RED,15)
	if s.phase=="hide":ground_ring(s.rally,4.2,Color(MINT,.64),1.7)
