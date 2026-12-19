extends Node3D
## Small, local props. Undiscovered deposits have no remote render proxy.
var j
var g
var cache={}
var landmarks=[]
var mineral={}
var lamps=[]
var sacks={}
var rng=RandomNumberGenerator.new()

func material(col,light=0.):
    var key=str(col)+"_"+str(light)
    if cache.has(key):return cache[key]
    var m=StandardMaterial3D.new()
    m.albedo_color=Color(col)
    m.roughness=.86
    if light>0:
        m.emission_enabled=true
        m.emission=Color(col)
        m.emission_energy_multiplier=light
    cache[key]=m
    return m

func place(parent,mesh,p,col,light=.0):
    var obj=MeshInstance3D.new()
    obj.mesh=mesh
    obj.material_override=material(col,light)
    parent.add_child(obj)
    obj.position=p
    return obj

func knot(parent,p,r,col):
    var mesh=TorusMesh.new()
    mesh.inner_radius=r*.81
    mesh.outer_radius=r
    mesh.rings=18
    mesh.ring_segments=5
    return place(parent,mesh,p,col)

func group(at):
    var root=Node3D.new()
    add_child(root)
    root.position=g.point(at)
    landmarks.append([root,at])
    return root


# One mesh per site and repeated geometry shared by all markers.
const Timber=preload("res://terrain/timber.gd")
var timber_material
var props={}

func mount(root,kind,power):
    if not timber_material:timber_material=Timber.finish_material()
    if not props.has(kind):
        var source=Timber.new(937+props.size())
        match kind:
            "lift":source.lift(g,root.transform)
            "deck":source.deck(g,g.places.bridge)
            "sign":source.marker(false)
            "beacon":source.marker(true)
            "post":source.post()
        source.mount(root,timber_material)
        props[kind]=[root.get_child(-1).mesh,source.marks]
    else:
        var body=MeshInstance3D.new()
        body.mesh=props[kind][0]
        body.material_override=timber_material
        root.add_child(body)
    var role={"lift":1.0,"deck":2.0,"post":3.0}.get(kind,0.)
    root.get_child(-1).set_instance_shader_parameter("role",role)
    for p in props[kind][1]:
        var light=OmniLight3D.new()
        root.add_child(light)
        light.position=p
        light.light_color=Color("ffb55e")
        light.omni_range=7.
        lamps.append([light,power,rng.randf()*6.])

func _process(_dt):
    if not timber_material or not j:return
    var feet=PackedVector3Array()
    for p in j.observers:feet.append(g.point(p))
    timber_material.set_shader_parameter("people",mini(6,feet.size()))
    feet.resize(6)
    timber_material.set_shader_parameter("party",feet)

func lift():
    var root=group(g.places.mouth)
    root.rotation.y=Timber.TURN
    root.position=g.point(g.places.mouth+Timber.LANDING)
    mount(root,"lift",2.)

func deck():
    mount(group(g.places.bridge),"deck",1.6)

func signs():
    var previous=g.places.mouth
    var id=0
    var last=previous
    for name_key in j.errands.PATHS[j.errands.path_id]:
        var dest=g.places[name_key]
        var path=g.path(previous,dest)
        var a=previous
        for k in path.size():
            var q=path[k]
            var n=ceili(a.distance_to(q)/3.)
            for part in n:
                var p=a.lerp(q,(part+1.)/n)
                if last.distance_to(p)<14. or p.distance_to(g.places.bridge)<8. or p.distance_to(g.places.mouth)<8.:continue
                last=p
                var v=a.direction_to(q)
                var offset=v.orthogonal()*2.2
                if g.clear(p,p+offset):p+=offset
                var root=group(p)
                root.rotation.y=atan2(-v.x,-v.y)
                mount(root,"beacon" if id%3==0 else "sign",1.6)
                id+=1
            a=q
        previous=dest
    for p in [g.places.high,g.places.hall,g.places.first]:
        mount(group(p),"post",1.8)

func sample(f):
    var root=Node3D.new()
    add_child(root)
    root.position=g.point(f.pos)
    root.rotation.y=atan2(f.dir.x,f.dir.y)
    var colors={"iron":["683d25","965635","693929"],"mica":["858a81","a8a396","a29e8d"],
        "rare":["686157","836b4b","827860"],"chip":["a0b7ad","b5c3b9","879b94"]}
    for k in 14:
        var mesh=CylinderMesh.new()
        mesh.top_radius=.012
        mesh.bottom_radius=rng.randf_range(.04,.135)
        mesh.height=rng.randf_range(.07,.38)
        mesh.radial_segments=5
        var p=Vector3(rng.randf_range(-.74,.74),.075,rng.randf_range(.08,.58))
        var o=place(root,mesh,p,colors[f.kind][k%3],.48 if f.kind=="chip" else .05)
        o.rotation.z=rng.randf_range(-.85,.85)
        o.rotation.x=rng.randf_range(.12,.79)
    var heart=Node3D.new()
    root.add_child(heart)
    for k in 5:
        var mesh=CylinderMesh.new()
        mesh.top_radius=.01
        mesh.bottom_radius=.091
        mesh.height=.29+sin(k*1.24)*.17
        mesh.radial_segments=5
        place(heart,mesh,Vector3(-.31+k*.15,.18,.24),"bcdaca",.86).rotation.z=(2-k)*.25
    mineral[f.id]=[root,heart]
    root.visible=false

func setup(trip):
    j=trip
    g=j.g
    rng.seed=391
    lift()
    deck()
    signs()
    for f in j.nodes:
        if f.type=="sample":sample(f)
    sync()

func sync():
    var center=j.hero().pos
    for a in landmarks:
        var visible_now=center.distance_squared_to(a[1])<1550. and j.see(a[1],24.)
        a[0].visible=visible_now
    for l in lamps:
        if l[0].is_visible_in_tree():l[0].light_energy=l[1]*(1.+.055*sin(j.time*7.+l[2])+.033*sin(j.time*14.5+l[2]))
    for f in j.nodes:
        if f.type!="sample":continue
        var parts=mineral[f.id]
        parts[0].visible=f.live and not f.empty
        parts[1].visible=f.known and f.kind=="rare"
    for d in j.drops:
        if not sacks.has(d.id):
            var root=Node3D.new()
            add_child(root)
            root.position=g.point(d.pos)
            var mesh=SphereMesh.new()
            mesh.radius=.27
            mesh.height=.4
            place(root,mesh,Vector3(0,.2,0),"ab7948")
            knot(root,Vector3(0,.31,0),.2,"493421")
            sacks[d.id]=root
        sacks[d.id].visible=d.live and d.qty>0
