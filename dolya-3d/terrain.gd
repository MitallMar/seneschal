extends Node3D
const Field=preload("res://field.gd")
const Shore=preload("res://shore.gd")
var shore:Shore
var geology:=preload("res://geology.gd").new()
var base:Array
var variants:Dictionary={}
var style:=7
var bank:=preload("res://bank.gd").new()

func change_style(id:int):
	style=id
	if not variants.has(id):
		var t:=Time.get_ticks_msec()
		var result:=bank.generate(self,id,base) if id>=4 else geology.generate(self,id,base)
		print("Geology ",id," ms ",Time.get_ticks_msec()-t," edges ",geology.edges.size())
		variants[id]=result
	$Relief.mesh=variants[id]
	$Relief.material_override.set_shader_parameter("geology",id!=0)
	$Relief.material_override.set_shader_parameter("bank",id>=4)
	$Relief.material_override.set_shader_parameter("contact",bank.masks.get(id))

const N=Field.N
const S=Field.STEP
const STRIDE=N+1
var field:Field
var noise:=FastNoiseLite.new()
var knots:=PackedVector3Array()
var depths:=PackedInt32Array()
var land:=SurfaceTool.new()
var lake:=SurfaceTool.new()
var barriers:=PackedVector2Array()
var lines:MeshInstance3D

func build(f:Field):
	field=f
	shore=Shore.new(f)
	noise.seed=f.seed_value
	noise.frequency=.037
	noise.fractal_octaves=3
	land.begin(Mesh.PRIMITIVE_TRIANGLES)
	lake.begin(Mesh.PRIMITIVE_TRIANGLES)
	geology.setup(f.seed_value)
	_prepare()
	for z in N:
		for x in N:
			var k:=z*STRIDE+x
			var t:=f.tile(x,z)
			var a:=_point(k,t)
			var b:=_point(k+1,t)
			var c:=_point(k+STRIDE+1,t)
			var d:=_point(k+STRIDE,t)
			var st:=lake if t==2 else land
			if t==2 and f.passages:
				# Encode a single palette per basin, including its shore vertices.
				lake.set_uv(Vector2(2 if z>140 else int(x>100),0))
			_quad(st,a,b,c,d,_tint(t,k),_tint(t,k+1),_tint(t,k+STRIDE+1),_tint(t,k+STRIDE))
			if x==0: _wall(k+STRIDE,k,t,-1)
			if z==0: _wall(k,k+1,t,-1)
			var right:=f.tile(x+1,z) if x<N-1 else -1
			var down:=f.tile(x,z+1) if z<N-1 else -1
			if t!=right: _wall(k+1,k+STRIDE+1,t,right)
			if t!=down: _wall(k+STRIDE+1,k+STRIDE,t,down)
	var mat:=ShaderMaterial.new()
	mat.shader=preload("res://stone.gdshader")
	mat.set_shader_parameter("chambers",f.chambers or f.passages)
	mat.set_shader_parameter("districts",bank.zones.build(self))
	base=land.commit_to_arrays()
	land.clear()
	var relief:=MeshInstance3D.new()
	relief.name="Relief"
	relief.extra_cull_margin=34
	relief.material_override=mat
	add_child(relief)
	change_style(style)
	if f.counts[2]>0:
		var water:=ShaderMaterial.new()
		water.shader=preload("res://water.gdshader")
		_finish(lake,water,"Lake")
	add_child(shore)
	shore.build(knots)
	if has_node("Lake"): shore.shallows($Lake.material_override)
	_tracks()
	if f.passages:
		var markers=preload("res://spots.gd").new()
		add_child(markers)
		markers.build(self)

func _finish(st:SurfaceTool,mat:Material,label:String):
	var mi:=MeshInstance3D.new()
	mi.name=label
	mi.mesh=st.commit()
	mi.material_override=mat
	add_child(mi)
	st.clear()

# Distances to a change in material drive shoreline and rim shading.
func _prepare():
	for z in STRIDE:
		for x in STRIDE:
			var t:=field.tile(x,z)
			var edge:=t!=field.tile(x-1,z) or t!=field.tile(x,z-1) or t!=field.tile(x-1,z-1)
			var p:=Vector2(x,z)
			var q:=p+Vector2(field.origin)
			var j:=Vector2(noise.get_noise_2dv(q*17),noise.get_noise_2dv(-q*13))*0.28
			if edge:
				var dv:=Vector2.ZERO
				if field.tile(x,z)!=field.tile(x,z-1): dv.x+=1
				if field.tile(x,z)!=field.tile(x-1,z): dv.y+=1
				# Round corners using the two incident boundary directions.
				if field.tile(x-1,z)!=field.tile(x-1,z-1): dv.x-=1
				if field.tile(x,z-1)!=field.tile(x-1,z-1): dv.y-=1
				j+=dv*.205
			if field.offsets.has(z*STRIDE+x): j=field.offsets[z*STRIDE+x]
			j=j.clamp(Vector2(-.24,-.24),Vector2(.24,.24))
			if x==0 or x==N: j.x=0
			if z==0 or z==N: j.y=0
			var v:=(p+j)*S
			knots.append(Vector3(v.x,noise.get_noise_2dv(q),v.y))
			depths.append(0 if edge else 12)
	for k in depths.size():
		if k%STRIDE: depths[k]=mini(depths[k],depths[k-1]+1)
		if k>=STRIDE: depths[k]=mini(depths[k],depths[k-STRIDE]+1)
	for k in range(depths.size()-1,-1,-1):
		if k%STRIDE<N: depths[k]=mini(depths[k],depths[k+1]+1)
		if k+STRIDE<depths.size(): depths[k]=mini(depths[k],depths[k+STRIDE]+1)

