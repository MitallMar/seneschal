extends "res://still.gd"
## One continuous ground mesh. The west path forks behind a rib of stone.
const DRY:=Vector2(29.,-21.)
const JETTY:=Vector2(4.,6.)
const FORK:=Vector2(-1.6,.5)
const ROCKS:=["buttress","comb","terraces","crown","talus"]
const COLORS:=["91867e","737075","858183","9e9382","938d7b","747c76","5b5c62"]
var focus:=DRY
var arrangement:="dry"
var company
var walkers:Array[Vector2]=[]
var gravel:=Vector3.ZERO
var meal:=Vector3.ZERO
var ledge:=Vector3.ZERO
var ground_mat:ShaderMaterial
var water_mat:ShaderMaterial
var visitors:Dictionary={}
var layers:Dictionary={}
var pack
var marks:Node3D
var beasts:Dictionary={}
var geology:Dictionary={}
var lamp_group:Array[OmniLight3D]=[]
var known:Dictionary={}
var evidence:=true
var studio_light:=false
var center:=Vector3.ZERO
var company_light:OmniLight3D
var camera_heading:=0.
var geom_materials:={}
var seeds:=473109
var sightlines:Array=[]
var skirting:Array=[]
var slit:Node3D
var roost:Node3D
var strip:Node3D
var live:=false

func high(x:float)->float:
    return -21.*smoothstep(-10.,28.,x)+.55*sin(x*.257)*smoothstep(6.,17.,abs(x-29.))

func low(x:float)->float:
    return 8.6*smoothstep(-10.,10.,x)+.12*maxf(0,x-10.)+.34*sin(x*.482)*smoothstep(0.,8.,x+9.)

func brink(x:float)->float:
    return low(x)+4.52+(.18*sin(2.3*x)+.38*sin(x*.84)+.114*sin(5.41*x+.8))*smoothstep(2.8,4.7,absf(x-6.2))+.098*sin(1.13*x)+maxf(0.,-x-6.)*.22

func altitude(x:float,z:float)->float:
    var margin:=minf(absf(z-high(x)),absf(z-low(x)))
    var base:=1.08*smoothstep(2.,16.,-z)
    var d:=brink(x)-z
    var crag:=.22*sin(.48*x+z*.8)*cos(.78*z)+.115*sin(.98*x+z*2.7)+.035*sin(x*3.1)
    var open:=smoothstep(3.82,7.3,margin)
    var h:=base+(crag+.025*(margin-4.))*open
    if d<1.:
        h=base-.12*smoothstep(1.,.26,d)-.6*smoothstep(.42,-.26,d)-clampf(-d,0.,5.)*.46
    return h

func floor_at(p:Vector2,lift:=0.)->Vector3:
    return Vector3(p.x,altitude(p.x,p.y)+lift,p.y)

func _ready():
    if scene_file_path=="res://fork.tscn":
        live=true
        build(false)

func shore():
    rng.seed=seeds
    for tint in COLORS:
        var mat:=slate.duplicate() as StandardMaterial3D
        mat.albedo_color=Color(tint)
        mat.normal_scale=.90
        mat.roughness=.91
        mat.metallic_specular=.25
        mineral.append(mat)
    gravel=floor_at(DRY+Vector2(1.21,-3.72))
    meal=gravel+Vector3(.34,0,2.4)
    ledge=floor_at(Vector2(1.78,-1.23))
    make_ground()
    walls()
    river_hardware()
    stonework()
    scatter()
    glowstone()
    flags()
    known=JSON.parse_string(FileAccess.get_file_as_string("res://cast.json"))
    locate(arrangement)
    if live:running=true

