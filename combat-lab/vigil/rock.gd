extends Node3D
## Draw the very triangles sampled underfoot. Edges between dry and solid
## cells are the collision and line-of-sight boundaries used by land.gd.
const L=preload("res://land.gd")
var terrain=ShaderMaterial.new()
var water=ShaderMaterial.new()
var floor_mesh=SurfaceTool.new()
var bank=SurfaceTool.new()
var pond=SurfaceTool.new()
var rubble=SurfaceTool.new()
var rng=RandomNumberGenerator.new()
var land
var tops=PackedVector3Array()
var sole=PackedVector3Array()
var low=PackedVector3Array()
var pools=PackedVector3Array()
var floor_col=PackedColorArray()
var rock_col=PackedColorArray()
var water_col=PackedColorArray()
var chunks=0

func make(lab):
	land=lab
	rng.seed=3417
	terrain.shader=preload("res://rock.gdshader")
	water.shader=preload("res://flood.gdshader")
	for st in [floor_mesh,bank,pond,rubble]:
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in land.knots.size():
		var p=land._point(k,1)
		var d=land.depths[k]
		var n=land.knots[k].y
		var r=land._point(k,0)
		# A cutaway at the outer edge leaves units near the south wall visible.
		r.y=2.45+(r.y-5.8)*.39+minf(d,3.)*.52
		r.y=maxf(1.95+p.y,r.y)
		sole.append(p)
		tops.append(r)
		low.append(Vector3(p.x,-12.+n,p.z))
		pools.append(Vector3(p.x,-.32,p.z))
		var soil=Color("53555a").lerp(Color("998673"),clampf(.23+n*.42+d*.08,.05,.79))
		soil=soil.lerp(Color("44545b"),.52*(1.-smoothstep(.0,1.9,d)))
		floor_col.append(Color(soil.srgb_to_linear(),0))
		var tint=Color("637981").lerp(Color("24354a"),clampf(d*.18,0,.9))
		rock_col.append(Color(tint.lightened(maxf(0,n*.09)).srgb_to_linear(),1))
		water_col.append(Color(exp(-float(d)*.56),0,0))
	for y in L.N:
		for x in L.N:
			var k=y*L.STRIDE+x
			var t=land.field.tile(x,y)
			match t:
				0:face(bank,tops,k,rock_col)
				1:
					face(floor_mesh,sole,k,floor_col)
					if x<100 and y>=83 and rng.randf()<.17:
						var pos=Vector2(x+rng.randf(),y+rng.randf())*L.S
						if land.open(pos):
							scree(land.point(pos),rng.randf_range(.04,.21))
				2:face(pond,pools,k,water_col)
				_:
					var v=Vector3(0,-14,0) if t==4 else Vector3.ZERO
					quad(bank,low[k]+v,low[k+1]+v,low[k+L.STRIDE+1]+v,low[k+L.STRIDE]+v,Color("121c26").srgb_to_linear())
	for e in land.walls:rim(e)
	draw_mesh(floor_mesh,"Сухой пол",terrain,false)
	draw_mesh(bank,"Кромка и стены",terrain,true)
	draw_mesh(pond,"Вода",water,false)
	draw_mesh(rubble,"Осыпь",terrain,true)

func draw_mesh(st,title,mat,shadow):
	var o=MeshInstance3D.new()
	o.name=title
	o.mesh=st.commit()
	o.material_override=mat
	o.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(o)
	st.clear()

func face(st,v,k,colors):
	var b=k+1
	var c=k+L.STRIDE+1
	var d=k+L.STRIDE
	tri(st,v[k],v[b],v[c],colors[k],colors[b],colors[c])
	tri(st,v[k],v[c],v[d],colors[k],colors[c],colors[d])

func tri(st,a,b,c,one,two,three):
	var n=(c-a).cross(b-a).normalized()
	st.set_normal(n)
	st.set_color(one)
	st.add_vertex(a)
	st.set_color(two)
	st.add_vertex(b)
	st.set_color(three)
	st.add_vertex(c)

func quad(st,a,b,c,d,col):
	tri(st,a,b,c,col,col,col)
	var alt=col.darkened(.042)
	tri(st,a,c,d,alt,alt,alt)

