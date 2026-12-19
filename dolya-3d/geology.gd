extends RefCounted
# Build the exposed face inside the adjacent solid cell. Edge orientation is
# inherited from Terrain. End columns are shared even where the contour turns.
const STEPS=4
const LEVELS=[0.,.09,.205,.226,.275,.397,.424,.47,.643,.663,.71,.83,.88,1.]
const BED=[.32,.19,.175,.332,.155,.138,.26,.117,.094,.253,.086,.055,.14,0.]
const LIGHT=[1.06,1.,.98,.49,.94,.98,.53,1.04,.93,.46,.91,.85,.63,.54]
const W=201
var edges:Array[Vector3i]=[]
var cols:Dictionary={}
var regions:=FastNoiseLite.new()
var faults:=FastNoiseLite.new()
var mode:int
var roof:Dictionary={}
var surface:=SurfaceTool.new()

func setup(seed_value:int):
	regions.seed=seed_value
	regions.frequency=.028
	regions.fractal_octaves=2
	faults.seed=seed_value+314
	faults.frequency=.42
	faults.fractal_octaves=3

func _mix(p:Vector2)->float:
	if mode==1: return 0.
	if mode==2: return 1.
	return smoothstep(-.16,.16,regions.get_noise_2dv(p))

# Which way can the end column retreat? Pin junctions between water, land
# and drops, concave corners, diagonal contacts and the cut edges of the map.
func _inward(world,k:int,u:int)->Vector3:
	var x:=k%W
	var z:=floori(float(k)/W)
	if x==0 or z==0 or x==200 or z==200: return Vector3.ZERO
	var axis:=Vector2i.ZERO
	var count:=0
	for dz in [-1,1]:
		for dx in [-1,1]:
			var t:int=world.field.tile(x+mini(dx,0),z+mini(dz,0))
			if t==0:
				count+=1
				axis+=Vector2i(dx,dz)
			elif t!=u: return Vector3.ZERO
	if count>=3 or axis==Vector2i.ZERO: return Vector3.ZERO
	axis=axis.sign()
	var a:Vector3=world.knots[k]
	var offset:Vector3=world.knots[k+axis.x+W*axis.y]-a
	offset.y=0
	return offset

func _column(top:Vector3,foot:Vector3,into:Vector3,p:Vector2)->Array:
	var pts:=PackedVector3Array()
	var colors:=PackedColorArray()
	var blend:=_mix(p)
	var fold:=regions.get_noise_2dv(p*3.1)
	var block:=faults.get_noise_2dv(p)
	var cleft:=smoothstep(.21,.56,absf(block))
	var stain:=regions.get_noise_2dv(p*1.6)
	var stone:=Color("8493a0").lerp(Color("ac9579"),smoothstep(-.44,.52,stain)*.75)
	var pitch:=fold*.218+block*.066
	for n in LEVELS.size():
		var w:float=LEVELS[n]
		var envelope:=sin(PI*w)
		var scar:=faults.get_noise_2dv(p+Vector2(w*1.6,w*3.4))
		var weight:=w+envelope*(pitch+blend*scar*.032)
		var strata:float=BED[n]+fold*.054+block*.052+scar*.034
		var split:=.103+.308*cleft+block*.124+.18*scar+.025*envelope
		var depth:=clampf(lerpf(strata,split,blend),.012,.38)
		var lum:=lerpf(LIGHT[n],1.-.38*cleft+.24*scar,blend)
		if n==0: depth=.26+block*.104
		if n==LEVELS.size()-1:
			depth=0.
			weight=1.
		elif n==LEVELS.size()-2: depth*=.69
		var pt:=top.lerp(foot,weight)+into*depth
		pts.append(pt)
		var col:=stone*(lum*(1.-.31*w))
		col.a=weight
		colors.append(col)
	return [pts,colors,blend]

