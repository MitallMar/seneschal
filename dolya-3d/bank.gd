extends RefCounted
# Subdivide the two original triangles of each solid tile. All new sheets
# share these horizontal coordinates, including the midpoints of the rim.
const N=200
const W=2*N+1
const S=1.25
const SIZE=W*W
var zones:=preload("res://zones.gd").new()
var points:=PackedVector3Array()
var faces:=PackedInt32Array()
var distance:=PackedFloat32Array()
var reserve:=PackedFloat32Array()
var rim:=PackedFloat32Array()
var active:=PackedByteArray()
var solid_rim:=PackedInt32Array()
var shape:=FastNoiseLite.new()
var detail:=FastNoiseLite.new()
var surface:SurfaceTool
var slide:=false
var stones:=0
const RES=3072
var shadow:Image
var masks:Dictionary={}
var rng:=RandomNumberGenerator.new()
var cavity:=PackedFloat32Array()
var upper:=PackedVector3Array()
var under:=PackedVector3Array()
var toe:=PackedVector3Array()
var pigment:=PackedColorArray()
var scree:=PackedFloat32Array()
var floor_mesh:Array
var seed_value:int
var origin:Vector2

func idx(k:int)->int:
	return 2*(k%201)+2*W*floori(float(k)/201.)

func prepare(world,base:Array):
	slide=world.field.chambers or world.field.passages
	seed_value=world.field.seed_value
	origin=Vector2(world.field.origin)*2.5
	shape.seed=seed_value
	shape.frequency=.019
	shape.fractal_octaves=2
	detail.seed=seed_value+381
	detail.frequency=.125
	detail.fractal_octaves=2
	for a in [points,distance,reserve,rim,active,upper,under,toe,pigment,scree,cavity]: a.resize(SIZE)
	distance.fill(25.)
	# Preserve the floor, lake banks, and the exposed sides of pits exactly.
	var verts:PackedVector3Array=base[Mesh.ARRAY_VERTEX]
	var colors:PackedColorArray=base[Mesh.ARRAY_COLOR]
	var normals:PackedVector3Array=base[Mesh.ARRAY_NORMAL]
	var keep:=SurfaceTool.new()
	keep.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in range(0,verts.size(),3):
		if minf(colors[k].a,minf(colors[k+1].a,colors[k+2].a))<.999: continue
		for j in 3:
			keep.set_normal(normals[k+j])
			keep.set_color(colors[k+j])
			keep.add_vertex(verts[k+j])
	floor_mesh=keep.commit_to_arrays()
	for z in N:
		for x in N:
			if world.field.tile(x,z)!=0: continue
			var k:=x+z*201
			var v:=idx(k)
			var a:Vector3=world.knots[k]
			var b:Vector3=world.knots[k+1]
			var c:Vector3=world.knots[k+202]
			var d:Vector3=world.knots[k+201]
			points[v]=a
			points[v+1]=(a+b)*.5
			points[v+2]=b
			points[v+W]=(a+d)*.5
			points[v+W+1]=(a+c)*.5
			points[v+W+2]=(b+c)*.5
			points[v+2*W]=d
			points[v+2*W+1]=(d+c)*.5
			points[v+2*W+2]=c
			for i in [v,v+1,v+W,v+W+1]:
				faces.append_array(PackedInt32Array([i,i+1,i+W+1,i,i+W+1,i+W]))
			if x==0: solid_rim.append_array(PackedInt32Array([v+2*W,v]))
			if z==0: solid_rim.append_array(PackedInt32Array([v,v+2]))
			if x==N-1: solid_rim.append_array(PackedInt32Array([v+2,v+2+2*W]))
			if z==N-1: solid_rim.append_array(PackedInt32Array([v+2+2*W,v+2*W]))
	for i in faces: active[i]=1
	for e in world.geology.edges:
		var a:=idx(e.x)
		var b:=idx(e.y)
		for j in [a,(a+b)/2,b]:
			distance[j]=0.
			rim[j]=maxf(rim[j],.45+.38*points[j].y)
	_distances()

