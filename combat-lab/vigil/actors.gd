extends Node3D
## Six rigs from dolya-3d/party. Hounds have separate bodies, paths and
## attack targets. Position, facing and stance are read from the world.
const MODELS=[preload("res://party/guard.glb"),preload("res://party/scout.glb"),preload("res://party/mage.glb")]
const ROLES=[0,1,2,1,0,1]
const TEAM=[Color("ffca6c"),Color("7be5bc"),Color("c4a4ff"),Color("80caff"),Color("ff9555"),Color("c7dd70")]
var land
var creator
var crew=[]
var animals={}
var shade=ShaderMaterial.new()
var disk=PlaneMesh.new()
var phase=0.0

func populate(x,decor):
	land=x.land
	creator=decor
	shade.shader=preload("res://contact_shadow.gdshader")
	disk.size=Vector2(2.42,2.38)
	for i in 6:
		var frame=rig(x.people[i])
		outfit(frame,i)
		crew.append(frame)
	for g in x.wild.packs:
		var frame=rig(g)
		var body=frame.model
		frame.parts=creator.beast(body,[3,5,4,3][g.kind])
		if g.kind==3:
			body.scale=Vector3(.58,.42,.48)
			creator.limb(body,Vector3(0,.96,0),Vector3(1.46,1.3,1.72),Color("708459"))
		elif g.kind==0:
			body.scale=Vector3(1.,.96,1.07)*(1.12 if g.rank==0 else .98)
			var mark=Color("f3ab53") if g.rank==0 else Color("af593d")
			for side in [-1,1]:
				creator.limb(body,Vector3(.31*side,.91,.26),Vector3(.19,.62,.56),mark,1).rotation.z=side*.28
		elif g.kind==1:
			body.scale=Vector3(1.1,1.3,1.1)
			for side in [-1,1]:
				creator.limb(body,Vector3(.41*side,1.35,.27),Vector3(.42,.85,.29),Color("ba784e")).rotation.z=-side*.65
		else:body.scale=Vector3.ONE*1.22
		animals[g.id]=frame
	sync(x,.0,1.,true)

func rig(u):
	var root=Node3D.new()
	add_child(root)
	var body=Node3D.new()
	root.add_child(body)
	root.position=u.body
	var contact=MeshInstance3D.new()
	root.add_child(contact)
	contact.mesh=disk
	contact.material_override=shade
	contact.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return {"shadow":contact,"root":root,"model":body,"parts":[],"start":u.body,"goal":u.body,"fraction":1.,
		"visual":{"p":u.p,"path":[]},"length":0.0,"yaw":atan2(u.heading.x,u.heading.y),"gait":0.}

func outfit(f,i):
	var avatar=MODELS[ROLES[i]].instantiate()
	f.model.add_child(avatar)
	for mesh in avatar.find_children("*","MeshInstance3D",true,false):
		for j in mesh.mesh.get_surface_count():
			var m=mesh.mesh.surface_get_material(j).duplicate()
			m.vertex_color_use_as_albedo=true
			m.vertex_color_is_srgb=false
			m.cull_mode=BaseMaterial3D.CULL_DISABLED
			m.roughness=.91
			m.albedo_color=Color("dfdcd7")
			if i>=3:m.albedo_color=Color("b8e4ff") if i==3 else (Color("ffc6a5") if i==4 else Color("dafca2"))
			mesh.set_surface_override_material(j,m)
	for side in ["West","East"]:
		var hip=avatar.find_child("Hip"+side+"*",true,false)
		var boot=avatar.find_child("Boot"+side+"*",true,false)
		var sleeve=avatar.find_child("Sleeve"+side+"*",true,false)
		f.parts.append([hip,boot,sleeve,boot.position-hip.position])
	f.model.scale=Vector3.ONE*1.08
	var pick=Node3D.new()
	f.model.add_child(pick)
	pick.position=Vector3(.36,1.19,.25)
	creator.limb(pick,Vector3(0,.48,0),Vector3(.082,1.3,.078),Color("734528"),1)
	creator.limb(pick,Vector3(0,1.02,0),Vector3(.15,.16,.78),Color("92aabf"),1)
	for side in [-1,1]:
		creator.limb(pick,Vector3(0,1.01,side*.44),Vector3(.15,.37,.15),Color("bec9d5"),2).rotation.x=side*1.66
	f.pick=pick
	var satchel=Node3D.new()
	f.model.add_child(satchel)
	creator.limb(satchel,Vector3(0,1.12,-.36),Vector3(.49,.6,.36),Color("744830"),1)
	creator.limb(satchel,Vector3(0,1.29,-.39),Vector3(.55,.14,.42),Color("bd965b"),1)
	creator.limb(satchel,Vector3(0,1.1,-.56),Vector3(.36,.1,.047),TEAM[i],1)
	for side in [-1,1]:
		creator.limb(satchel,Vector3(side*.165,1.13,-.543),Vector3(.048,.64,.04),Color("352619"),1)
	creator.limb(satchel,Vector3(0,1.5,-.4),Vector3(.82,.245,.242),Color("938963"),0)
	creator.limb(satchel,Vector3(.32,.93,-.33),Vector3(.199,.31,.19),Color("486985"),0)
	f.bag=satchel
	var band=creator.limb(f.model,Vector3(0,1.42,.0),Vector3(.57,.104,.43),TEAM[i],1)
	band.rotation.y=.09
	f.shield=Node3D.new()
	f.model.add_child(f.shield)
	if ROLES[i]==0:
		creator.limb(f.shield,Vector3(-.25,1.08,.56),Vector3(.91,1.22,.16),Color("406d81"),1)
		for p in [-.42,.42]:
			creator.limb(f.shield,Vector3(-.25+p,1.08,.56),Vector3(.065,1.24,.19),Color("f3bb64"),1)
		creator.limb(f.shield,Vector3(-.25,1.09,.66),Vector3(.32,.43,.09),TEAM[i])

