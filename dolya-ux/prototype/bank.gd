extends Node3D
# Posed scenes for the UI study. No path or combat resolver is imported.
const Stage = preload("res://still.gd")
const TONES = [Color("edc880"),Color("9fd7c2"),Color("c7b2e4")]
var stage = Stage.new()
var rings = []
var shards = []
var bird = Node3D.new()
var bale = Node3D.new()
var glint
var picked = -1
var current_phase = ""
var landing
var pilings = Node3D.new()
var lamp_echo
var spot = Vector3.ZERO
var zoom = 13.75
var heading = 0.
var lens = 0.
var centre = Vector3(.1,.45,.0)

func compose():
    add_child(stage)
    stage.build(false)
    stage.air.tonemap_exposure=1.02
    spot=Vector3(4.47,.36,stage.toe(4.47)+1.147)
    for child in stage.get_children():
        if child is MeshInstance3D and child.mesh==stage.asset.get("landing"):
            landing=child
        if child is OmniLight3D and is_equal_approx(child.light_energy,.31):
            lamp_echo=child
        if child is MeshInstance3D and child.material_override is StandardMaterial3D:
            var mat=child.material_override
            if mat.emission_enabled and abs(mat.emission_energy_multiplier-.185) < .001:
                shards.append(child)
    for i in 3:
        var rim=TorusMesh.new()
        rim.inner_radius=.633
        rim.outer_radius=.665
        rim.rings=60
        rim.ring_segments=5
        var mat=StandardMaterial3D.new()
        mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
        mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
        mat.albedo_color=Color(TONES[i],.93)
        var hoop=stage.show_mesh(rim,stage.people[i].position+Vector3.UP*.055,mat)
        hoop.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        rings.append(hoop)
    glint=stage.light(spot+Vector3(0,.27,.54),"a8f4d0",.53,2.1)
    add_child(pilings)
    if landing:
        pilings.transform=landing.transform
        for side in [-1,1]:
            for pos in [.5,2.1]:
                var pole=CylinderMesh.new()
                pole.height=.84
                pole.top_radius=.105
                pole.bottom_radius=.12
                solid(pilings,pole,Vector3(side*.92,-.42,pos),"60472e")
        for i in 2:
            var board=solid(pilings,BoxMesh.new(),Vector3(-.2,.068,-1.67+i*.336),"806a4d",Vector3(1.46,.138,.32))
            board.rotation.y=i*.32
    pilings.visible=false
    add_child(bird)
    make_bird()
    add_child(bale)
    make_bale()
    bird.visible=false
    bale.visible=false
    aim_camera()

func aim_camera():
    stage.look(centre,zoom,heading,49.)

func adjust(scale_delta,angle_delta):
    zoom=clampf(zoom+scale_delta,11.5,20.0)
    heading=clampf(heading+angle_delta,-17,17)
    aim_camera()

func pixel(p):
    return stage.cam.unproject_position(p)*Vector2(1600,900)/get_viewport().get_visible_rect().size

func focus():
    return pixel(spot+Vector3.UP*.64)

func member(i):
    return pixel(stage.people[i].position)

