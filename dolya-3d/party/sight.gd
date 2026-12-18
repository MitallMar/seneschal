extends MeshInstance3D
# One row per stationary observer, in metres to the first opaque surface.
const SAMPLES:=8192
const STEP:=TAU/SAMPLES
const MIN_RADIUS:=30
const MAX_RADIUS:=90
const EYES:=1.6
var radius:=60
var anchor:=Vector2.ZERO
var origins:=PackedVector2Array()
var rows:Array[PackedFloat32Array]=[]
var fog:=ShaderMaterial.new()
const FIELD_SIZE:=768
const FIELD_SPAN:=208.0

func setup(world,actors:Array[Node3D]):
	var atlas:=Image.create_empty(SAMPLES,actors.size(),false,Image.FORMAT_RF)
	var faces:=PackedVector3Array()
	if world.shore.mesh: faces=world.shore.mesh.get_faces()
	for actor in actors:
		var eye:=actor.position+Vector3.UP*EYES
		var point:=Vector2(eye.x,eye.z)
		anchor+=point
		origins.append(point)
		var row:=PackedFloat32Array()
		row.resize(SAMPLES)
		row.fill(MAX_RADIUS+1.)
		for i in range(0,world.barriers.size(),2):
			var a:Vector2=world.barriers[i]-point
			if a.length_squared()<(MAX_RADIUS+5.)**2:
				project(row,a,world.barriers[i+1]-point)
		for rock in world.shore.get_children():
			var bounds:AABB=rock.transform*rock.mesh.get_aabb()
			if bounds.get_center().distance_to(eye)>MAX_RADIUS+bounds.size.length()*.5: continue
			slice_rock(row,faces,rock.transform,eye)
		for i in SAMPLES: atlas.set_pixel(i,rows.size(),Color(row[i],0,0))
		rows.append(row)
	anchor/=actors.size()
	fog.shader=preload("res://party/sight.gdshader")
	fog.set_shader_parameter("ranges",ImageTexture.create_from_image(atlas))
	fog.set_shader_parameter("eyes",origins)
	fog.set_shader_parameter("center",anchor)
	fog.set_shader_parameter("field_span",FIELD_SPAN)
	fog.set_shader_parameter("coverage",soft_edges())
	fog.render_priority=6 # above water and shadows, below the party outlines
	mesh=QuadMesh.new()
	mesh.size=Vector2(2,2)
	cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	extra_cull_margin=3000
	ignore_occlusion_culling=true
	material_override=fog
	set_radius(radius)

# Coarse per-observer field for feathering inside the boundary. Never used to grant sight.
func soft_edges()->ImageTexture:
	var image:=Image.create_empty(FIELD_SIZE,FIELD_SIZE,false,Image.FORMAT_RGBA8)
	var pitch:=FIELD_SPAN/FIELD_SIZE
	for y in FIELD_SIZE:
		for x in FIELD_SIZE:
			var p:=anchor+(Vector2(x+.5,y+.5)-Vector2.ONE*FIELD_SIZE*.5)*pitch
			var channels:=Color.BLACK
			for i in 3:
				var v:=p-origins[i]
				var bin:=posmod(floori(v.angle()/STEP),SAMPLES)
				if v.length()<=rows[i][bin]:
					channels[i]=1.
			image.set_pixel(x,y,channels)
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)

func set_radius(value:int):
	radius=clampi(value,MIN_RADIUS,MAX_RADIUS)
	fog.set_shader_parameter("radius",float(radius))

func limit()->float:
	return minf(45.,radius*.75)

# Sample each angular bin at its centre and include segment tips to catch
# segments narrower than one pixel and crossings of the -PI/PI seam.
static func project(row:PackedFloat32Array,a:Vector2,b:Vector2):
	if a.cross(b)<0:
		var swap:=a
		a=b
		b=swap
	var start:=a.angle()
	var finish:=start+a.angle_to(b)
	var delta:=b-a
	var numerator:=a.cross(delta)
	for i in range(floori(start/STEP),floori(finish/STEP)+1):
		var direction:=Vector2.from_angle(clampf((i+.5)*STEP,start,finish))
		var denominator:=direction.cross(delta)
		var hit:=numerator/denominator if denominator>.000001 else minf(a.length(),b.length())
		if i*STEP<=start: hit=minf(hit,a.length())
		if (i+1)*STEP>=finish: hit=minf(hit,b.length())
		var index:=posmod(i,SAMPLES)
		row[index]=minf(row[index],hit)

# The shore instances have yaw and non-uniform scale, no pitch or roll.
static func slice_rock(row:PackedFloat32Array,faces:PackedVector3Array,t:Transform3D,eye:Vector3):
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