func make_ground():
    var b:=SurfaceTool.new()
    b.begin(Mesh.PRIMITIVE_TRIANGLES)
    const XN=380
    const ZN=272
    for i in XN:
        var x:float=-39.+i*.285
        var shore_z:=brink(x)
        var a:=high(x)
        var c:=low(x)
        for j in ZN:
            var z:float=shore_z+(j-251)*.31
            var y:float=altitude(x,z)
            b.set_uv(Vector2(x,z)*.28)
            b.set_uv2(Vector2(minf(absf(z-a),absf(z-c)),0.))
            b.add_vertex(Vector3(x,y,z))
            if i>=1 and j>=1:
                var t:=i*ZN+j
                for index in [t-ZN-1,t-1,t,t-ZN-1,t,t-ZN]:b.add_index(index)
    b.generate_normals()
    b.generate_tangents()
    ground_mat=ShaderMaterial.new()
    ground_mat.shader=load("res://trail.gdshader")
    for spec in [["fine","gravelly_sand"],["broken","rocky_trail"]]:
        for m in [["","diff"],["_n","nor_gl"],["_r","rough"]]:
            ground_mat.set_shader_parameter(spec[0]+m[0],load("res://materials/"+spec[1]+"_"+m[1]+"_1k.jpg"))
    ground_mat.set_shader_parameter("dust_origin",meal)
    ground_mat.set_shader_parameter("threshold",ledge)
    show_mesh(b.commit(),Vector3.ZERO,ground_mat).name="One floor"
    water_mat=ShaderMaterial.new()
    water_mat.shader=load("res://water.gdshader")
    water_mat.set_shader_parameter("grit",load("res://materials/rocky_trail_rough_1k.jpg"))
    var water:=PlaneMesh.new()
    water.size=Vector2(120,72)
    var lake:=show_mesh(water,Vector3(12,-.415,36.),water_mat)
    lake.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    lake.name="Lower lake"

func wall(x:float,z:float,yaw:float,w:float,h:float,depth:float,tone:int):
    var m=rock(ROCKS[rng.randi_range(0,4)],floor_at(Vector2(x,z),-.8-h*.14),Vector3(w*.12,h*.131,depth*.215),yaw,tone,rng.randf_range(-10,6),rng.randf_range(-7,8))
    sightlines.append(m)
    if h>2.65 and h<10.5:
        var ledge_copy=show_mesh(m.mesh,m.position+Vector3(0.,.26,0.),mineral[6])
        ledge_copy.rotation_degrees=Vector3(m.rotation_degrees.x*.3,yaw,m.rotation_degrees.z*.2)
        ledge_copy.scale=Vector3(m.scale.x,clampf(m.scale.y*.38,.41,.53),m.scale.z*.94)
        skirting.append(ledge_copy)
    else:skirting.append(null)
    return m

func walls():
    # Cliff of the upper road, returning on itself above the fork.
    for i in range(-9,18):
        var x=i*4.25+.84
        var z=high(x)
        var heading=rad_to_deg(atan((high(x-2.)-high(x+2.))*.25))
        var outer=7.65+sin(i*1.76)
        if absf(x-30.)<5.:outer=6.83
        if absf(x-23.7)<3.7:outer=9.23
        wall(x,z-outer,heading+rng.randf_range(-18,20),rng.randf_range(6.6,10.6),rng.randf_range(5.8,9.3),7.2,rng.randi_range(0,3))
        wall(x,z-outer-7.9,heading+21.*sin(i*8.),12.,10.+3.*sin(i),14.,6)
        wall(x,z-outer-19.,heading-12.,14.,11.,16.,6)
        if absf(x-30.)>3.2:
            wall(x+.74,z-(9.3 if absf(x-23.7)<3.4 else 5.22),heading+rng.randf_range(-30.,33.),5.7,rng.randf_range(2.,4.7),3.12,rng.randi_range(1,4))
    # Splitter and the inner slope of the rampart. No gaps in the floor.
    for i in range(0,19):
        var x:=1.6+i*3.56
        var za:=high(x)
        var zb:=low(x)
        var half:=(zb-za)*.5
        var cz:=(za+zb)*.5
        if i==0:
            rock("gate",Vector3(2.3,-.48,-.04),Vector3(.43,.5,.5),-19.,3,-4.,-7.)
            continue
        wall(x,cz,rng.randf_range(-18,28),6.36,rng.randf_range(3.7,8.4),maxf(2.1,2.*half-6.9),rng.randi_range(0,3))
        if half>8.:
            wall(x+.5,zb-6.21,14.,6.57,rng.randf_range(3.4,6.6),5.3,1)
            wall(x-.45,za+7.13,-13.+20.*sin(x),7.,rng.randf_range(3.2,6.9),5.15,2)
            wall(x-.61,za+4.94,15.+cos(x)*11.,4.64,rng.randf_range(1.8,3.8),3.2,0)
    # Shore perimeter, isolated rocks standing offshore.
    for i in range(-11,20):
        var x:=i*3.6
        var z:=brink(x)
        if x>2.8 and x<9.5:continue
        if x>-3.9 and x<-.9:continue
        rock("talus",Vector3(x,-.65,z+.24),Vector3(.39,.119,.351),rng.randf_range(-33.,18.),5)
    for p in [Vector3(-6.9,-1.67,12.),Vector3(13.78,-2.14,21.),Vector3(15.7,-1.7,19.),Vector3(-13.,-2.,8.4)]:
        rock("terraces",p,Vector3(.78,.56,.69),rng.randf_range(-50,30),1,7.,-4.)

