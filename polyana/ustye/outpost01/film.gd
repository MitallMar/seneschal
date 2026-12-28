extends "res://post.gd"
var frame_nr:=0
var trajectory:Array=[]
var short_run:=false
var take_root:String
var test_points:=[0,125,229,333,444,536,657,762,858,942,1028,1116,1219,1320,1439]
var sparks:=MultiMeshInstance3D.new()
func _ready():
    var args:=OS.get_cmdline_user_args()
    short_run=args.has("--contact")
    take_root=args[args.find("--scene")+1]
    trajectory=JSON.parse_string(FileAccess.get_file_as_string(take_root+"/flight.json"))
    super._ready()
    gui.visible=false;mode="film"
    camera.keep_aspect=Camera3D.KEEP_HEIGHT
    for o in end_wall:o.visible=true
    for o in overhead:o.visible=true
    party.visible=true;hand.visible=false
    camera.near=.08
    env.glow_intensity=.48
    env.glow_bloom=.017
    env.fog_density=.0054
    env.fog_light_color=Color("657b90")
    env.fog_light_energy=.48
    env.tonemap_exposure=.985
    env.ssao_intensity=2.64
    env.ssao_radius=.71
    env.volumetric_fog_enabled=true
    env.volumetric_fog_density=.0105
    env.volumetric_fog_albedo=Color("9fb2ca")
    env.volumetric_fog_length=52
    env.volumetric_fog_anisotropy=.28
    env.volumetric_fog_ambient_inject=.23
    env.volumetric_fog_temporal_reprojection_enabled=false
    for x in get_children():
        if x is OmniLight3D:x.light_volumetric_fog_energy=.19
    for x in lamps:x.light_volumetric_fog_energy=.125
    get_viewport().use_taa=not short_run
    for o in fire:o.set_meta("origin",o.transform)
    var torch_lamp:=lamp(Vector3(-2,1.2,-21),Color("ccdaff"),2.42,8.4,true,.39)
    torch_lamp.light_volumetric_fog_energy=.21
    add_child(sparks)
    var mm:=MultiMesh.new()
    mm.transform_format=MultiMesh.TRANSFORM_3D
    var speck:=QuadMesh.new();speck.size=Vector2(.016,.016)
    var light:=StandardMaterial3D.new()
    light.billboard_mode=BaseMaterial3D.BILLBOARD_ENABLED
    light.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    light.albedo_color=Color("ffb757")
    light.emission_enabled=true;light.emission=Color("ff8a2b");light.emission_energy_multiplier=3
    speck.material=light;mm.mesh=speck;mm.instance_count=96
    sparks.multimesh=mm;sparks.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    pose(0)
    print("CINEMA ",trajectory.size()," ",get_viewport().size," contact=",short_run)
func _unhandled_input(_e):
    pass
func _process(_dt):
    if not trajectory.size():return
    var index:int=test_points[mini(frame_nr,test_points.size()-1)] if short_run else clampi(frame_nr,0,1439)
    pose(index)
    if index==1439:print("FLIGHT_END ",frame_nr," ",camera.position)
    frame_nr+=1
func pose(i:int):
    var row:Array=trajectory[i]
    var t:=i/60.0
    camera.position=Vector3(row[0],row[2],-row[1])
    camera.rotation=Vector3(deg_to_rad(row[4]),-deg_to_rad(row[3]),0)
    camera.fov=float(row[5])
    for j in lamps.size():
        lamps[j].light_energy=4.21+.364*sin(t*12.7+j)+.21*sin(t*17.36+j*3)+.19*sin(t*4.3+j*5.73)
        lamps[j].position=vec(records.pitch[j])+Vector3(.028*sin(15*t+j),.047*sin(12*t+j),.02*cos(21*t+j))
    for j in fire.size():
        var m:Transform3D=fire[j].get_meta("origin")
        var h:=1+.051*sin(14*t+j)+.042*sin(20.3*t+j*.71)
        m.basis=Basis.from_scale(Vector3(1,h,1))
        m.origin.y+=1.766*(1-h)
        m.origin.x+=.016*sin(t*11.57+j)
        fire[j].transform=m
    for j in 96:
        var q:=j%3
        var f:=fposmod((t*(.94+.28*cos(j))+.617*j),1.)
        var p:=vec(records.pitch[q])+Vector3(.19*f+.063*sin(12*f+j),.99*f-.152+.31*sin(j)*f,.077*cos(9*f+j))
        var sz:float=(.21+.63*absf(sin(j*6.92)))*sin(PI*f)
        sparks.multimesh.set_instance_transform(j,Transform3D(Basis.from_scale(Vector3.ONE*maxf(sz,.001)),p))