func _point(k:int,t:int)->Vector3:
	var p:=knots[k]
	var h:=p.y
	var dist:=float(depths[k])
	match t:
		0: p.y=5.8+minf(dist,6)*1.2+4*h+noise.get_noise_2d(p.x*6,p.z*6)*1.5
		1: p.y=.45+h*minf(2.1,.38+.32*dist)
		2: p.y=-.28
		3: p.y=-12.0+2*h
		4: p.y=-26.0
		_: p.y=-29.0
	return p

func _tint(t:int,k:int)->Color:
	var h:=knots[k].y
	var d:=float(depths[k])
	match t:
		0: return Color(Color("73818b").lerp(Color("253444"),minf(d/9,1))*(1+h*.35),0)
		1:
			var ground:=Color("93816e").lerp(Color("dfc9a0"),clampf(.42+h*.48+d*.043,0,1))
			return ground.lerp(Color("58443a"),.47*(1.-smoothstep(0.,1.65,d)))
		2: return Color(exp(-d*.51),0,0)
		3: return Color("563a35").lerp(Color("241e27"),minf(1,d/5))
	return Color("100f1c")

func _wall(i:int,j:int,t:int,u:int):
	var a:=_point(i,t)
	var b:=_point(j,t)
	var d:=_point(i,u)
	var c:=_point(j,u)
	if a.y<d.y:
		_wall(j,i,u,t)
		return
	var color:=Color("867566")
	if u==3: color=Color("b66e47")
	if u==4: color=Color("73608b")
	if u==-1: color=Color("37404b")
	if (field.chambers or field.passages) and t==1 and u in [3,4]:
		var rim:=Color("ad8762") if u==3 else Color("69788b")
		var low:=Color("291e20") if u==3 else Color("101624")
		_quad(land,b,a,d,c,rim,rim,low,low)
		return
	if t==0 and u!=-1:
		barriers.append(Vector2(a.x,a.z))
		barriers.append(Vector2(b.x,b.z))
		if u in [1,2]: shore.wall(a,b,c,d,u==2)
		geology.edges.append(Vector3i(i,j,u))
		return
	_plain(land,a,b,c,d,color,t)

func _plain(st:SurfaceTool,a:Vector3,b:Vector3,c:Vector3,d:Vector3,color:Color,t:int):
	var prev_a:=a
	var prev_b:=b
	var prev_color:=color
	if t==0: prev_color.a=0
	for weight in [.18,.43,.48,.77,1.0]:
		var next_a:=a.lerp(d,weight)
		var next_b:=b.lerp(c,weight)
		var shade:=color.lerp(Color("171828"),weight*.93)
		if weight==.48: shade*=.64
		shade.a=weight if t==0 else 1.0
		_quad(st,prev_b,prev_a,next_a,next_b,prev_color,prev_color,shade,shade)
		prev_a=next_a
		prev_b=next_b
		prev_color=shade

func _quad(st:SurfaceTool,a:Vector3,b:Vector3,c:Vector3,d:Vector3,ca:Color,cb:Color,cc:Color,cd:Color):
	_tri(st,a,b,c,ca,cb,cc)
	_tri(st,a,c,d,ca,cc,cd)

func _tri(st:SurfaceTool,a:Vector3,b:Vector3,c:Vector3,ca:Color,cb:Color,cc:Color):
	var normal:=(c-a).cross(b-a).normalized()
	st.set_normal(normal)
	st.set_color(ca)
	st.add_vertex(a)
	st.set_color(cb)
	st.add_vertex(b)
	st.set_color(cc)
	st.add_vertex(c)

# Project the centre onto the same diagonal used to triangulate the floor.
func _on_floor(p:Vector3)->Vector3:
	var k:=int(p.x/S)+STRIDE*int(p.z/S)
	var a:=_point(k,1)
	var c:=_point(k+STRIDE+1,1)
	for b in [_point(k+1,1),_point(k+STRIDE,1)]:
		var w:=Geometry3D.get_triangle_barycentric_coords(
			Vector3(p.x,0,p.z),Vector3(a.x,0,a.z),Vector3(b.x,0,b.z),Vector3(c.x,0,c.z))
		if w.y>=-.00001:
			p.y=w.x*a.y+w.y*b.y+w.z*c.y+.045
			return p
	return p

func _tracks():
	if field.tracks.size()!=2 or field.tracks[0].size()<2 or field.tracks[1].size()<2: return
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for n in field.tracks.size():
		var track:=field.tracks[n]
		var col:=Color("fff47a") if n==0 else Color("75ffff")
		for i in range(1,track.size()):
			var a:=_on_floor(track[i-1])
			var b:=_on_floor(track[i])
			if a.distance_to(b)>4: continue
			var side:=(b-a).cross(Vector3.UP).normalized()*.44
			_quad(st,a-side,b-side,b+side,a+side,col,col,col,col)
	var mat:=StandardMaterial3D.new()
	mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo=true
	mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	mat.no_depth_test=true
	mat.render_priority=2
	lines=MeshInstance3D.new()
	lines.mesh=st.commit()
	lines.material_override=mat
	lines.visible=false
	add_child(lines)