func sync(trip,active):
    visible=not trip.city()
    if not visible: return
    for i in rings.size():
        rings[i].material_override.albedo_color=Color(TONES[i],1. if i==active else .69)
        rings[i].mesh.inner_radius=.616 if i==active else .64
    var depleted=trip.taken or trip.second
    for shard in shards: shard.visible=not depleted
    glint.visible=not depleted
    if landing:
        landing.visible=not trip.second
        pilings.visible=trip.second
    bird.visible=trip.phase=="danger"
    bale.visible=trip.ground and (not trip.second or trip.investigated)
    var mark_key=trip.phase+str(trip.on_post)+str(trip.injured)
    if current_phase==mark_key: return
    current_phase=mark_key
    var places=[Vector2(2.12,.44),Vector2(-2.45,.61),Vector2(-.22,-.25)]
    var facing=[44.,52.,39.]
    if trip.phase in ["find","danger","hurt","safe","route"] and not trip.second:
        places=[Vector2(2.15,1.08),Vector2(3.63,-1.62),Vector2(1.48,-.77)]
        facing=[-42.,-68.,-39.]
        if trip.phase in ["danger","safe","hurt","route"] and trip.on_post:
            places[0]=Vector2(-2.45,.71)
            facing[0]=70.
        if trip.injured:
            places[0]=Vector2(.12,.45)
            facing[0]=-74.
        if trip.phase=="danger":
            facing[2]=82.
            facing[1]=65.
    if trip.second:
        places=[Vector2(.4,.68),Vector2(2.9,-1.28),Vector2(-1.57,-1.08)]
        facing=[-92.,-63.,-58.]
    for i in 3:
        var x=places[i].x
        var z=stage.way(x)+places[i].y
        var body=stage.people[i]
        body.position=Vector3(x,stage.altitude(x,z),z)
        body.rotation.y=deg_to_rad(facing[i])
        rings[i].position=body.position+Vector3.UP*.052
    var new_mark=stage.people[2].to_global(Vector3(-.472,1.886,-.418))
    stage.lamp.position=new_mark+Vector3(-.14,-.27,.14)
    if lamp_echo:lamp_echo.position=new_mark+Vector3(-.38,.29,.12)
    var bx=-4.95 if trip.on_post else -1.20
    bird.position=Vector3(bx,2.29,stage.way(bx)+2.05)
    bird.rotation=Vector3(.095,.55,.215)
    centre=Vector3(.1,.45,.12) if trip.phase!="find" else Vector3(1.6,.6,1.45)
    aim_camera()

func solid(parent,geom,where,col,scale_v=Vector3.ONE):
    var m=MeshInstance3D.new()
    m.mesh=geom
    m.material_override=stage.basic(col)
    parent.add_child(m)
    m.position=where
    m.scale=scale_v
    return m

func make_bale():
    bale.position=Vector3(3.26,.21,stage.way(3.26)+1.19)
    bale.rotation.y=-.51
    solid(bale,BoxMesh.new(),Vector3.ZERO,"825538",Vector3(.91,.42,.55))
    for f in [-1,1]:
        solid(bale,BoxMesh.new(),Vector3(.275*f,0,0),"c4a372",Vector3(.064,.46,.58))
    solid(bale,BoxMesh.new(),Vector3(0,.161,0),"9f5739",Vector3(.94,.13,.13))

# Atlas 01, first layer. A hooded owl banking across the light, not a second encounter scene.
func down(parent,pos,dims,col,roll=0.,pitch=0.):
    var shape=SphereMesh.new()
    shape.height=1.
    shape.radial_segments=15
    shape.rings=9
    var m=solid(parent,shape,pos,col,dims)
    m.rotation=Vector3(pitch,0,roll)
    return m