func travel(f,u,dt,rate,freeze):
	var base=f.root
	if not u.body.is_equal_approx(f.goal):
		f.goal=u.body
		f.start=base.position
		f.fraction=.0
		f.visual.p=Vector2(base.position.x,base.position.z)
		f.visual.path=[]
		f.length=f.start.distance_to(f.goal)
		if f.length<8. and not freeze and not land.clear(f.visual.p,u.p,.12):
			f.visual.path=land.route(f.visual.p,u.p)
			var v=f.visual.p
			f.length=0.
			for p in f.visual.path:
				f.length+=v.distance_to(p)
				v=p
	var fraction=f.fraction
	f.fraction=1. if freeze else minf(1.,fraction+dt*rate)
	var step=(f.fraction-fraction)*f.length
	if f.fraction>=1.:base.position=f.goal
	elif not f.visual.path.is_empty():
		land.travel(f.visual,step)
		base.position=land.point(f.visual.p)
	else:base.position=f.start.lerp(f.goal,f.fraction)
	f.gait+=step*3.25
	if u.heading.length_squared()>.08:
		var yaw=atan2(u.heading.x,u.heading.y)
		f.yaw=yaw if freeze else lerp_angle(f.yaw,yaw,minf(1.,dt*11.))
	base.rotation.y=f.yaw
	# Fit the contact shadow to the same sloping triangles as the boots.
	var p=Vector2(base.position.x,base.position.z)
	var u1=land.height(p+Vector2(.34,0))-land.height(p-Vector2(.34,0))
	var v1=land.height(p+Vector2(0,.34))-land.height(p-Vector2(0,.34))
	var normal=Vector3(-clampf(u1,-.28,.28),.68,-clampf(v1,-.28,.28)).normalized()
	var along=Vector3(sin(f.yaw),0,cos(f.yaw)).slide(normal).normalized()
	var mount=Basis(normal.cross(along),normal,along)
	var at_foot=Vector3(p.x,land.height(p)+.053,p.y)
	f.shadow.global_transform=Transform3D(mount,at_foot)

func sync(x,delta,rate,snap=false):
	var s=x.s
	if not s.paused:phase+=delta*minf(2.4,rate)
	var freeze=s.paused or snap
	for u in x.people:
		var frame=crew[u.id]
		frame.root.visible=not u.lost
		if u.lost:continue
		travel(frame,u,delta,rate,freeze)
		var body=frame.model
		var moving=u.last_step>=s.t and not u.path.is_empty()
		var wave=sin(frame.gait) if moving else .0
		var mining=u.job=="work" and not moving and s.phase=="work"
		var beat=.5+.5*sin(phase*3.75+u.id*1.83) if mining else .0
		var fallen=u.hp<=0 or (u.job=="sleep" and not moving)
		var kneel=(u.job in ["hide","rest","aid"] and not moving)
		var hit=clampf(float(u.swing-s.t-3)*.52,.0,1.) if u.job=="fight" else .0
		frame.pick.visible=mining
		frame.bag.visible=not fallen and u.carry<0 and (u.job in ["go","back","hide","scout","post"] or s.phase=="ready")
		frame.shadow.visible=u.carrier<0
		frame.shield.visible=u.risk>s.t and u.wall_from<=s.t and u.hp>0
		frame.pick.rotation.x=.26+1.91*beat
		frame.pick.position=Vector3(.34,1.2-.36*beat,.24+.17*beat)
		var up=.42 if fallen else .035*absf(wave)
		body.position=Vector3(0,up-(.38 if kneel else 0.),.13*hit)
		body.rotation=Vector3(.25*hit+.33*beat+(.31 if kneel else .0),0,1.51 if fallen else (-.22 if u.stagger>s.t else 0.))
		if u.carrier>=0:
			body.position=Vector3(0,1.31,-.34)
			body.rotation=Vector3(0,0,1.52)
		for j in 2:
			var parts=frame.parts[j]
			var a=wave*(1 if j==0 else -1)
			parts[0].rotation.x=-a*.54+(.76 if kneel else 0.)
			parts[1].position=parts[0].position+parts[3].rotated(Vector3.RIGHT,parts[0].rotation.x)
			parts[1].rotation.x=parts[0].rotation.x
			parts[2].rotation.x=(1.24-beat*1.12 if mining else a*.36+hit*.85+(.46 if frame.shield.visible else 0.))
	for g in x.wild.packs:
		var f=animals[g.id]
		var was=f.root.visible
		f.root.visible=x.known(g)
		travel(f,g,delta,rate,freeze or not was or not f.root.visible)
		if not f.root.visible:continue
		var wave=sin(f.gait) if g.last_step>=s.t else 0.
		var lean=-.19 if g.bite>=0 else (.22 if g.stagger>s.t else 0.)
		f.model.rotation.x=lean
		f.model.position.y=.045*absf(wave)+.038*sin(phase*3+g.id)
		for j in f.parts.size():f.parts[j].rotation.x=wave*(.62 if j in [0,3] else -.62)

func at(u):
	return (crew[u.id] if u.has("job") else animals[u.id]).root.position