# Chamfer distance on the half-cell grid. Propagate a decaying maximum from
# the interior only through solid samples, so thin dividers retain a spine.
func _distances():
	for direction in [1,-1]:
		for t in SIZE:
			var i:int=t if direction==1 else SIZE-1-t
			if not active[i] or i%W==0 or i%W==W-1 or i<W or i>=SIZE-W: continue
			var j:int=i-direction*W
			distance[i]=minf(distance[i],minf(S+minf(distance[i-direction],distance[j]),
				1.414214*S+minf(distance[j-1],distance[j+1])))
	# The map cut itself is not a geological boundary.
	for i in SIZE:
		if not active[i]: continue
		if i%W==0 or i%W==W-1 or i<W or i>=SIZE-W:
			var x:=clampi(i%W,1,W-2)
			var z:=clampi(floori(float(i)/W),1,W-2)
			distance[i]=minf(distance[i],distance[z*W+x]+S)
		reserve[i]=minf(13.,distance[i])
	for direction in [1,-1,1,-1]:
		for t in SIZE:
			var i:int=t if direction==1 else SIZE-1-t
			if not active[i] or distance[i]==0.: continue
			var j:int=i+direction
			if j>=0 and j<SIZE and abs(j%W-i%W)==1 and active[j]:
				reserve[j]=maxf(reserve[j],reserve[i]-.43*S)
			j=i+direction*W
			if j>=0 and j<SIZE and active[j]:
				reserve[j]=maxf(reserve[j],reserve[i]-.43*S)

	# At an outside corner both cardinal neighbours may be on the rim.
	# Share the estimate diagonally through each solid half-cell.
	for k in range(0,faces.size(),6):
		var i:=faces[k]
		for a in [i,i+1]:
			var b:int=2*i+W+1-a
			var radius:=maxf(reserve[a],reserve[b])-.43*S*1.414214
			reserve[a]=maxf(reserve[a],radius)
			reserve[b]=maxf(reserve[b],radius)
	# Average along the rim itself, never through an intervening passage.
	for pass_id in 3:
		var old:=reserve.duplicate()
		for i in SIZE:
			if not active[i] or distance[i]>0.: continue
			var r:=old[i]*2.
			var count:=2
			for j in [i-1,i+1,i-W,i+W]:
				if j<0 or j>=SIZE or abs(j%W-i%W)>1 or distance[j]!=0.: continue
				count+=1
				r+=old[j]
			reserve[i]=r/count

func _slide(p:Vector3)->float:
	if not slide: return 0.
	var q:=(Vector2(p.x,p.z)-Vector2(122,121)).rotated(-.43)
	return 1.-smoothstep(.59,1.1,(q/Vector2(45,28)).length())

