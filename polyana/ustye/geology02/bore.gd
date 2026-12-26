extends "res://sector.gd"
var shell:MeshInstance3D
var band:ShaderMaterial
var party:=[]
var mesh_variant:=[]
var roof_max:=0.
var foot_width:=0.
const SAMPLES:=84
const STEPS:=256

func _init():
    names=["Ширина хода","Округлость","Наклон пластов","Направление пластов","Изгиб хода","Следы вымывания"]
    titles=["Изнутри","Срез","Камера сверху","У стены","Обратно","Излучина"]
    cameras=["Теснина","Широкий ход","Промоина"]
    limits=[[6.,15.,.1],[0.,1.,.01],[-38.,38.,1.],[-180.,180.,1.],[0.,1.,.01],[0.,1.,.01]]
    initial=[10.,.91,12.,36.,.78,.65]
    defaults=[[6.8,.34,8.,-63.,.58,.36],[14.,.96,12.,37.,.7,.67],[9.2,1.,-19.,55.,1.,1.]]
    tips=["Расстояние между боками по номинальному сечению.","Плавный переход между плоским полом и круглым сводом.","Наклон осадочных пластов.","Ориентация структуры камня.","Меняет изгиб оси по длине хода.","Сила выемок и неровностей вдоль стен."]
    a_text="Скрыть свод"
    b_text="Без фигур"

func axis_x(z:float)->float:
    return params[4]*(3.22*sin(z*.143)+1.16*sin(z*.23+.48)+.45*sin(z*.41))

func floor_at(z:float)->float:
    return .039*z+.48*sin(.183*z)-.16*sin(.4*z)

func edge(a:float,z:float)->Vector3:
    var r:float=params[0]*.5
    var roundness:float=params[1]
    var erode:float=params[5]
    var c:=cos(a)
    var s:=sin(a)
    var expn:=lerpf(.39,1.,roundness)
    var flank:=signf(s)*pow(absf(s),expn)
    var vertical:=signf(c)*pow(absf(c),expn)
    var portion:=1.-vertical
    var upper:=smoothstep(.15,.83,portion)
    var ripple:=.32*sin(a*3.+z*.32)+.41*sin(a*2.-z*.52)+.18*sin(a*6.-z*.9)+.064*cos(a*14.+z*1.83)
    var shell_scale:=1.+.065*sin(.37*z+.64)+.052*cos(z*.61)+.076*sin(z*.168+.35)
    var worn:=erode*(ripple*.40+.048*sin(25.*a-.69*z)+.045*cos(16.*a+2.32*z))
    var recess:=.82*pow(maxf(0.,cos(.37*z-1.6)),4.)*smoothstep(.48,.91,absf(s))
    var radius:=r*shell_scale+worn*(.23+.77*upper)+recess
    var x:=flank*radius
    var y:=portion*r*(.91+.106*sin(z*.17+.9))+.74*worn*upper
    y+=.033*sin(2.*x+.25*z)+.053*cos(.82*x-.54*z)
    y-=.13*exp(-pow(absf(x+.85+.62*sin(z*.35)),2.)*3.)*erode*(1.-upper)
    return Vector3(axis_x(z)+x,floor_at(z)+y,z)

func toe(x:float,z:float)->Vector3:
    var a:=asin(signf(x)*pow(clampf(absf(x)/(params[0]*.49),0.,.94),1./lerpf(.39,1.,params[1])))
    return edge(a,z)

func readout(i:int)->String:
    if i==0:return ("%.1f м"%params[i]).replace(".",",")
    if i in [2,3]:return "%d°"%roundi(params[i])
    return "%d %%"%roundi(params[i]*100.)

func info()->Array:
    return ["Поперечное сечение","Ширина у отряда",("%.1f м"%foot_width).replace(".",","),"Высота свода",("%.1f м"%roof_max).replace(".",","),"Длина участка","80 м"]