func river_hardware():
    var x:=-1.95
    var z:=brink(x)
    place("landing",Vector3(x,.0,z-.46),-23.)
    var last:Vector3
    for i in [-18.,-14.9,-12.,-8.8,-6.12,-4.55,.14,2.88,5.51,8.49,11.06,13.95,17.1,20.61,23.71]:
        var v:=floor_at(Vector2(i,brink(i)-.74))
        var post:=place("post",v,rng.randf_range(-35.,25.))
        post.rotation.z=rng.randf_range(-.085,.085)
        post.scale=Vector3.ONE*rng.randf_range(.85,1.08)
        var tie:=post.to_global(Vector3(0,.691,0))
        if i!=-18. and i!=.14 and i!=13.95:rope(last,tie,rng.randf_range(.14,.28))
        last=tie

func strata_material(source:StandardMaterial3D,coast:bool,trace:bool):
    var id:=source.resource_name+str(coast)+str(trace)
    if not geom_materials.has(id):
        var mat:=ShaderMaterial.new()
        mat.shader=preload("res://strata.gdshader")
        mat.set_shader_parameter("face",slate.albedo_texture)
        mat.set_shader_parameter("grain",load("res://materials/rocky_trail_rough_1k.jpg"))
        mat.set_shader_parameter("pigment",source.albedo_color)
        mat.set_shader_parameter("mica",source.metallic)
        if coast:mat.set_shader_parameter("water_line",-.415)
        if trace:mat.set_shader_parameter("grain_amount",.16)
        geom_materials[id]=mat
    return geom_materials[id]

func geo(tag:String,here:Vector3,yaw:float,dimensions:=Vector3.ONE):
    var obj:Node3D=load("res://geology/"+tag+".glb").instantiate()
    add_child(obj)
    obj.position=here
    obj.scale=dimensions
    obj.rotation.y=deg_to_rad(yaw)
    for m in obj.find_children("*","MeshInstance3D",true,false):
        var trace:bool="Sweep" in m.name
        if trace:layers["trail"]=m
        for i in m.mesh.get_surface_count():
            var mat=m.mesh.surface_get_material(i)
            m.set_surface_override_material(i,strata_material(mat,tag=="G02",trace))
    if not tag in geology:geology[tag]=[]
    geology[tag].append(obj)
    return obj

func stonework():
    geo("G03",gravel,-5.)
    roost=geo("G04",floor_at(DRY+Vector2(-5.3,-4.61)),5.)
    light(roost.to_global(Vector3(-.2,1.65,2.66)),"d4c7a6",.39,3.11)
    geo("G05",floor_at(Vector2(6.09,low(6.09)-3.8)),-12.,Vector3(1.,.86,.94))
    geo("G05",floor_at(DRY+Vector2(-5.72,4.17)),186.,Vector3(.82,.72,1.))
    geo("G06",floor_at(DRY+Vector2(9.26,-2.79)),28.)
    geo("G06",floor_at(Vector2(5.5,high(5.5)-3.5)),-26.,Vector3(.91,.8,.93))
    geo("G01",ledge,7.)
    geo("G01",floor_at(DRY+Vector2(-9.4,-3.85)),8.,Vector3(.88,.61,1.3))
    geo("G01",floor_at(DRY+Vector2(7.58,-4.04)),-13.,Vector3(1.43,1.27,1.08))
    geo("G01",floor_at(DRY+Vector2(3.18,4.23)),173.,Vector3(1.23,.85,1.25))
    geo("G02",Vector3(6.,0.,brink(6.)-.25),-3.5)
    geo("G02",Vector3(-6.3,-.05,brink(-6.3)-.12),-11.,Vector3(.66,.93,.84))