func make_bird():
    var crest=Node3D.new()
    bird.add_child(crest)
    down(crest,Vector3(0,0,-.08),Vector3(.65,.61,1.39),"4c392d",0,-.18)
    down(crest,Vector3(0,-.088,.19),Vector3(.6,.58,.84),"ad8959")
    down(crest,Vector3(0,.01,.49),Vector3(.84,.72,.68),"544335")
    down(crest,Vector3(0,-.013,.661),Vector3(.77,.59,.48),"be9965",0,.23)
    down(crest,Vector3(0,-.105,.897),Vector3(.106,.21,.17),"c7913e",0,-.32)
    for s in [-1.,1.]:
        down(crest,Vector3(.173*s,.01,.825),Vector3(.357,.411,.208),"efd79c",-.28*s,.12)
        down(crest,Vector3(.154*s,.047,.908),Vector3(.204,.167,.1),"29221d")
        down(crest,Vector3(.15*s,.049,.949),Vector3(.097,.107,.041),"f59a2c")
        down(crest,Vector3(.15*s,.049,.965),Vector3(.054,.083,.012),"150f0b")
        down(crest,Vector3(.167*s,.064,.63),Vector3(.387,.52,.56),"715033",-.43*s)
        down(crest,Vector3(.174*s,.166,.872),Vector3(.454,.111,.181),"8a623b",.48*s)
        down(crest,Vector3(.29*s,.279,.56),Vector3(.189,.374,.279),"4d3222",-.51*s)
        down(crest,Vector3(.105*s,-.28,.21),Vector3(.186,.25,.367),"816b50",0,.28)
        for t in [-1.,1.]:
            down(crest,Vector3(.11*s+t*.049,-.34,.407),Vector3(.045,.15,.187),"c39450",0,.64)
    crest.rotation.x=-.14
    var surface=SurfaceTool.new()
    surface.begin(Mesh.PRIMITIVE_TRIANGLES)
    for side in [-1.,1.]:
        var inner=Vector3(.15*side,.06,.36)
        var elbow=Vector3(.86*side,.27,.54)
        var hand=Vector3(1.43*side,.59,.36)
        # Primaries open downstream, secondaries are shorter and slightly scalloped.
        for j in 17:
            var u=j/16.
            var start=inner.lerp(elbow,u*1.72) if u<.58 else elbow.lerp(hand,(u-.58)/.42)
            var tip=Vector3(side*(.21+2.01*u),.125+.72*pow(u,2.4),-.79+u*.36+.8*pow(u,8.0))
            feather(surface,start,tip,.139+.035*cos(u*PI),.075,"65503d" if j%2 else "765f45",j,side)
        for row in 3:
            for j in 18-row*2:
                var u=j/(17.-row*2)
                var start=inner.lerp(elbow,u*1.72) if u<.58 else elbow.lerp(hand,(u-.58)/.42)
                start+=Vector3(0,.072+row*.061,-.018*row)
                var tip=Vector3(side*(.19+u*(1.9-row*.35)),.197+.66*u*u+row*.092,-.44+.24*row+u*.35+.46*pow(u,6))
                feather(surface,start,tip,.112,.116,["8c6941","634b30","9f744b"][row],j+row,side)
        for j in 5:
            var u=j/5.
            var tip=Vector3(side*(.07+.38*u),-.13+.096*u,-1.34+.16*u)
            feather(surface,Vector3(.1*side,.095,-.38),tip,.109,.024,"77583d",j,side)
    surface.generate_normals()
    var fan=solid(bird,surface.commit(),Vector3.ZERO,"ffffff")
    fan.material_override.cull_mode=BaseMaterial3D.CULL_DISABLED
    fan.material_override.vertex_color_use_as_albedo=true
    fan.material_override.vertex_color_is_srgb=false
    var fill=OmniLight3D.new()
    fill.light_color=Color("f7c693")
    fill.light_energy=1.09
    fill.omni_range=3.1
    bird.add_child(fill)
    fill.position=Vector3(0,1.48,1.78)

func feather(st,p,q,width,arch,tone,index,side):
    var axis=q-p
    var edge=Vector3(-axis.z,0,axis.x).normalized()*width
    var prev=[]
    var base=Color(tone)
    var marks=[.84,1.09,.92,1.2,.73,.92,1.29,.62,1.23,.83]
    for j in 11:
        var t=j*.1
        var mid=p+axis*t+Vector3(0,arch,.081)*sin(t*PI)
        var wing=edge*(.38+.63*sin(pow(t,1.65)*PI))*(.1 if j==10 else 1.)
        var coords=[mid-wing,mid+Vector3.UP*.036,mid+wing]
        if j>0:
            var pigment=base*marks[j-1]*(.87+.09*(index%3))
            if j==10 and index%3==0: pigment=Color("d8b880")
            for k in 2:
                for v in [prev[k],coords[k],coords[k+1],prev[k],coords[k+1],prev[k+1]]:
                    var c=pigment*(.83 if k==0 else 1.09)
                    if side<0:c=c*1.10
                    c.a=1.
                    st.set_color(c.srgb_to_linear())
                    st.add_vertex(v)
        prev=coords
