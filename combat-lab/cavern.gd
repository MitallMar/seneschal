extends Node3D
const G = preload("res://ground.gd")
const T = preload("res://trial.gd")
const MODELS = [preload("res://party/guard.glb"),preload("res://party/scout.glb"),preload("res://party/mage.glb")]
const O = Vector2(279,112)
const SCALE = Vector2(35,28)
var rng = RandomNumberGenerator.new()
var terrain = ShaderMaterial.new()
var rock = SurfaceTool.new()
var bodies = []
var bright = {}
var motes = []
var gem_root
var eye
var camera
var bundle
var ground_eyes = []

static func flat(p:Vector2,h=0.0):
	return Vector3(p.x,h,p.y)

static func screen(p:Vector2,h=0.0):
	return O+p*SCALE-Vector2(0,h*21.0)

static func point(p:Vector2):
	return (p-O)/SCALE

func _ready():
	rng.seed = 190234
	camera = Camera3D.new()
	add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	camera.size = 1440.0/35
	var aim = flat(point(Vector2(720,405)))
	camera.position = aim+Vector3(0,40,30)
	camera.look_at(aim)
	var sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-54,-32,0)
	sun.light_energy = 1.07
	sun.light_color = Color("ffe6cc")
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 88
	sun.shadow_bias = .028
	add_child(sun)
	var env = WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("0d161c")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color("adcfe7")
	env.environment.ambient_light_energy = .84
	add_child(env)
	terrain.shader = preload("res://stone.gdshader")
	var walls = []
	for r in G.ROCKS:
		walls.append(Vector4(r.position.x,r.position.y,r.end.x,r.end.y))
	terrain.set_shader_parameter("walls",walls)
	rock.begin(Mesh.PRIMITIVE_TRIANGLES)
	rock.set_smooth_group(-1)
	floor_mesh()
	for r in G.ROCKS:
		outcrop(r)
	for i in 2:
		for j in 59:
			spire(Vector2(j*.58-.6,18.55 if i else -.52),.65,.78,rng.randf_range(.55,1.35) if i else rng.randf_range(1.1,2.9),Color("354555"))
		for j in 32:
			spire(Vector2(32.55 if i else -.48,j*.6-.4),.84,.85,rng.randf_range(.9,2.45),Color("364859"))
	for i in 680:
		var p = Vector2(rng.randf_range(.15,31.9),rng.randf_range(.1,17.9))
		var r = rng.randf_range(.025,.112)
		spire(p,r*1.35,r*.95,r*.86,Color("58636a") if i%2 else Color("827a6a"),5)
	rock.generate_normals()
	var land = MeshInstance3D.new()
	land.mesh = rock.commit()
	land.material_override = terrain
	add_child(land)
	gem_root = Node3D.new()
	add_child(gem_root)
	crystals(gem_root,T.VEIN,11,1.5,Color("57f5d6"))
	glow(T.VEIN,Color("46ffe8"),5,3.8)
	for p in [Vector2(5,.45),Vector2(21,.2),Vector2(31.7,14),Vector2(.25,4.2),Vector2(15,17.8)]:
		crystals(self,p,5,.79,Color("64aeec"))
		glow(p,Color("398bff"),4,1.75)
	for p in [Vector2(1.7,6.7),Vector2(1.7,11.3),Vector2(11.9,10.8),Vector2(25.3,4.5)]:
		limb(self,flat(p,.65),Vector3(.17,1.3,.17),Color("523b30"),1)
		limb(self,flat(p,1.42),Vector3(.32,.54,.32),Color("ffba50"),2,true)
		glow(p,Color("ff9f3b"),5.6,3.5)
	for i in 46:
		var p = Vector3(rng.randf_range(0,32),rng.randf_range(.5,2.2),rng.randf_range(0,18))
		motes.append([limb(self,p,Vector3.ONE*rng.randf_range(.024,.068),Color("ffe2a0"),0,true),p])

func tri(a,b,c,col):
	rock.set_color(col.srgb_to_linear())
	for v in [a,b,c]:
		rock.add_vertex(v)