func _end(world,k:int,u:int)->Array:
	var key:=k*8+u
	if not cols.has(key):
		var top:Vector3=world._point(k,0)
		var p:=Vector2(top.x,top.z)+Vector2(world.field.origin)*2.5
		var col:=_column(top,world._point(k,u),_inward(world,k,u),p)
		cols[key]=col
		roof[top]=col[0][0]
	return cols[key]

# Keep a positive area for every cap triangle. A narrow isthmus can have
# facing bevels on both edges. Retreat only where the local cap permits it.
func _fit_roof(world,base:Array):
	var tips:Dictionary={}
	for edge in edges:
		for k in [edge.x,edge.y]:
			var col:=_end(world,k,edge.z)
			var original:Vector3=world._point(k,0)
			if not original.is_equal_approx(col[0][0]): tips[original]=col
	var v:PackedVector3Array=base[Mesh.ARRAY_VERTEX]
	var cap:=PackedVector3Array()
	for i in range(0,v.size(),3):
		if not (tips.has(v[i]) or tips.has(v[i+1]) or tips.has(v[i+2])): continue
		if (v[i+2]-v[i]).cross(v[i+1]-v[i]).y>.00001:
			cap.append(v[i])
			cap.append(v[i+1])
			cap.append(v[i+2])
	for attempt in 10:
		var reduce:Dictionary={}
		for i in range(0,cap.size(),3):
			var a:=cap[i]
			var b:=cap[i+1]
			var c:=cap[i+2]
			var x:Vector3=roof.get(a,a)
			var y:Vector3=roof.get(b,b)
			var z:Vector3=roof.get(c,c)
			# The profile pass can further reduce any subset of the three offsets.
			var limit:=(c-a).cross(b-a).y*.12
			if ((z-x).cross(y-x).y<limit or (z-a).cross(y-a).y<limit
					or (z-x).cross(b-x).y<limit or (c-x).cross(y-x).y<limit
					or (z-a).cross(b-a).y<limit or (c-a).cross(y-a).y<limit
					or (c-x).cross(b-x).y<limit):
				for p in [a,b,c]:
					if tips.has(p): reduce[p]=true
		if reduce.is_empty(): return
		for p in reduce:
			roof[p]=p.lerp(roof[p],.5)
			tips[p][0][0]=roof[p]

func _profile(world,i:int,j:int,u:int)->Array:
	var left:=_end(world,i,u)
	var right:=_end(world,j,u)
	var a:Vector3=world._point(i,0)
	var b:Vector3=world._point(j,0)
	var d:Vector3=world._point(i,u)
	var c:Vector3=world._point(j,u)
	var delta:=j-i
	var inside:=delta*W if absi(delta)==1 else -signi(delta)
	var back_a:Vector3=world.knots[i+inside]
	var back_b:Vector3=world.knots[j+inside]
	var profile:=[left]
	for step in range(1,STEPS+1):
		var col:=right
		if step<STEPS:
			var t:=float(step)/STEPS
			var start:=a.lerp(b,t)
			var p:=Vector2(start.x,start.z)+Vector2(world.field.origin)*2.5
			# Narrow each row towards the middle next to a convex corner.
			var inner:Vector3=(back_b if _corner(world,i) else back_a).lerp(
				back_a if _corner(world,j) else back_b,t)
			var into:=inner-start
			into.y=0
			col=_column(start,d.lerp(c,t),into,p)
			col[0][0]=left[0][0].lerp(right[0][0],t)
		profile.append(col)
	return profile