func _sample(i:int,mode:int):
	var p:=points[i]
	var pos:=Vector2(p.x,p.z)+origin
	var d:=distance[i]
	var room:=smoothstep(.88,4.35,reserve[i])
	var region:=zones.at(Vector2(p.x,p.z))
	var fold:=shape.get_noise_2dv(pos*1.67+Vector2(122,57))
	var grain:=detail.get_noise_2dv(pos)
	var lip:=1. if mode==6 else 0.
	var rubble:=1. if mode==5 else 0.
	if mode==7:
		lip=smoothstep(.18,.8,region)
		rubble=smoothstep(.18,.8,-region)
	# Taper recesses at the outer cut of this lab map.
	lip*=smoothstep(0.,6.,minf(minf(p.x,500.-p.x),minf(p.z,500.-p.z)))
	var base:=rim[i] if d==0. else .45+.38*p.y
	var height:=10.6+3.3*p.y+2.7*fold+grain*.58
	var run:=minf(lerpf(2.5,16.+fold*6.,room),maxf(2.5,1.3*reserve[i]))
	var incline:=smoothstep(0.,run,d)
	var narrow:=.48*(1.-smoothstep(.65,2.43,reserve[i]))
	var slope:=lerpf(narrow,1.,incline)
	# Leave a low apron for fallen stones even on a narrow spine.
	var width:=minf(lerpf(2.6,8.2+3.8*fold,room),maxf(2.6,1.05*reserve[i]))
	var eroded:=lerpf(narrow*.28,1.,smoothstep(.45,width,d))
	var rise:=lerpf(slope,eroded,rubble)
	# Keep a continuous ridge where two opposing slopes almost meet.
	var ridge:=smoothstep(0.,1.35,d)*(.58+.14*smoothstep(1.,3.,d))
	rise=lerpf(maxf(rise,ridge),rise,smoothstep(1.45,3.8,reserve[i]))
	var fall:=rubble*_slide(p)
	height*=1.-fall*(.54+.15*grain)
	var stone:=height*rise+grain*(.23+.6*rubble)*smoothstep(0.,3.,d)
	var brow:=height*(.59+.25*smoothstep(0.,3.7,d)+.16*smoothstep(3.,11.,d))
	var cap:=base+maxf(0.,lerpf(stone,maxf(brow,stone),lip))
	# Two extra sheets turn back into the bank and meet in the throat.
	# At zero aperture both collapse onto the same line.
	var reach:=(1.15+room*(4.4+1.6*fold))*smoothstep(.0,.45,lip)
	var t:=clampf(d/maxf(.01,reach),0.,1.)
	var lift:=lip*(.42+.58*room)
	var gap:=height*lift*(.395+.085*sin(t*PI))*(1.-smoothstep(.45,1.,t))
	var lower:=base+minf((cap-base)*.47,height*(.067*t+.285*t*t*t))
	var ceiling:=minf(cap,lower+gap)
	upper[i]=Vector3(p.x,cap,p.z)
	under[i]=Vector3(p.x,ceiling,p.z)
	toe[i]=Vector3(p.x,lower,p.z)
	cavity[i]=smoothstep(.15,3.8,d)*lift
	scree[i]=rubble*(.76+.24*room)*(1.-smoothstep(1.8,width,d))
	var tint:=Color("78838b").lerp(Color("ac9983"),clampf(.27+fold*.64+rubble*.48,0.,1.))
	tint=tint.lerp(Color("3c5062"),smoothstep(4.,19.,d)*.84)
	tint=tint.lerp(Color("c3ad8b"),.6*(1.-smoothstep(.0,1.8,cap-base))*(1.-lip))
	var fan:=smoothstep(-.05,.46,detail.get_noise_2d(p.x+115.,p.z+78.))
	tint=tint.lerp(Color("906d57"),fall*.74)
	pigment[i]=Color(tint*(.98+grain*.12-.235*fan*scree[i]),0.)

# Relax isolated high vertices along narrow spines. The rim, the underside
# of a cornice and the floor stay fixed.
func _relax():
	for iteration in 3:
		var old:=upper.duplicate()
		for i in SIZE:
			if not active[i] or distance[i]==0. or distance[i]>5.: continue
			var sum:=old[i].y*2.
			var weight:=2.
			for j in [i-1,i+1,i-W,i+W]:
				if j<0 or j>=SIZE or abs(j%W-i%W)>1 or not active[j]: continue
				var w:=.16 if distance[j]==0. else 1.
				sum+=old[j].y*w
				weight+=w
			var relaxed:=lerpf(sum/weight,old[i].y,smoothstep(2.5,5.,distance[i]))
			# Do not pull the low apron up the slope when smoothing a crest.
			var apron:=scree[i]*(1.-smoothstep(1.25,2.5,distance[i]))
			relaxed=lerpf(relaxed,minf(relaxed,old[i].y),apron)
			upper[i].y=maxf(under[i].y,relaxed)