func floor_mesh():
	var rows = []
	for z in range(-1,20):
		var row = []
		for x in range(-1,34):
			row.append(Vector3(x+rng.randf_range(-.31,.31),rng.randf_range(-.045,-.012),z+rng.randf_range(-.31,.31)))
		rows.append(row)
	for z in rows.size()-1:
		for x in rows[z].size()-1:
			var a = rows[z][x]
			var b = rows[z][x+1]
			var c = rows[z+1][x+1]
			var d = rows[z+1][x]
			var col = Color("646867").lerp(Color("445866"),rng.randf()*.84)
			tri(a,b,c,col)
			tri(a,c,d,col.lightened(rng.randf()*.055))

func spire(p,rx,rz,h,col,sides=7):
	var layers = []
	var twist = rng.randf()
	var skew = Vector3(rng.randf_range(-.14,.14)*rx,0,rng.randf_range(-.13,.13)*rz)
	for k in 3:
		var row = []
		for i in sides:
			var a = twist+i*TAU/sides+.12*k
			var width = [1.12,.93,.56][k]*rng.randf_range(.86,1.13)
			var elev = [-.12,.68*h,h][k]
			row.append(flat(p,elev*rng.randf_range(.88,1.08))+Vector3(cos(a)*rx,0,sin(a)*rz)*width+skew*k)
		layers.append(row)
	for i in sides:
		var j = (i+1)%sides
		for k in 2:
			var a = layers[k]
			var b = layers[k+1]
			var tone = col.darkened((1-k)*.22+rng.randf()*.15)
			tri(a[i],a[j],b[i],tone)
			tri(a[j],b[j],b[i],tone.lightened(.045))
		tri(layers[2][i],layers[2][j],flat(p,h*1.06)+skew*2,col.lightened(.08))

func outcrop(r):
	var nx = ceili(r.size.x/1.28)
	var nz = ceili(r.size.y/1.1)
	var size = r.size/Vector2(nx,nz)
	for i in nx:
		for j in nz:
			var p = r.position+size*(Vector2(i,j)+Vector2(.5,.5))
			var h = rng.randf_range(.95,1.92) if j==0 else rng.randf_range(.64,1.51)
			spire(p,size.x*.74,size.y*.74,h,Color("4e6270").lerp(Color("776c65"),rng.randf()*.55))
	for i in int(r.get_area()*2.2):
		var p = r.position+r.size*Vector2(rng.randf(),rng.randf())
		spire(p,.38,.26,rng.randf_range(.25,.68),Color("46535a"))

func material(col,shine):
	var key = [col,shine]
	if not bright.has(key):
		var m = StandardMaterial3D.new()
		m.albedo_color = col
		m.roughness = .78
		if shine:
			m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		bright[key] = m
	return bright[key]

func limb(parent,p,size,col,shape=0,shine=false):
	var n = MeshInstance3D.new()
	var m
	if shape==1:
		m = BoxMesh.new()
	elif shape==2:
		m = CylinderMesh.new()
		m.top_radius = .012
		m.bottom_radius = .53
		m.height = 1
		m.radial_segments = 5
	else:
		m = SphereMesh.new()
		m.radius = .5
		m.height = 1
		m.radial_segments = 7
		m.rings = 4
	n.mesh = m
	n.material_override = material(col,shine)
	n.position = p
	n.scale = size
	parent.add_child(n)
	return n

func glow(p,col,r,power):
	var n = OmniLight3D.new()
	n.position = flat(p,1.78)
	n.light_color = col
	n.light_energy = power
	n.omni_range = r
	add_child(n)

func crystals(parent,p,count,h,col):
	for i in count:
		var v = Vector2.from_angle(i*2.4)
		var rise = h*rng.randf_range(.48,1.34)
		var n = limb(parent,flat(p+v*h*rng.randf_range(.08,.44),rise*.41),Vector3(.31*h,rise,.29*h),col.darkened(rng.randf()*.42),2)
		n.rotation = Vector3(v.y*.41,0,-v.x*.41)
		limb(n,Vector3(0,.29,0),Vector3(.53,.53,.53),col.lightened(.27),2,true)