func edge(k,t):
	match t:
		0:return tops[k]
		1:return sole[k]
		2:return pools[k]
		4:return low[k]-Vector3.UP*14
	return low[k]

func rim(e):
	var a=edge(e[4],e[6])
	var b=edge(e[5],e[6])
	var c=edge(e[5],e[7])
	var d=edge(e[4],e[7])
	var tint=Color("586775").lerp(Color("8e7666"),rng.randf()*.72) if e[2] else Color("534b51")
	var normal=(d-a).cross(b-a).normalized()
	var amp=.28 if e[2] else .18
	var levels=[0.,.16,.22,.52,.73,.77,.94,1.]
	var bands=[.71,.32,1.,.81,.44,1.,.7]
	var p=a
	var q=b
	for j in range(1,levels.size()):
		var h=levels[j]
		var col=tint.srgb_to_linear()*bands[j-1]
		col.a=1.
		var r=b.lerp(c,h)
		var s=a.lerp(d,h)
		# Constant cross section at cell joins, facets only inside a band.
		var m=(p+q+r+s)*.25+normal*(rng.randf_range(-.4,.72)*amp)
		tri(bank,p,q,m,col,col,col)
		tri(bank,q,r,m,col,col,col)
		tri(bank,r,s,m,col,col,col)
		tri(bank,s,p,m,col,col,col)
		p=s
		q=r
	if not e[3] or not e[2]:return
	var foot_a=sole[e[4]]
	var foot_b=sole[e[5]]
	if foot_a.x>244 or foot_a.z<180:return
	var inside=Vector3(foot_a.z-foot_b.z,0,foot_b.x-foot_a.x).normalized()
	if e[6]!=0:inside=-inside
	# Rock shelves stay on the solid side of the navigable edge.
	for j in 3:
		var ratio=(float(j)+.5)/3.
		var bed=foot_a.lerp(foot_b,ratio)
		var cap=tops[e[4]].lerp(tops[e[5]],ratio)
		var r=rng.randf_range(.27,.75)
		var side=bed.lerp(cap,rng.randf_range(.48,.84))+inside*r*.52
		shard(side,r,rng.randf_range(.28,1.18),Color("677683").lerp(Color("4a565e"),rng.randf()).srgb_to_linear())
		if j==1:
			var size=rng.randf_range(.7,1.53)
			shard(cap+inside*size*.86-Vector3.UP*.38,size,rng.randf_range(.7,2.1),Color("56697a").srgb_to_linear())
	for i in 4:
		var at=foot_a.lerp(foot_b,rng.randf())
		scree(at,rng.randf_range(.08,.38))
	if rng.randf()<.23:
		var at=foot_a.lerp(foot_b,.57)
		var outward=normal*.17
		shard(at+outward,.19,.61+absf(normal.z)*.58,Color("81939c").srgb_to_linear())

func scree(p,r):
	shard(p,r,r*rng.randf_range(.4,1.07),Color("736d65").lerp(Color("485d69"),rng.randf()).srgb_to_linear())

func shard(p,r,h,col):
	var skew=Vector3(r*.26,0,r*.17)
	var apex=p+skew+Vector3.UP*h
	var end=[]
	var n=5
	var yaw=rng.randf()
	for i in n:
		var a=TAU*i/n+yaw
		end.append(p+Vector3(cos(a)*r,-.08,sin(a)*r)*rng.randf_range(.8,1.27))
	for i in n:
		var a=end[i]
		var b=end[(i+1)%n]
		var s=apex.lerp(a,.26)
		var t=apex.lerp(b,.26)
		quad(rubble,a,b,t,s,col.darkened(.22))
		tri(rubble,s,t,apex,col,col,col)
	chunks+=1

func update_eyes(people,lit,seconds):
	var eyes=PackedVector3Array()
	for u in people:eyes.append(land.point(u.p) if not u.lost and u.hp>0 else Vector3(-200,0,-200))
	terrain.set_shader_parameter("eyes",eyes)
	terrain.set_shader_parameter("lantern",lit)
	terrain.set_shader_parameter("light_range",33. if lit else 18.)
	water.set_shader_parameter("time_s",float(seconds))
