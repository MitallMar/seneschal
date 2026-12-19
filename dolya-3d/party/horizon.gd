extends RefCounted
# Immutable geometry shared by the three visibility jobs. No scene tree access.
const SAMPLES:=8192
const STEP:=TAU/SAMPLES
const MAX_RADIUS:=90
const Trail=preload("res://party/trail.gd")
var walls:=PackedVector2Array()
var rocks:Array[Transform3D]=[]
var bounds:Array[AABB]=[]
var slices:Array[Dictionary]=[]
var directions:=PackedVector2Array()

func setup(world):
	walls=world.barriers
	for i in SAMPLES: directions.append(Vector2.from_angle((i+.5)*STEP))
	var cache:Dictionary={}
	for rock in world.shore.get_children():
		if not cache.has(rock.mesh): cache[rock.mesh]=_bands(rock.mesh.get_faces())
		slices.append(cache[rock.mesh])
		rocks.append(rock.transform)
		bounds.append(rock.transform*rock.mesh.get_aabb())

func _bands(faces:PackedVector3Array)->Dictionary:
	var bands:Dictionary={}
	# Sort triangles once in local height bands to avoid slicing whole meshes on each step.
	for k in range(0,faces.size(),3):
		var a:=faces[k]
		var b:=faces[k+1]
		var c:=faces[k+2]
		for band in range(floori(minf(a.y,minf(b.y,c.y))*4),floori(maxf(a.y,maxf(b.y,c.y))*4)+1):
			if not bands.has(band): bands[band]=PackedVector3Array()
			bands[band].append(a)
			bands[band].append(b)
			bands[band].append(c)
	return bands

func scan(eye:Vector3,radius:int,result:Dictionary):
	var p:=Vector2(eye.x,eye.z)
	var row:=PackedFloat32Array()
	row.resize(SAMPLES)
	row.fill(MAX_RADIUS+1.)
	for k in range(0,walls.size(),2):
		var a:=walls[k]-p
		if a.length_squared()<9025.: project(row,a,walls[k+1]-p)
	for i in rocks.size():
		if bounds[i].get_center().distance_to(eye)>MAX_RADIUS+bounds[i].size.length()*.5: continue
		var t:=rocks[i]
		var band:=floori(4.*(eye.y-t.origin.y)/t.basis.y.y)
		var bands:=slices[i]
		if bands.has(band): slice_rock(row,bands[band],t,eye)
	result.row=row
	result.p=p
	result.cells=discover(p,row,radius)
	result.radius=radius

static func discover(p:Vector2,row:PackedFloat32Array,radius:int)->PackedInt32Array:
	var ids:=PackedInt32Array()
	var lo:=Trail.cell(p-Vector2.ONE*radius).max(Vector2i.ZERO)
	var hi:=Trail.cell(p+Vector2.ONE*radius).min(Vector2i(Trail.N-1,Trail.N-1))
	for y in range(lo.y,hi.y+1):
		for x in range(lo.x,hi.x+1):
			var v:=Trail.point(Vector2i(x,y))-p
			var d:=v.length()
			if d<radius and d<=row[posmod(floori(v.angle()/STEP),SAMPLES)]:
				ids.append(y*Trail.N+x)
	return ids

# Sample each angular bin at its centre and include segment tips to catch
# segments narrower than one pixel and crossings of the -PI/PI seam.
func project(row:PackedFloat32Array,a:Vector2,b:Vector2):
	if a.cross(b)<0:
		var swap:=a
		a=b
		b=swap
	var start:=a.angle()
	var finish:=start+a.angle_to(b)
	var delta:=b-a
	var numerator:=a.cross(delta)
	for i in range(floori(start/STEP),floori(finish/STEP)+1):
		var direction:=directions[posmod(i,SAMPLES)]
		if (i+.5)*STEP<start or (i+.5)*STEP>finish: direction=Vector2.from_angle(clampf((i+.5)*STEP,start,finish))
		var denominator:=direction.cross(delta)
		var hit:=numerator/denominator if denominator>.000001 else minf(a.length(),b.length())
		if i*STEP<=start: hit=minf(hit,a.length())
		if (i+1)*STEP>=finish: hit=minf(hit,b.length())
		var index:=posmod(i,SAMPLES)
		row[index]=minf(row[index],hit)

# The shore instances have yaw and non-uniform scale, no pitch or roll.
func slice_rock(row:PackedFloat32Array,faces:PackedVector3Array,t:Transform3D,eye:Vector3):
	var level:=(eye.y-t.origin.y)/t.basis.y.y
	for i in range(0,faces.size(),3):
		if (faces[i].y>level)==(faces[i+1].y>level) and (faces[i].y>level)==(faces[i+2].y>level): continue
		var first:=Vector2.ZERO
		var found:=false
		for j in 3:
			var a:=faces[i+j]
			var b:=faces[i+(j+1)%3]
			if (a.y>level)==(b.y>level): continue
			var p:=t*a.lerp(b,(level-a.y)/(b.y-a.y))-eye
			if found:
				project(row,first,Vector2(p.x,p.z))
				break
			first=Vector2(p.x,p.z)
			found=true