# A deep notch on an oblique edge may fold one triangle back over the next.
# Bound the retreat using front-facing area in the plane of the original wall.
func _fit_profiles(world,profiles:Array):
	var pending:Array=range(edges.size())
	var linked:Dictionary={}
	for i in pending:
		for k in [edges[i].x,edges[i].y]:
			if not linked.has(k): linked[k]=[]
			linked[k].append(i)
	for attempt in 14:
		var reduce:Dictionary={}
		var next:Dictionary={}
		for index in pending:
			var edge:=edges[index]
			var a:Vector3=world._point(edge.x,0)
			var b:Vector3=world._point(edge.y,0)
			var axis:=(a-b).cross(Vector3.UP).normalized()
			var profile:Array=profiles[index]
			var bad:=false
			for step in STEPS:
				var v:PackedVector3Array=profile[step][0]
				var w:PackedVector3Array=profile[step+1][0]
				for k in range(1,LEVELS.size()):
					var diagonal:=v[k]-w[k-1]
					if diagonal.cross(v[k-1]-w[k-1]).dot(axis)<=0. or (w[k]-w[k-1]).cross(diagonal).dot(axis)<=0.:
						bad=true
						break
				if bad: break
			if bad:
				reduce[edge.x]=true
				reduce[edge.y]=true
		if reduce.is_empty(): return
		for k in reduce:
			for index in linked[k]: next[index]=true
		pending=next.keys()
		var done:Dictionary={}
		for index in pending:
			var edge:=edges[index]
			var a:Vector3=world._point(edge.x,0)
			var b:Vector3=world._point(edge.y,0)
			var profile:Array=profiles[index]
			for step in range(STEPS+1):
				var t:=float(step)/STEPS
				var top:=a.lerp(b,t)
				var end:=step==0 or step==STEPS
				if end and done.has(top): continue
				var factor:=lerpf(.5 if reduce.has(edge.x) else 1.,.5 if reduce.has(edge.y) else 1.,t)
				var points:PackedVector3Array=profile[step][0]
				for k in points.size():
					var pt:=points[k]
					points[k]=Vector3(lerpf(top.x,pt.x,factor),pt.y,lerpf(top.z,pt.z,factor))
				if end:
					done[top]=true
					roof[top]=points[0]
			for step in range(1,STEPS):
				profile[step][0][0]=profile[0][0][0].lerp(profile[-1][0][0],float(step)/STEPS)

func _strip(world,profile:Array):
	var prev:Array=profile[0]
	for step in range(1,STEPS+1):
		var col:Array=profile[step]
		var v:PackedVector3Array=prev[0]
		var w:PackedVector3Array=col[0]
		var ca:PackedColorArray=prev[1]
		var cb:PackedColorArray=col[1]
		surface.set_uv(Vector2((prev[2]+col[2])*.5,1.))
		for k in range(1,LEVELS.size()):
			world._quad(surface,w[k-1],v[k-1],v[k],w[k],cb[k-1],ca[k-1],ca[k],cb[k])
		prev=col

func _corner(world,k:int)->bool:
	var x:=k%W
	var z:=floori(float(k)/W)
	var f=world.field
	var nw:bool=f.tile(x-1,z-1)==0
	var ne:bool=f.tile(x,z-1)==0
	var sw:bool=f.tile(x-1,z)==0
	var se:bool=f.tile(x,z)==0
	return (nw==se and ne==sw and nw!=ne) or int(nw)+int(ne)+int(sw)+int(se)==1

func generate(world,style:int,base:Array)->ArrayMesh:
	mode=style
	cols.clear()
	roof.clear()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var profiles:Array=[]
	if mode>0:
		_fit_roof(world,base)
		for edge in edges: profiles.append(_profile(world,edge.x,edge.y,edge.z))
		_fit_profiles(world,profiles)
	else:
		for edge in edges:
			world._plain(surface,world._point(edge.x,0),world._point(edge.y,0),
				world._point(edge.y,edge.z),world._point(edge.x,edge.z),Color("8795a1"),0)
	for profile in profiles: _strip(world,profile)
	cols.clear()
	var mesh:=ArrayMesh.new()
	var arrays:=base.duplicate()
	if mode>0:
		var vertices:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX].duplicate()
		for k in vertices.size():
			if roof.has(vertices[k]): vertices[k]=roof[vertices[k]]
		arrays[Mesh.ARRAY_VERTEX]=vertices
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	if not edges.is_empty(): surface.commit(mesh)
	surface.clear()
	return mesh