func scatter():
    # Weathering grades down from talus to small fragments just inside the path.
    for j in 4700:
        var x:=rng.randf_range(-29.,58.)
        var bank:=j%3==0
        var route:=low(x) if bank else high(x)
        var side:=1. if j%2==0 else -1.
        if x<5. and ((not bank and side>0) or (bank and side<0)): continue
        var radius:float=rng.randf()
        var z=route+side*(4.54-pow(radius,2.1)*2.65)
        if bank and side>0.:z=brink(x)-pow(radius,2.7)*1.84
        if Vector2(x,z).distance_to(Vector2(gravel.x,gravel.z+2.03))<2.31:continue
        var size=(.006+pow(rng.randf(),3.)*.075)*(1.08-radius*.916)
        var at=floor_at(Vector2(x,z),-size*1.07)
        pebble("talus" if j%4 else "terraces",at,Vector3(1.,rng.randf_range(.33,.86),rng.randf_range(.59,1.20))*size,rng.randf()*TAU,rng.randi_range(0,5))
    for k in cobbles:
        var m:=MultiMesh.new()
        m.transform_format=MultiMesh.TRANSFORM_3D
        m.mesh=chip_mesh(0 if k.begins_with("talus") else 1)
        m.instance_count=cobbles[k].size()
        for i in m.instance_count:m.set_instance_transform(i,cobbles[k][i])
        var obj:=MultiMeshInstance3D.new()
        obj.multimesh=m
        obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        obj.material_override=mineral[int(k.right(1))]
        add_child(obj)

func cluster(p:Vector2,s:float,colour:String):
    var at=floor_at(p)
    var prism=basic(colour,.38)
    prism.emission_enabled=true
    prism.emission=Color(colour)
    prism.emission_energy_multiplier=.49
    prism.metallic=.18
    for i in 12:
        var stem:=CylinderMesh.new()
        var k:float=s*(1.2 if i==0 else rng.randf_range(.17,.8))
        stem.radial_segments=5
        stem.rings=0
        stem.bottom_radius=.123*k
        stem.top_radius=.058*k
        stem.height=k
        var origin:Vector3=at+Vector3(rng.randf_range(-.48,.48),-.055,rng.randf_range(-.39,.33))*s
        var dir:=Vector3(rng.randf_range(-.59,.66),1.,rng.randf_range(-.23,.41)).normalized()
        var crystal:=show_mesh(stem,origin+dir*k*.43,prism)
        crystal.basis=Basis(Quaternion(Vector3.UP,dir))
    light(at+Vector3(0.,.61*s,.25),colour,.64*s,3.8*s)

func glowstone():
    cluster(Vector2(2.6,-2.46),.93,"94cabb")
    cluster(Vector2(-5.9,-4.74),.61,"a6bbb4")
    cluster(Vector2(9.9,5.23),1.25,"79a7ab")
    cluster(DRY+Vector2(-7.56,-2.49),.86,"9bc5b3")
    cluster(DRY+Vector2(8.43,-2.97),.73,"c6b282")
    cluster(DRY+Vector2(2.22,3.59),.42,"9ab5ad")

func flags():
    marks=Node3D.new()
    add_child(marks)
    var pigment:=basic("231e1a")
    var pad:=SphereMesh.new()
    pad.radial_segments=9
    pad.rings=4
    pad.radius=.5
    pad.height=1.
    for i in 30:
        var lane:int=i/15
        var j:int=i%15
        var x:float=-1.52+j*.485+lane*.25
        var z:float=high(x)+.52*sin(j*.36)+(.17 if i%2 else -.17)-.18-lane*.71
        var path:Vector3=floor_at(Vector2(x,z))
        for toe_id in [-2,-1,0,1,2]:
            var inst:=MeshInstance3D.new()
            inst.mesh=pad
            inst.material_override=pigment
            inst.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            marks.add_child(inst)
            var o:=Vector3(.166-.021*abs(toe_id),.004,.065*toe_id)
            if toe_id==0:o=Vector3(-.011,.006,0.)
            inst.position=path+o.rotated(Vector3.UP,.51)
            inst.position.y=altitude(inst.position.x,inst.position.z)+.007
            inst.rotation.y=.51
            inst.scale=Vector3(.221,.022,.224) if toe_id==0 else Vector3(.112,.018,.062)
    layers["prints"]=marks