func _triangle(a:Vector3,b:Vector3,c:Vector3,ca:Color,cb:Color,cc:Color):
	if (c-a).cross(b-a).length_squared()<1e-14: return
	surface.set_color(ca)
	surface.add_vertex(a)
	surface.set_color(cb)
	surface.add_vertex(b)
	surface.set_color(cc)
	surface.add_vertex(c)

func _side(a:Vector3,b:Vector3,c:Vector3,d:Vector3,ca:Color,cb:Color,cc:Color,cd:Color):
	_triangle(b,a,d,cb,ca,cd)
	_triangle(b,d,c,cb,cd,cc)

func _edge(world,edge:Vector3i):
	var i:=idx(edge.x)
	var j:=idx(edge.y)
	var a:Vector3=world._point(edge.x,edge.z)
	var b:Vector3=world._point(edge.y,edge.z)
	var mid:=int((i+j)/2)
	for half in 2:
		var l:=i if half==0 else mid
		var r:=mid if half==0 else j
		var start:=a if half==0 else (a+b)*.5
		var end:=b if half==1 else (a+b)*.5
		var ca:=pigment[l]
		var cb:=pigment[r]
		_side(upper[l],upper[r],under[r],under[l],ca,cb,cb*.71,ca*.71)
		_side(toe[l],toe[r],end,start,ca*.73,cb*.73,cb*.46,ca*.46)

# Fragments are seated on a barycentric point of their own slope triangle.
# XZ coordinates of all fragments are tested against the actual rock contour.
func _chip(p:Vector3,n:Vector3,r:float,shade:Color):
	var x:=Vector3(n.y,-n.x,0.).normalized().rotated(n,rng.randf()*TAU)
	var z:=x.cross(n)*rng.randf_range(.57,.98)
	var top:=p+n*r*rng.randf_range(.44,.95)
	var low:=p-n*r*.53
	var ring:=PackedVector3Array()
	for i in 6:
		var angle:float=(float(i)+rng.randf_range(-.18,.18))*TAU/6.
		var v:=(x*cos(angle)+z*sin(angle))*rng.randf_range(.68,1.08)
		ring.append(p+r*(v+n*rng.randf_range(.01,.32)))
	for i in 6:
		_triangle(top,ring[i-1],ring[i],shade*1.14,shade*.82,shade*.82)
		_triangle(low,ring[i],ring[i-1],shade*.38,shade*.82,shade*.82)
	# Local contact shade follows the stone even when the party cuts the roof.
	var center:=Vector2(p.x,p.z)*(RES/500.)-Vector2(.5,.5)
	var size:=maxf(1.05,r*1.72*RES/500.)
	for y in range(maxi(0,floori(center.y-size)),mini(RES,ceili(center.y+size))):
		for ix in range(maxi(0,floori(center.x-size)),mini(RES,ceili(center.x+size))):
			var dist:=center.distance_squared_to(Vector2(ix,y))/(size*size)
			if dist>=1.: continue
			var dark:=(1.-dist)*(1.-dist)
			if dark>shadow.get_pixel(ix,y).r: shadow.set_pixel(ix,y,Color(dark,0.,0.))
	stones+=1

# The projected stone must fit inside the rock. Bound its radius by
# the closest edge of every displaced non-rock quad near the sample.
func _limit(world,pt:Vector3,r:float)->float:
	var p:=Vector2(pt.x,pt.z)
	var cell:=Vector2i(p/2.5)
	for y in range(cell.y-1,cell.y+2):
		for x in range(cell.x-1,cell.x+2):
			if x<0 or y<0 or x>=N or y>=N or world.field.tile(x,y)==0: continue
			var k:=x+201*y
			var a:Vector3=world.knots[k]
			for corner in [k+1,k+202,k+201,k]:
				var b:Vector3=world.knots[corner]
				var q:=Geometry2D.get_closest_point_to_segment(p,Vector2(a.x,a.z),Vector2(b.x,b.z))
				r=minf(r,p.distance_to(q)*.84)
				a=b
	return r

