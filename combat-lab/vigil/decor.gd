extends Node3D
## Adapted from the original three combat trials at 08d59f4e.
const L=preload("res://land.gd")
var land
var rng=RandomNumberGenerator.new()
var bright={}
var pooled={}
var lamp
var specks=[]
func flat(p,h=0.):
	return land.point(p,h)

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

func place(lab):
	land=lab
	rng.seed=3417
	for i in L.SITES.size():
		var p=L.SITES[i]
		var col=[Color("f4b670"),Color("4ceacd"),Color("ac9bff")][i]
		crystals(self,p,15,1.9,col)
		glow(p,col,6.1,2.94)
		for j in 17:
			var q=p+Vector2.from_angle(j*2.39)*rng.randf_range(.8,2.4)
			if land.open(q):
				limb(self,flat(q,.07),Vector3(.32,.23,.27),col.darkened(rng.randf_range(.35,.68)))
	gate()
	var stones=[Vector2(120.9,338.7),Vector2(144.7,328.1),Vector2(125.1,354.7),
		Vector2(97,351),Vector2(83,392),Vector2(95,383),Vector2(164,365),
		Vector2(151,303),Vector2(200,329),Vector2(172,389)]
	for p in stones:
		var q=land.nearest(p,4.)
		if q!=Vector2.INF:crystals(self,q,7,.79,Color("65a2be"))
	for e in land.walls:
		if e[0].x>224 or e[0].y<200 or not e[3]:continue
		if rng.randf()>.065:continue
		var p=land.nearest(e[0].lerp(e[1],.5),1.)
		if p==Vector2.INF:continue
		var root=Node3D.new()
		root.position=flat(p)
		add_child(root)
		for i in 4:
			var at=Vector3(rng.randf_range(-.3,.3),.25,rng.randf_range(-.3,.3))
			var tube=limb(root,at,Vector3(.09,.58,.09),Color("8a784d"),1)
			tube.rotation.z=rng.randf_range(-.25,.25)
			limb(root,at+Vector3.UP*.26,Vector3(.28,.155,.33),Color("bb824d"))
			if i==1:limb(root,at+Vector3.UP*.32,Vector3(.15,.075,.16),Color("efc67d"),0,true)
	for p in [Vector2(97,346),Vector2(117,351),Vector2(140,361),Vector2(160,375),Vector2(169,431)]:
		var q=land.nearest(p,3.)
		if q!=Vector2.INF:beacon(q)
	lamp=OmniLight3D.new()
	lamp.light_color=Color("ffbf79")
	lamp.omni_range=9
	lamp.light_energy=1.89
	add_child(lamp)
	for j in 80:
		var loc=Vector3(rng.randf_range(-17,17),rng.randf_range(.2,2.6),rng.randf_range(-13,13))
		specks.append([limb(self,loc,Vector3.ONE*rng.randf_range(.017,.046),Color("dbc790"),0,true),loc])

func beacon(p):
	limb(self,flat(p,.77),Vector3(.16,1.54,.16),Color("51331e"),1)
	limb(self,flat(p,1.34),Vector3(.38,.38,.38),Color("daa554"),1)
	limb(self,flat(p,1.78),Vector3(.32,.72,.32),Color("ffd280"),2,true)
	glow(p,Color("ff9f3b"),5.9,3.8)

func gate():
	var p=L.HOME+Vector2(0,6.6)
	var at=flat(p)
	for side in [-1,1]:
		for j in 6:
			var anchor_rock=at+Vector3(side*3.78,j*.48+.2,0)
			var col=Color("53646b").lightened(.032*j)
			limb(self,anchor_rock,Vector3(1.03 if j%2 else 1.21,.45,1.24),col,1).rotation.y=(j%3-1)*.067
		for j in 4:
			var v=p+Vector2(side*(4.43+j*.86),.32-j*.15)
			var rise=.44*(4-j)
			limb(self,flat(v,rise*.46),Vector3(1.17,rise,1.38),Color("5d656d"),1).rotation.y=.11*j
		var anchor=at+Vector3(side*3.3,1.66,0)
		limb(self,anchor,Vector3(.46,4.,.54),Color("694832"),1)
		for h in [-1.12,.54,1.62]:
			limb(self,anchor+Vector3(0,h,0),Vector3(.55,.21,.65),Color("8e805e"),1)
		limb(self,anchor+Vector3(-side*.65,1.26,0),Vector3(.22,2.16,.22),Color("805037"),1).rotation.z=-side*.84
		beacon(p+Vector2(side*3.2,-1.6))
	limb(self,at+Vector3.UP*3.78,Vector3(8.7,.45,.68),Color("67412a"),1)
	limb(self,at+Vector3.UP*4.08,Vector3(8.92,.17,.81),Color("9b784b"),1)
	for side in [-1,1]:
		var panel=at+Vector3(side*2.35,3.04,.46)
		limb(self,panel,Vector3(.64,1.47,.07),Color("235451"),1)
		limb(self,panel+Vector3(0,.27,.045),Vector3(.32,.33,.06),Color("db9e4e"),1).rotation.z=.785
		limb(self,panel-Vector3(0,.56,-.044),Vector3(.63,.08,.037),Color("c79a5f"),1)
		for j in 3:
			var beam=at+Vector3(side*(3.74+.25*j),3.7,0)
			limb(self,beam,Vector3(.088,.56,.74),Color("383c3c"),1)
	for i in 4:
		var q=at+Vector3(1.7+.66*(i%2),.36,.97+int(i/2)*.82)
		limb(self,q,Vector3(.62,.67,.67),Color("9d7042"),1)
		for side in [-1,1]:
			limb(self,q+Vector3(side*.2,0,0),Vector3(.064,.685,.69),Color("624632"),1)

func glimmer(p,lit,clock):
	lamp.visible=lit
	lamp.position=flat(p,1.65)
	for s in specks:
		s[0].visible=lit
		s[0].position=lamp.position+s[1]+Vector3(sin(clock*.32+s[1].z)*.6,sin(clock*.74+s[1].x)*.41,0)
