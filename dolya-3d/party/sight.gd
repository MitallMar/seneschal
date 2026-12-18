extends MeshInstance3D
const Horizon=preload("res://party/horizon.gd")
const SAMPLES:=Horizon.SAMPLES
const STEP:=Horizon.STEP
const MIN_RADIUS:=30
const MAX_RADIUS:=90
const EYES:=1.6
var radius:=60
var anchor:=Vector2.ZERO
var origins:=PackedVector2Array()
var rows:Array[PackedFloat32Array]=[]
var fog:=ShaderMaterial.new()
var trail:=preload("res://party/trail.gd").new()
var geometry:=Horizon.new()
var atlas:Image
var ranges:ImageTexture
var results:=[{},{},{}]
var tasks:=[-1,-1,-1]

func setup(world,actors:Array[Node3D]):
	trail.setup(world)
	geometry.setup(world)
	atlas=Image.create_empty(SAMPLES,3,false,Image.FORMAT_RF)
	for i in 3:
		geometry.scan(actors[i].position+Vector3.UP*EYES,radius,results[i])
		rows.append(results[i].row)
		origins.append(results[i].p)
		anchor+=origins[i]/3.
		_commit(i)
	trail.refresh()
	ranges=ImageTexture.create_from_image(atlas)
	fog.shader=preload("res://party/sight.gdshader")
	fog.set_shader_parameter("ranges",ranges)
	fog.set_shader_parameter("eyes",origins)
	fog.set_shader_parameter("center",anchor)
	fog.set_shader_parameter("memory_map",trail.texture)
	fog.render_priority=6 # above water and shadows, below the party outlines
	mesh=QuadMesh.new()
	mesh.size=Vector2(2,2)
	cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	extra_cull_margin=3000
	ignore_occlusion_culling=true
	material_override=fog
	set_radius(radius)


func _commit(i:int):
	var result:Dictionary=results[i]
	rows[i]=result.row
	origins[i]=result.p
	var strip:=Image.create_from_data(SAMPLES,1,false,Image.FORMAT_RF,rows[i].to_byte_array())
	atlas.blit_rect(strip,Rect2i(0,0,SAMPLES,1),Vector2i(0,i))
	if result.radius==radius: trail.remember(result.cells)
	else: trail.remember(Horizon.discover(origins[i],rows[i],radius))

# Apply only complete snapshots. A job owns its result until joined.
func advance(actors:Array[Node3D],moving:bool):
	var changed:=false
	for i in 3:
		if tasks[i]!=-1:
			if not WorkerThreadPool.is_task_completed(tasks[i]): continue
			WorkerThreadPool.wait_for_task_completion(tasks[i])
			tasks[i]=-1
			_commit(i)
			changed=true
		var pos:=actors[i].position
		if origins[i].distance_to(Vector2(pos.x,pos.z))>(.18 if moving else .0001):
			tasks[i]=WorkerThreadPool.add_task(geometry.scan.bind(pos+Vector3.UP*EYES,radius,results[i]))
	if changed:
		ranges.update(atlas)
		fog.set_shader_parameter("eyes",origins)
		trail.refresh()

# A pause is a planning boundary. Resolve pending scans and the last sub-step.
func settle(actors:Array[Node3D]):
	for i in 3:
		if tasks[i]!=-1:
			WorkerThreadPool.wait_for_task_completion(tasks[i])
			tasks[i]=-1
			_commit(i)
		var pos:=actors[i].position
		if not origins[i].is_equal_approx(Vector2(pos.x,pos.z)):
			geometry.scan(pos+Vector3.UP*EYES,radius,results[i])
			_commit(i)
	ranges.update(atlas)
	fog.set_shader_parameter("eyes",origins)
	trail.refresh()

func _exit_tree():
	for i in 3:
		if tasks[i]!=-1:
			WorkerThreadPool.wait_for_task_completion(tasks[i])
			tasks[i]=-1

func set_radius(value:int):
	var before:=radius
	radius=clampi(value,MIN_RADIUS,MAX_RADIUS)
	fog.set_shader_parameter("radius",float(radius))
	if radius>before:
		for i in 3: trail.remember(Horizon.discover(origins[i],rows[i],radius))
		trail.refresh()

func limit()->float:
	return minf(45.,radius*.75)