func redraw():
    var key:=[params[0],params[1],params[4],params[5],toggle_a,toggle_b]
    if mesh_variant==key:
        update_materials()
        return
    mesh_variant=key
    new_pass()
    party.clear()
    var m:=surface(0,1.3,1.,.91)
    band=m
    var bank:=surface(2,1.,.38,.8)
    var chips:=surface(6,1.)
    var rows:=[]
    var cap:=PI if not toggle_a else PI*.56
    var slices:=SAMPLES if not toggle_a else 54
    for i in STEPS+1:
        var z:=-40.+80.*i/STEPS
        var ring:=PackedVector3Array()
        for j in (slices if not toggle_a else slices+1):
            ring.append(edge(lerpf(-cap,cap,float(j)/slices),z))
        rows.append(ring)
    shell=surface_grid(rows,band,true,not toggle_a)
    shell.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    roof_max=edge(PI,0.).y-edge(0.,0.).y
    foot_width=edge(PI*.5,0.).x-edge(-PI*.5,0.).x
    # Isolated rubble at bends. Leave most of the transition into the wall intact.
    var stones:=[]
    for j in 1360:
        var z:=rng.randf_range(-32.,35.)
        var bank_side:=1. if j%2 else -1.
        var drift:=.5+.5*cos(z*.76+bank_side*1.78)
        var arc:=rng.randf_range(.29,.80) if j%5==1 else rng.randf_range(.29,.52)+.18*drift
        if absf(z)<4. and arc<.5:continue
        var p:=edge(arc*bank_side,z)
        var k:=.022+.38*pow(rng.randf(),2.6)*(.09+.91*drift*drift)
        var b:=Basis.from_euler(Vector3(.15,j*.63,arc*bank_side)).scaled_local(Vector3(k,k*.52,k*.93))
        stones.append(Transform3D(b,p-Vector3.UP*.016))
    var mm:=MultiMesh.new()
    mm.transform_format=MultiMesh.TRANSFORM_3D
    mm.mesh=host.fragments(3)
    mm.instance_count=stones.size()
    for i in stones.size():mm.set_instance_transform(i,stones[i])
    var clusters:=MultiMeshInstance3D.new()
    clusters.multimesh=mm
    clusters.material_override=chips
    built.add_child(clusters)
    for i in 54:
        var z:=rng.randf_range(-34.,34.)
        if absf(z)<5.:continue
        var sign_a:=1. if i%2 else -1.
        var pt:=edge(sign_a*rng.randf_range(.41,.89),z)
        var size:=rng.randf_range(.33,1.53)
        boulder(i,pt+Vector3(sign_a*.17,-.17,0.),Vector3(1.,.91,1.93)*size,z,.3*sign_a,bank)
    for side in [-1,1]:
        var z:float=side*39.
        for j in 7:
            var a:=j*TAU/7.
            var p:=edge(a,z)
            var k:float=params[0]*.72
            boulder(j,p,Vector3(k,k*1.4,k*.9),a,.27,bank)
    for d in [["mage",-.41,1.65,-22.],["guard",1.34,-.38,141.],["scout",-.81,-2.4,-21.]]:
        var p:=toe(d[1],d[2])
        var obj:=person(d[0],p,d[3])
        # A soft, surface-following contact shadow below each stance.
        var ground:=PlaneMesh.new()
        ground.size=Vector2(1.22,.91)
        var contact:=ShaderMaterial.new()
        contact.shader=preload("res://contact.gdshader")
        var shadow:=new_mesh(ground,p+Vector3.UP*.021,contact)
        shadow.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        shadow.visible=not toggle_b
        party.append(obj)
        obj.visible=not toggle_b
    var lamp_pt:Vector3=party[0].to_global(Vector3(-.472,1.886,-.418))
    pool(lamp_pt+Vector3(-.15,-.13,.14),"ffc47d",3.9,params[0]*1.3,false)
    pool(lamp_pt+Vector3(.32,.23,-.16),"ffbb69",.66,4.82)
    for i in range(-4,5):
        if i==0:continue
        var z:=i*8.6
        var cool:=i%3!=0
        pool(Vector3(axis_x(z),floor_at(z)+params[0]*.43,z),"86c6d8" if cool else "f5bb78",5.2 if cool else 3.4,params[0]*1.4)
    pool(Vector3(axis_x(3.),params[0]*.71,3.),"97baca",2.5,params[0])
    air.ambient_light_energy=.126
    air.background_color=Color("111b1f")
    update_materials()

func update_materials():
    super.update_materials()
    if band and not host.classic:
        band.set_shader_parameter("bore",params[4])
        band.set_shader_parameter("wear_depth",params[5])

func camera_at():
    if idx in [0,4,5]:
        cam.projection=Camera3D.PROJECTION_PERSPECTIVE
        cam.fov=clampf((64. if idx!=5 else 74.)*scale_cam,31.,96.)
        var z:float=[10.9,0.,0.,0.,-9.,-13.][idx]
        z=clampf(z+shift.z,-32.,32.)
        var h:float=minf(params[0]*.38,3.37)
        var eye:=Vector3(axis_x(z)+clampf(shift.x,-1.7,1.7),floor_at(z)+h,z)
        var f:= -1. if idx!=4 else 1.
        var dz:=f*10.
        var target:=Vector3(axis_x(z+dz),floor_at(z+dz)+h*.66,z+dz)
        var axis:=(target-eye).normalized().rotated(Vector3.UP,deg_to_rad(heading))
        axis=axis.rotated(axis.cross(Vector3.UP).normalized(),deg_to_rad(clampf(-pitch,-62.,62.)))
        if host.panel.visible:axis=axis.rotated(Vector3.UP,-deg_to_rad(cam.fov*.206))
        cam.position=eye
        cam.look_at(eye+axis)
    else:
        var z:float=-.2
        var at:=Vector3(axis_x(z),params[0]*.18,z)
        if idx==1:observe(at,16.9,71.,34.,84.)
        elif idx==2:observe(at,23.,-5.,63.,82.)
        else:observe(at+Vector3(-1.,-.64,0.),7.8,46.,30.,70.)
