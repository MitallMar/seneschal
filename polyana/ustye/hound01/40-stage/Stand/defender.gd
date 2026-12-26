extends RefCounted
## Only the study's shield bearer. Coordinates follow the approaching animal (-Z).
var actor:Node3D
var part={}
var rest={}
var base_y=0.
var shield_faces
var site=Vector3.ZERO
var contact=Vector3.ZERO
var ridge=Vector3.ZERO
var event_at=0.
var alignment=0.
var sign_x=1.
var centre=Vector3.ZERO

func build(field):
    actor=field.stand_in("radan")
    base_y=actor.position.y
    actor.rotation.y=PI
    for m in actor.find_children("*","MeshInstance3D",true,false):
        part[m.name]=m
        rest[m.name]=m.transform
    for key in ["Pick","Pack","Sheath"]:part[key].visible=false
    shield_faces=part.GearL.mesh.get_faces()
    act("hold",0.)
    return self

func leg(side:String,dx:float,dz:float,drop:float,lift:float):
    var leg_node=part["Thigh"+side]
    var calf=part["Shin"+side]
    var boot=part["Foot"+side]
    var s=rest["Shin"+side].origin
    var e=rest["Foot"+side].origin
    var upper=s.length()
    var lower=e.length()
    var h=-s.y-e.y-drop-lift
    var f=dz-s.z-e.z
    var x=-dx
    var axis=Vector3(x,-h,-f)
    var length=clampf(axis.length(),absf(upper-lower)+.005,upper+lower-.0001)
    var p=axis.normalized()
    var ahead=Vector3.FORWARD
    var j=(ahead-p*ahead.dot(p)).normalized()
    var along=(upper*upper+length*length-lower*lower)/(2.*length)
    var joint=p*along+j*sqrt(maxf(0.,upper*upper-along*along))
    leg_node.position=rest["Thigh"+side].origin-Vector3.UP*drop
    leg_node.basis=Basis(Quaternion(s.normalized(),joint.normalized()))
    var shin_basis=Basis(Quaternion(e.normalized(),(axis-joint).normalized()))
    calf.basis=leg_node.basis.inverse()*shin_basis
    boot.basis=shin_basis.inverse()

func act(mode:String,time:float):
    var passed=mode in ["miss","escape"]
    var offset=time-event_at
    var recoil=0.
    var shove=0.
    if mode=="strike":
        recoil=(1.-pow(1.-clampf(offset/.079,0.,1.),2.))*(1.-smoothstep(.085,.44,offset))
        shove=(1.-pow(1.-clampf(offset/.206,0.,1.),2.))*.54
    var lateral=0.
    var lift=0.
    var wind=0.
    if passed:
        lateral=smoothstep(.0,.354,time)*sign_x
        lift=sin(PI*smoothstep(.0,.39,time))
    elif mode=="interrupt":
        wind=smoothstep(0.,.165,time)*(1.-smoothstep(.165,.52,time))
    var crouch=.242+.034*recoil+.026*lift-.078*wind
    var travel=Vector3(.88*lateral,base_y,-shove-.23*absf(lateral))
    actor.position=site+travel
    var s=actor.scale.x
    for side in ["L","R"]:
        var leading=(side=="L")== (sign_x>0.)
        var u=smoothstep(-.012,.253,time) if leading else smoothstep(.124,.43,time)
        var v=smoothstep(-.012,.21,offset) if side=="R" else smoothstep(.114,.36,offset)
        var up=sin(PI*u)*.12 if passed else (.083*sin(PI*v) if mode=="strike" else .0)
        var dx=.88*sign_x*u if passed else 0.
        var dz=(-.23*u if passed else (-.54*v if mode=="strike" else .0))
        var stagger=.085 if side=="L" else -.085
        leg(side,(dx-travel.x+(.059 if side=="L" else -.059))/s,(dz-travel.z+stagger)/s,crouch,up)
    part.Chest.position.y=rest.Chest.origin.y-crouch
    part.Chest.rotation=Vector3(-.12+.22*recoil-.18*lift,-.21+.23*wind-.23*lateral,-.117*recoil+.16*sign_x*lift)
    part.Head.rotation=Vector3(-.21-.11*recoil,.16-.28*lateral,0.)
    part.ArmL.rotation=Vector3(.27-.36*recoil+.37*wind,-.16,-.072)
    part.HandL.rotation=Vector3(-1.06-.30*recoil,-.62,.02)
    part.GearL.global_basis=Basis(Vector3.RIGHT,-.97+.28*recoil-.2*wind)*Basis(Vector3.UP,PI/2.)*s
    part.ArmR.rotation=Vector3(.12+.24*wind,.085,.07)
    part.HandR.rotation=Vector3(-.31,-.13,.02)
    part.GearR.rotation=Vector3(.71+wind,-.56,.31)

func pierce(pt:Vector3):
    var g=part.GearL
    var ray=Vector3(pt.x,pt.y,g.global_position.z)
    var start=g.to_local(ray+Vector3.BACK*2.)
    var end=g.to_local(ray+Vector3.FORWARD*2.)
    var z=-INF
    for i in range(0,shield_faces.size(),3):
        var hit=Geometry3D.segment_intersects_triangle(start,end,shield_faces[i],shield_faces[i+1],shield_faces[i+2])
        if hit!=null:
            z=maxf(z,g.to_global(hit).z)
    return z

func place(p:Vector3,t:float,outer:Vector3):
    event_at=t
    contact=p
    site=Vector3.ZERO
    act("hold",0.)
    var shield=part.GearL
    var box=shield.global_transform*shield.get_aabb()
    # The tapered point sits well to one side of the shield's bounding box.
    # Aim at the visible rim at tooth height, not the box centre.
    var lo=INF
    var hi=-INF
    for i in range(0,shield_faces.size(),3):
        for j in 3:
            var u=shield.to_global(shield_faces[i+j])
            var v=shield.to_global(shield_faces[i+(j+1)%3])
            if (u.y-p.y)*(v.y-p.y)<=0. and absf(v.y-u.y)>.000001:
                var x=lerpf(u.x,v.x,(p.y-u.y)/(v.y-u.y))
                lo=minf(lo,x)
                hi=maxf(hi,x)
    if not is_finite(lo):
        push_error("No shield at bite height")
        return
    site.x=p.x-lerpf(lo,hi,.34)
    act("hold",0.)
    ridge=outer
    var front=pierce(outer)
    if not is_finite(front):
        push_error("No shield face at "+str(p)+" "+str(box))
        return
    site.z=outer.z-front
    act("hold",0.)
    alignment=pierce(outer)-outer.z
    centre=part.GearL.global_position
