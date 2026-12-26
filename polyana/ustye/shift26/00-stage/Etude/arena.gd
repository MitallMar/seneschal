extends "res://fork.gd"
## Playable scale studies for the six I-tier families. A single light rig, two fixed cameras.
var samples:={}
var active:=""
var performer
var guard
var battle_yaw:=0.
var previous:=0.
var keyspot:OmniLight3D
var radius_cue:MeshInstance3D
var shadows:ShaderMaterial
var show_markers:=false
var pack_only:=false
var steps:Array=[]
var last_t:=0.
const AIM:=Vector2(29.,-20.72)
const WADER:=Vector2(.92,10.22)

func altitude(x:float,z:float)->float:
    var wet=super.altitude(x,z)
    var distance=WADER.distance_to(Vector2(x,z))
    return lerpf(-.445,wet,smoothstep(1.38,1.94,distance))

func set_unit(code:String,filename:String):
    if code=="M2":return
    var u=preload("res://performer.gd").new()
    add_child(u)
    var role=known.F01 if code=="K01" else known[code]
    if not u.start(code,"res://animals/"+filename+".glb",role):
        push_error("Could not import "+code)
        u.free()
        return
    u.visible=false
    samples[code]=u
    u.name=code
    if code=="K01":u.scale=Vector3.ONE*1.5
    u.play_take(0.)

func yard(code:String):
    active=code
    var shore_visit=code in ["F05","K02","F03"]
    locate("shore" if shore_visit else "dry")
    state("empty")
    for k in samples:samples[k].visible=k==code
    if is_instance_valid(keyspot):keyspot.free()
    if is_instance_valid(guard):guard.free()
    performer=samples.get(code)
    center=floor_at(AIM,.5)
    var p=Vector2(0,0)
    var wait:Vector2=AIM
    var towards=-36.
    if code=="M2":
        pack.visible=true
        pack.roster.resize(2)
        pack.roster[0].kind="hound"
        pack.roster[1].kind="brute"
    if code=="M3":
        p=Vector2(3.12,-.11)
        towards=-89.
        center.y+=.36
    if code=="M4":
        center.y+=.73
        towards=-34.
    if code=="M5":towards=21.
    if code=="M6":towards=-12.
    if code=="F05":
        wait=Vector2(1.01,7.44)
        center=floor_at(WADER,.4)
        towards=-15.
    if code=="F03":
        wait=JETTY
        center=floor_at(JETTY+Vector2(0.,1.65),.45)
        towards=-21.
        performer.scale=Vector3.ONE*1.38
    var group:Array[Vector2]=[wait+Vector2(-3.3,1.75),wait+Vector2(-4.43,.57),wait+Vector2(-5.41,1.71),wait+Vector2(-6.07,-.09)]
    if code=="M3":
        group=[AIM+Vector2(-2.2,2.1),AIM+Vector2(-3.16,1.72),AIM+Vector2(-4.79,1.85),AIM+Vector2(-5.63,.69)]
    if code=="F05":group=[Vector2(1.06,5.06),Vector2(.12,3.98),Vector2(-1.6,4.24),Vector2(-2.73,2.84)]
    if code=="F03":group=[Vector2(-.66,4.53),Vector2(-2.01,3.8),Vector2(-3.52,4.05),Vector2(-5.1,3.32)]
    if performer:
        performer.origin=Vector3(center.x,altitude(center.x,center.z),center.z)+Vector3(p.x,0.,p.y)
        performer.rotation.y=deg_to_rad(towards)
    var team=company
    team.free()
    company=preload("res://company.gd").new()
    add_child(company)
    walkers=group
    company.start(self,group,Vector2(center.x,center.z),false)
    var feet=PackedVector3Array()
    for pos in group:feet.append(floor_at(pos))
    ground_mat.set_shader_parameter("feet",feet)
    lighting(false)
    keyspot=light(center+Vector3(-1.25,4.5,2.7),"e6d7b8",4.48,10.,true)
    keyspot.shadow_bias=.015
    keyspot.shadow_normal_bias=.34
    keyspot.light_size=.072
    take(0.)

func take(t:float):
    last_t=t
    if active=="M2":
        var q=smoothstep(.27,2.82,t)
        var r=smoothstep(2.94,4.15,t)
        var dir=Vector2(-1.,.04).normalized()
        for i in 2:
            var u=pack.roster[i]
            var pt=Vector2(3.32-4.95*q+1.24*r,-.38+1.02*q) if i==0 else Vector2(4.5-3.63*q,-1.18+.007*cos(6.*q))
            u.pos=AIM+pt
            u.face=dir.rotated(-.15)
            var f=pack.cast.figures[u.id]
            f.dir=atan2(-u.face.x,-u.face.y)
            u.moving=t>.15 and t<2.66
            u.wind=.56*smoothstep(2.66,2.88,t)*(1.-r)
            f.gait=pt.x*3.47
            f.elapsed=t
            f.pace=sin(q*PI)
            f.prev=u.pos
        pack.tick(0.)
        for f in pack.cast.figures.values():
            if f.warning:f.warning.visible=false
    else:
        performer.play_take(t)
    var spots=PackedVector3Array()
    for j in 5:spots.append(Vector3(222,0,222))
    if active=="M2":
        spots[0]=pack.cast.figures[6].node.position
        spots[2]=pack.cast.figures[7].node.position
    elif active!="M4" or (t>3.18 and t<4.2):
        spots[0]=performer.position
    ground_mat.set_shader_parameter("bodies",spots)

func direct(n:float,heading:=0.):
    if n==16. or n==32.:
        camera_at(center,n,heading,49. if n==16. else 54.)
        # Keep the front rank visible above the cut wall.
        var eye:=Vector3(sin(deg_to_rad(heading)),0.,cos(deg_to_rad(heading)))
        for i in sightlines.size():
            var rock_piece=sightlines[i]
            var delta=rock_piece.position-center
            var front=eye.dot(delta)
            if active=="M3" and front>1. and front<14. and abs(eye.cross(delta).y)<8.:
                rock_piece.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
                if skirting[i]:skirting[i].visible=false
    else:
        var shot=center
        var angle=32.
        var yaw=heading
        if active=="K01":angle=36.;n=2.31;shot.y-=.13
        if active=="M2":angle=32.;n=6.7;shot.x+=.92
        if active=="M3":angle=29.;n=6.75;shot.y+=.20
        if active=="M4":angle=40.;n=4.82;shot.y+=.47
        if active=="M5":angle=55.;n=3.23;shot.y-=.17
        if active=="M6":angle=36.;n=3.12;shot.y+=.16
        if active=="F05":angle=24.;n=2.31;yaw=14.
        if active=="F03":angle=31.;n=3.35;shot.x-=.83;shot.z-=.16
        camera_at(shot,n,yaw,angle)

func observe():
    var length=4.3 if active=="M2" else performer.duration()
    return float(length)