func _scatter(world):
	stones=0
	surface.set_smooth_group(1)
	surface.set_uv(Vector2(1,1))
	for k in range(0,faces.size(),3):
		var i:=faces[k]
		var j:=faces[k+1]
		var l:=faces[k+2]
		var foot:=minf(distance[i],minf(distance[j],distance[l]))<1.
		var amount:=(scree[i]+scree[j]+scree[l])/3.
		if amount<.22: continue
		var a:=upper[i]
		var b:=upper[j]
		var c:=upper[l]
		var n:=(c-a).cross(b-a).normalized()
		if n.y<.29 or (not foot and n.y<.44): continue
		var mid:=(a+b+c)/3.
		var fall:=_slide(mid)
		var fan:=smoothstep(-.05,.46,detail.get_noise_2d(mid.x+115.,mid.z+78.))
		rng.seed=hash([seed_value,i,j])
		if fall>.2 and rng.randf()<fall*.32:
			var r:=_limit(world,mid,rng.randf_range(.55,2.25)*fall)
			if r>.28:
				var col:=Color("59443c").lerp(Color("b59a79"),rng.randf())
				_chip(mid,n,r,col)
		if rng.randf()>amount*((.31 if foot else .035)+.73*fan+fall*.3): continue
		var count:=1+int((4.5 if foot else 3.)*fan*rng.randf())
		for child in count:
			var u:=rng.randf_range(.15,.72)
			var v:=rng.randf_range(.1,.94-u)
			var pt:=a*(1.-u-v)+b*u+c*v
			var radius:=.105+.57*pow(rng.randf(),1.64)
			if foot: radius+=.095
			if child>0: radius*=rng.randf_range(.43,.75)
			radius=_limit(world,pt,radius)
			if radius<.08: continue
			var shade:=pigment[i].lerp(Color("566372"),rng.randf_range(.14,.72))
			_chip(pt,n,radius,shade*rng.randf_range(.8,1.22))

func generate(world,mode:int,base:Array)->ArrayMesh:
	if points.is_empty(): prepare(world,base)
	for k in SIZE:
		if active[k]: _sample(k,mode)
	_relax()
	surface=SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_uv(Vector2(0,1))
	for k in range(0,faces.size(),3):
		var a:=faces[k]
		var b:=faces[k+1]
		var c:=faces[k+2]
		var ca:=pigment[a]
		var cb:=pigment[b]
		var cc:=pigment[c]
		_triangle(upper[a],upper[b],upper[c],ca,cb,cc)
		if under[a]!=toe[a] or under[b]!=toe[b] or under[c]!=toe[c]:
			_triangle(under[a],under[c],under[b],ca*.43,cc*.43,cb*.43)
			_triangle(toe[a],toe[b],toe[c],ca*(.77-.54*cavity[a]),cb*(.77-.54*cavity[b]),cc*(.77-.54*cavity[c]))
	for e in world.geology.edges: _edge(world,e)
	for k in range(0,solid_rim.size(),2):
		var a:=solid_rim[k]
		var b:=solid_rim[k+1]
		for i in 2:
			var x:=a+i*(b-a)/2
			var y:=x+(b-a)/2
			var p:=upper[x]
			var q:=upper[y]
			var shade:=Color("283542")
			_side(p,q,Vector3(q.x,-29,q.z),Vector3(p.x,-29,p.z),shade,shade,shade,shade)
	surface.generate_normals()
	var mesh:=ArrayMesh.new()
	if not floor_mesh[0].is_empty(): mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,floor_mesh)
	if not faces.is_empty(): surface.commit(mesh)
	if mode==5 or mode==7:
		surface.clear()
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)
		shadow=Image.create_empty(RES,RES,false,Image.FORMAT_R8)
		_scatter(world)
		shadow.generate_mipmaps()
		masks[mode]=ImageTexture.create_from_image(shadow)
		shadow=null
		if stones:
			surface.generate_normals()
			surface.commit(mesh)
		print("Fragments ",stones)
	surface.clear()
	return mesh