func lighting(neutral:bool):
    studio_light=neutral
    for l in lamp_group:
        l.free()
    lamp_group.clear()
    air.ambient_light_energy=.39 if neutral else .205
    air.ambient_light_color=Color("dfded8" if neutral else "97abbe")
    air.tonemap_exposure=1.02 if neutral else .99
    air.glow_enabled=not neutral
    air.glow_intensity=.37
    air.glow_bloom=.028
    air.ssao_radius=.98
    air.ssao_intensity=3.0
    key_light.light_energy=1.17 if neutral else .36
    key_light.light_color=Color("fff1df" if neutral else "ccdbef")
    key_light.position=Vector3(-6,8,2)
    key_light.look_at(Vector3.ZERO)
    back_light.light_energy=.61 if neutral else .23
    back_light.light_color=Color("c7dce5")
    if neutral:
        var texture_light=light(floor_at(DRY+Vector2(.6,1.06),4.),"fff4e6",1.33,7.,true)
        texture_light.shadow_bias=.015
        texture_light.shadow_normal_bias=.39
        lamp_group.append(texture_light)
        return
    var source:=walkers[2]
    mark=floor_at(source)+Vector3(.38,1.94,.09)
    water_mat.set_shader_parameter("source",mark)
    company_light=light(mark,"ffbb65",2.57,7.23,true)
    company_light.omni_attenuation=1.07
    lamp_group.append(company_light)
    lamp_group.append(light(mark+Vector3(-.21,.35,.26),"ffbb65",.64,4.63))
    for e in [[DRY+Vector2(1.89,-.62),4.8,4.6,8.35,"d7ded6"],[DRY+Vector2(4.63,.69),2.52,1.14,4.15,"f9d29e"],[DRY+Vector2(-6.61,-1.47),5.24,2.4,6.42,"89abbc"],
        [DRY+Vector2(7.22,-1.36),4.8,3.54,8.8,"93b1cf"],[Vector2(1.8,-1.),4.23,2.37,7.4,"b1cac7"],
        [Vector2(-1.7,8.1),4.1,4.7,9.33,"97b9dc"],[Vector2(7.21,6.6),5.04,3.3,10.01,"a6c1df"],
        [Vector2(6.71,-7.3),4.62,3.48,8.1,"9cbbcc"]]:
        var local=light(floor_at(e[0],e[1]),e[4],e[2],e[3],e[0].distance_to(DRY)<3.)
        local.shadow_bias=.019
        local.shadow_normal_bias=.41
        local.light_size=.094
        lamp_group.append(local)

func locate(which:String):
    arrangement=which
    focus=DRY if which=="dry" else (JETTY if which=="shore" else FORK)
    center=floor_at(focus,.39)
    if company:company.free()
    company=preload("res://company.gd").new()
    add_child(company)
    walkers.clear()
    var target:=focus+Vector2(1.99,-.65)
    var coords=[Vector2(-1.41,.4),Vector2(-3.43,-.65),Vector2(-3.22,1.15),Vector2(-5.18,.38)]
    if which=="fork":coords=[Vector2(-1.95,.28),Vector2(-3.66,-.83),Vector2(-4.11,.97),Vector2(-5.88,.17)]
    for p in coords:
        walkers.append(focus+p)
    company.start(self,walkers,target,false)
    var feet:=PackedVector3Array()
    for p in walkers:feet.append(floor_at(p))
    ground_mat.set_shader_parameter("feet",feet)
    lighting(studio_light)
    if pack:pack.free()
    pack=preload("res://company.gd").new()
    add_child(pack)
    var threat:=Vector2(.33,low(.33)+.45)
    prepare_pack(threat)
    state("both" if which=="dry" else "empty")
    camera_at(center,16.,0.,49.)

func prepare_pack(threat:Vector2):
    pack.terrain=self
    pack.cast=preload("res://actors.gd").new()
    pack.add_child(pack.cast)
    pack.cast.setup(pack)
    for i in 3:
        var p:Vector2=threat+[Vector2(-.8,.21),Vector2(1.72,.97),Vector2(2.92,-.12)][i]
        pack.roster.append({"id":i+6,"kind":"brute" if i==1 else "hound","pos":p,"face":Vector2(-1.,-.28),"wind":.16})
    pack.tick(.01)

func state(which:String):
    layers["trail"].visible=which in ["both","den"]
    marks.visible=which in ["both","tracks"]
    pack.visible=which in ["both","jetty"]
    for k in beasts:
        beasts[k].visible=(arrangement=="dry" and which in ["both","den"] and k in ["F01","F02","F04"]) or (arrangement=="shore" and which=="hook" and k=="F03")
    if strip:strip.visible=arrangement=="shore" and which=="hook"
    update_floor()

var running:=false


