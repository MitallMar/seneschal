extends "res://canvas.gd"
## Fixed base plate, drawn once at 2.2 logical pixels per metre.
const SCALE=2.2
var rng=RandomNumberGenerator.new()
func ellipse(p,r:Vector2,n=18,roughness=.12):
	var pts=PackedVector2Array()
	for i in n:
		pts.append(p+Vector2.from_angle(i*TAU/n)*r*rng.randf_range(1-roughness,1+roughness))
	return pts

func edge(r,offset):
	var pts=PackedVector2Array()
	for k in 4:
		var a=[r.position,Vector2(r.end.x,r.position.y),r.end,Vector2(r.position.x,r.end.y)][k]
		var b=[Vector2(r.end.x,r.position.y),r.end,Vector2(r.position.x,r.end.y),r.position][k]
		var count=ceili(a.distance_to(b)/9)
		for j in count:
			pts.append(a.lerp(b,float(j)/count)+Vector2.from_angle(k*PI/2-PI/2)*rng.randf_range(-offset,offset))
	return pts

func rock(r):
	var base=Rect2(r.position*SCALE,r.size*SCALE)
	for i in range(4,0,-1):
		var outside=edge(base.grow(i*3),1.6)
		draw_polyline(outside+PackedVector2Array([outside[0]]),Color("abac8860") if i==1 else Color("76968b32"),.84,true)
	var pts=edge(base,1.8)
	draw_colored_polygon(pts,Color("111e23"))
	draw_polyline(pts+PackedVector2Array([pts[0]]),Color("71837b"),1.6,true)
	for j in pts.size():
		var a=pts[j]
		var b=pts[(j+1)%pts.size()]
		var v=(a+b)*.5
		var vert=v+v.direction_to(base.get_center())*rng.randf_range(4,15)
		var colour=Color("5b746d") if b.x>a.x else Color("24383d")
		draw_colored_polygon(PackedVector2Array([a,b,vert]),colour.darkened(rng.randf()*.46))
		if j%2==0:
			line(a,a+a.direction_to(base.get_center())*9,Color("53635b"),.85)
		if j%3==0:
			dot(a+base.get_center().direction_to(a)*6,1.55,Color("898d71"))
	for j in int(base.get_area()/200):
		var p=base.position+Vector2(rng.randf(),rng.randf())*base.size
		var v=Vector2(4,-4)
		if base.has_point(p+v):line(p,p+v,Color("475d5944"))

func _draw():
	rng.seed=1234
	rect(Rect2(0,0,1056,616),Color("293836"))
	for i in 200:
		var p=Vector2(rng.randf()*1056,rng.randf()*616)
		draw_colored_polygon(ellipse(p,Vector2(72,40)),Color("8b835411") if i%2 else Color("0d202415"))
	for x in 24:line(Vector2(44*x,0),Vector2(44*x,616),Color("aeebca10"))
	for y in 14:line(Vector2(0,44*y),Vector2(1056,44*y),Color("aeebca10"))
	for i in 2200:
		var p=Vector2(rng.randf()*1056,rng.randf()*616)
		line(p,p+Vector2(rng.randf_range(1,4),rng.randf_range(-2,1)),Color("d6c49c38") if i%2 else Color("081a2177"),1)
	for p in L.WATER:
		var at=p*SCALE
		for j in 3:
			var pts=ellipse(at,Vector2(30,18)*(1-j*.22),20,.18)
			draw_colored_polygon(pts,[Color("153139"),Color("23545c"),Color("42838a")][j])
			draw_polyline(pts+PackedVector2Array([pts[0]]),Color("80cdc88a"),.85,true)
		for i in 4:
			var q=at+Vector2(rng.randf_range(-15,8),rng.randf_range(-8,8))
			line(q,q+Vector2(9,0),MINT,.7)
	for p in L.FEED:
		for i in 35:
			var at=p*SCALE+Vector2.from_angle(i*2.7)*rng.randf_range(2,27)
			draw_colored_polygon(ellipse(at,Vector2(5,3),6),Color("64815d").darkened(rng.randf()*.38))
			line(at+Vector2.LEFT*2,at+Vector2(2,-3),Color("a7b2749a"))
	for r in L.ROCKS:rock(r)
	for p in L.SITES:
		for i in 8:
			var at=p*SCALE+Vector2.from_angle(i*2.4)*rng.randf_range(6,18)
			jewel(at,6,Color("4e867f"))
			jewel(at+Vector2(1,-2),3,MINT)