func beast(parent,role):
	var legs = []
	var shell = role==4
	var hopper = role==5
	var skin = Color("79304c") if hopper else Color("572838")
	var crest = Color("ef985e") if not shell else Color("c17b44")
	limb(parent,Vector3(0,.62,0),Vector3(.84,.84,1.55),skin)
	for i in 4:
		var side = -1 if i%2 else 1
		var knee = limb(parent,Vector3(side*.31,.33,-.5 if i<2 else .5),Vector3(.23,.71,.26),Color("673c38"),1)
		knee.rotation.z = side*.15
		legs.append(knee)
		if hopper:
			limb(parent,Vector3(side*.56,.59,-.3 if i<2 else .3),Vector3(.26,1.14,.28),skin,2).rotation.z = side*.77
	limb(parent,Vector3(0,.91,.61),Vector3(.75,.72,.76),skin)
	limb(parent,Vector3(0,.78,.99),Vector3(.48,.37,.45),Color("341d29"))
	for side in [-1,1]:
		limb(parent,Vector3(.26*side,1.24,.51),Vector3(.235,.52,.21),crest,2).rotation.x = -.55
		limb(parent,Vector3(.217*side,.99,.916),Vector3(.136,.102,.107),Color("ffeea1"),0,true)
		limb(parent,Vector3(.19*side,.66,1.12),Vector3(.094,.27,.12),Color("ffe6b4"),2).rotation.x = PI
	for i in 5:
		var s = limb(parent,Vector3(0,.96,.32-i*.21),Vector3(.25,.57-.05*i,.21),crest,2)
		s.rotation.x = -.6
	if shell:
		limb(parent,Vector3(0,1,-.04),Vector3(1.67,1.25,1.74),Color("494759"))
		for i in 5:
			var x = (i-2)*.34
			limb(parent,Vector3(x,1.24,.67-.4*absf(x)),Vector3(.42,1.7-absf(x),.46),crest,1).rotation.z = -x*.6
	else:
		limb(parent,Vector3(0,.82,-.95),Vector3(.21,1,.21),skin,2).rotation.x = -1.11
	return legs

func populate(b):
	if bundle:
		bundle.free()
	bundle = Node3D.new()
	add_child(bundle)
	bodies.clear()
	for u in b.units:
		var root = Node3D.new()
		bundle.add_child(root)
		var parts = []
		if u.role<3:
			var model = MODELS[u.role].instantiate()
			root.add_child(model)
			for n in model.find_children("*","MeshInstance3D",true,false):
				for s in n.mesh.get_surface_count():
					var m = n.mesh.surface_get_material(s)
					m.vertex_color_use_as_albedo = true
					m.vertex_color_is_srgb = false
					m.cull_mode = BaseMaterial3D.CULL_DISABLED
			for side in ["West","East"]:
				var hip = model.find_child("Hip"+side+"*",true,false)
				var boot = model.find_child("Boot"+side+"*",true,false)
				parts.append([hip,boot,model.find_child("Sleeve"+side+"*",true,false),boot.position-hip.position])
			root.scale = Vector3.ONE*1.13
		else:
			parts = beast(root,u.role)
		bodies.append([root,parts])
	refresh(b)

func refresh(b):
	var eyes = []
	gem_root.visible = not b.obtained
	for u in b.units:
		var model = bodies[u.id][0]
		var legs = bodies[u.id][1]
		model.visible = u.role<3 or u.seen
		if u.role<3:
			eyes.append(u.p if u.hp>0 else Vector2(-1,-1))
		if not model.visible:
			continue
		var wave = sin(u.stride) if u.motion else 0.0
		var hit = sin(PI*u.swing/.34)
		var high = .4 if u.hp<=0 else .03*absf(wave)
		model.position = flat(u.p+u.face*hit*.25,high)
		model.rotation = Vector3(.16*hit,atan2(u.face.x,u.face.y),1.52 if u.hp<=0 else -.22*u.flash/.18)
		for j in legs.size():
			var a = wave*(1 if j in [0,3] else -1)
			if u.role<3:
				var hip = legs[j][0]
				var boot = legs[j][1]
				hip.rotation.x = -a*.53
				boot.position = hip.position+legs[j][3].rotated(Vector3.RIGHT,hip.rotation.x)
				boot.rotation.x = hip.rotation.x
				legs[j][2].rotation.x = a*.32+hit*1.04+(.47 if b.defend(u) else 0)
			else:
				legs[j].rotation.x = a*.64
	if ground_eyes!=eyes:
		ground_eyes = eyes
		terrain.set_shader_parameter("eyes",eyes)
	for m in motes:
		m[0].position.y = m[1].y+.38*sin(b.clock*1.7+m[1].x)