func add_beast(version:String):
    var code:=version.left(3)
    var animal=preload("res://performer.gd").new()
    add_child(animal)
    animal.name=code
    if not animal.start(code,"res://animals/"+version+".glb",known[code]):
        animal.free()
        push_error("Could not instantiate "+version)
        return
    beasts[code]=animal
    if code=="F01":
        animal.origin=floor_at(DRY+Vector2(2.26,.79))
        animal.rotation.y=deg_to_rad(-38.)
    elif code=="F02":
        animal.origin=floor_at(DRY+Vector2(4.16,-.57))
        animal.rotation.y=deg_to_rad(126.)
    elif code=="F04":
        animal.origin=roost.to_global(Vector3(0.,1.422,1.66))
        animal.basis=roost.basis
    elif code=="F03":
        animal.origin=floor_at(JETTY+Vector2(1.46,1.37))
        animal.rotation.y=deg_to_rad(-32.)
        strip=preload("res://grip.gd").new()
        add_child(strip)
        strip.start(animal,"res://animals/F03_v01.grip.json")
        strip.visible=false
        animal.visible=false
    if code=="F04":animal.play_take(0.)
    else:animal.move_at(0.)
    if code=="F02":
        var edge=animal.origin+animal.basis*(animal.step*3.+animal.braking+Vector3(0,0,.565))
        slit=geo("B01",edge,126.,Vector3(1.25,1.,1.))
        # Two nearly parallel curls thrown off by the paired teeth.
        for i in [0,1]:
            var ref=edge+animal.basis*Vector3(-.31+i*.053,.012,-.445-i*.026)
            var swarf:=SurfaceTool.new()
            swarf.begin(Mesh.PRIMITIVE_TRIANGLES)
            for k in 20:
                var t=k/19.
                var l=ref+animal.basis*Vector3(t*.046,.016*(1.-cos(t*6.82)),t*.159)
                var rho=animal.basis*Vector3(.013-.002*i,.0,-.013)
                swarf.add_vertex(l)
                swarf.add_vertex(l+rho)
                if k>0:
                    var z=k*2
                    for p in [z-2,z-1,z,z,z-1,z+1]:swarf.add_index(p)
            swarf.generate_normals()
            var bark=basic("c99863")
            bark.cull_mode=BaseMaterial3D.CULL_DISABLED
            show_mesh(swarf.commit(),Vector3.ZERO,bark)
    update_floor()

func camera_at(where:Vector3,span:float,heading:float,angle:float):
    camera_heading=heading
    look(where,span,heading,angle)
    # A sectional view of the gallery. Foreground walls still cast their shadows.
    var towards=Vector3(sin(deg_to_rad(heading)),0.,cos(deg_to_rad(heading)))
    var tan_a=tan(deg_to_rad(angle))
    for index in sightlines.size():
        var cliff=sightlines[index]
        var bbox:AABB=cliff.global_transform*cliff.get_aabb()
        var pt=bbox.get_center()
        var d=towards.dot(pt-where)
        var r=.5*absf(bbox.size.dot(towards.abs()))
        var top=bbox.end.y-where.y
        var cut=d>maxf(.6,r*.35) and d-r<maxf(10.,top/tan_a+2.) and top>maxf(.35,(d-r*.73)*tan_a-1.6)
        if span<6.:cut=d>1. and d-r<maxf(11.,top/tan_a+2.)
        if arrangement=="dry" and d>0. and d<14. and top>2.65 and span>=6.:
            cut=cut or (d-r<6.4 and top>2.94)
        if skirting[index]:skirting[index].visible=cut and span>=6. and (span>=12. or top>6.)
        cliff.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if cut else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
    if span<6.:
        for obj in geology.values():
            for asset_node in obj:
                var loc=asset_node.position
                var tag=String(asset_node.name)
                var front=towards.dot(loc-where)
                asset_node.visible=(front<1.6 or loc.distance_to(where)>18. or asset_node==slit)
    else:
        for objs in geology.values():
            for piece in objs:piece.visible=true
    var v0=cam.unproject_position(where)
    var v1=cam.unproject_position(where+Vector3.UP*1.75)
    print("SCALE ",span," height ",v0.distance_to(v1)," px")

func update_floor():
    var points:=PackedVector3Array()
    for code in ["F01","F02","F03","F04","F05"]:
        if beasts.has(code) and beasts[code].visible:
            points.append(beasts[code].position)
        else:points.append(Vector3(222,0,222))
    ground_mat.set_shader_parameter("bodies",points)

func place_take(t:float):
    for animal in beasts.values():animal.play_take(t)
    if strip:strip.fit(t-3.4)
    update_floor()
