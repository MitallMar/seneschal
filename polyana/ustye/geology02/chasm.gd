extends "res://sector.gd"
var spans:=[]
var arches:=[]
var shell_key:=[]
var cliffs:=[]
var segments:=0
var lamps:=[]
var eroded:Material
var vista_light:DirectionalLight3D
var blue_light:DirectionalLight3D
var base_span:Mesh
var floor_mat:ShaderMaterial
var walking:ShaderMaterial
var cliff_mat:ShaderMaterial
var buttress:ShaderMaterial
var lantern:Material
var shore:MeshInstance3D
var water:ShaderMaterial
var stacks:=[]
var fog_scale:=200.
var path_marks:=[]
var offsets:=[]
var travel:=0.

func _init():
    is_high=true
    names=["Перепад высот","Размах карнизов","Наклон пластов","Направление пластов","Глубина обзора","Высота камеры"]
    titles=["Верхняя арка","Вниз","Карниз","Нижнее озеро","Разрез","Над тропой"]
    cameras=["50 м","100 м","500 м"]
    limits=[[50.,500.,5.],[.0,1.,.01],[-38.,38.,1.],[-180.,180.,1.],[60.,620.,5.],[0.,1.,.01]]
    initial=[500.,.67,13.,18.,310.,1.]
    for h in [50.,100.,500.]:
        defaults.append([h,.67,13.,18.,310.,1.])
    tips=["Вертикальное расстояние от верхней арки до нижней площадки.","Меняет ширину карнизов вдоль скал и длину пролётов.","Наклон слоёв породы.","Общее направление падения пластов.","Дальность, на которой уступы скрываются в дымке.","Подъём или спуск камеры вдоль разлома."]
    a_text="Скрыть арки"
    b_text="Без дымки"

func readout(i:int)->String:
    if i==1:return "%d %%"%roundi(params[i]*100.)
    if i in [2,3]:return "%d°"%roundi(params[i])
    return "%d м"%roundi(params[0]*params[i] if i==5 else params[i])

func info()->Array:
    return ["Разлом в разрезе","Высота яруса",readout(0),"Переходы",str(arches.size()) if not toggle_a else "скрыты","Над нижней полкой",readout(5)]

func wave(z:float)->float:
    return 3.*sin(z*.075)+2.*sin(.17*z+.2)

func abut(j:int,side:int)->Vector3:
    var p:Vector3=spans[j]
    return p+Vector3(side*offsets[j],0.,-.18*side*1.94)

func fluting(y:float,z:float,sign_x:int)->float:
    return 2.67*sin(.034*y+.19*z)+1.78*sin(.49*z-.042*y)+3.6*sin(.115*z+1.23*sign_x)+.6*sin(.93*z+.11*y+sin(z))+.21*sin(y*1.48+z)+.26*sin(z*2.7)

func ridge(side:int):
    # A single rough ribbed cliff continues behind all the projecting shelves.
    var rows:=[]
    var rings:=clampi(roundi(height*.54)+30,72,296)
    for i in rings+1:
        var y:=lerpf(-height-17.,43.,float(i)/rings)
        var row:=PackedVector3Array()
        for j in 128:
            var z:=-138.+j*2.
            var x:=wave(z)+side*(37.+fluting(y,z,side)+2.68*cos(z*.021+y*.09))
            row.append(Vector3(x,y,z))
        rows.append(row)
    var wall:=surface_grid(rows,cliff_mat,side<0)
    cliffs.append(wall)

func needle(p:Vector3,h:float,rad:float,id:int,mat:Material):
    # An irregular buttress from vertical ribs with a broken crown.
    var rows:=[]
    const COUNT:=23
    var segments_y:=clampi(roundi(h*.36),8,46)
    for k in segments_y+2:
        var t:=minf(1.,k/float(segments_y))
        var row:=PackedVector3Array()
        for j in COUNT:
            var phi:=j*TAU/COUNT+.165*sin(t*7.+id)
            var ribs:=.68+.19*sin(3.*phi+id+.65*t)+.06*cos(8.*phi-.3*t+id)+.11*sin(5.*phi+id)
            var c:=.83+.18*cos(t*4.3+id)+.054*sin(t*24.+phi*3.+id)
            var r:=rad*ribs*c*(1.16-.24*t)*(1.+.098*sin(t*31.+.44*id)+.052*cos(phi*2.7+t*23.))
            var y:=h*t+rad*pow(t,6.)*(.25*sin(phi*3.+id)+.48*cos(phi+.53*id))+.12*cos(j*1.33+k*2.4)
            if k>segments_y:r=.016;y=h+rad*.28
            row.append(p+Vector3(r*cos(phi)+t*.26*rad*sin(id)+sin(t*12.+id)*.15*rad,y,r*sin(phi)+.23*rad*cos(id+t*14.)))
        rows.append(row)
    var prop:=surface_grid(rows,mat,true,true)
    cliffs.append(prop)

func foot(j:int,t:float)->Vector3:
    var side:=1 if j%2==0 else -1
    var a:=abut(j,side)
    var b:=abut(j+1,side)
    var p:=a.lerp(b,t)
    var bend:=sin(t*PI)
    p.x=lerpf(p.x,wave(p.z)+side*(20.1+2.42*sin(7.*t+j)),smoothstep(.0,.24,bend))
    p.y=lerpf(a.y,b.y,smoothstep(.0,1.,t))+.41*sin(4.*PI*t)
    return p

func shelf(j:int):
    var side:=1 if j%2==0 else -1
    var rows:=[]
    var steps:=56
    var distance:=0.
    var last:=foot(j,0.)
    for m in steps+1:
        var t:=float(m)/steps
        var p:=foot(j,t)
        distance+=p.distance_to(last)
        last=p
        var w:float=4.4+params[1]*10.+1.97*sin(p.z*.29)+.92*sin(j+11.*t)+.38*cos(p.z*1.94)
        var lip:=p.x-side*w*.49
        var edge:=wave(p.z)+side*49.
        var drop:=minf(height/segments*.52,8.+1.9*sin(.34*p.z))
        var profile:=[
            Vector2(edge,.34),Vector2(p.x+side*.61*w,.19),
            Vector2(p.x,.02),Vector2(lip+.53*side,-.04),Vector2(lip,-.53),
            Vector2(lip+.16*side,-1.47),Vector2(lip+side*2.,-.53*drop-1.17),
            Vector2(lip+side*6.37,-drop),Vector2(edge,-drop-2.)]
        var row:=PackedVector3Array()
        for xy in profile:row.append(Vector3(xy.x,p.y+xy.y,p.z))
        rows.append(row)
    travel+=distance
    # Sides alternate, as do the directions of the ramps.
    surface_grid(rows,walking,true)
    for k in 27:
        var u:=(float(k)+.4*sin(k*7.7+j*.19))/27.
        var p:=foot(j,u)
        var inward:float=1.6+params[1]*4.9+.71*sin(p.z*.29)
        var size:=.51+.48*cos(k*.78+j)
        if size>.24:
            boulder(posmod(j+k*3,9),p+Vector3(-side*inward*.73,-1.54+.52*sin(k*2.),.44*cos(j+k)),Vector3(2.1+size,1.9+1.1*size,5.1+2.*size),j*.83+k*.3,side*.33,eroded)
    for q in 7:
        var t:float=.09+q*.134
        var p:=foot(j,t)
        var w:float=4.2+4.4*params[1]
        boulder(j*4+q,p+Vector3(side*w,-1.,.23*sin(q)),Vector3(8.7,6.1+3.*cos(t*6.5),12.),q*1.7,-side*.19,buttress)
        if q%3==1:beacon(p+Vector3(.34*side,0.,0.),.85)

func beacon(p:Vector3,s:float):
    var rod:=CylinderMesh.new()
    rod.top_radius=.075*s
    rod.bottom_radius=.11*s
    rod.height=1.86*s
    rod.radial_segments=7
    new_mesh(rod,p+Vector3.UP*.89*s,basic("493b2c"))
    var fire:=BoxMesh.new()
    fire.size=Vector3(.27,.44,.27)*s
    new_mesh(fire,p+Vector3.UP*1.91*s,lantern)
    lamps.append(p+Vector3.UP*1.91*s)

func build_arch(j:int):
    var p:Vector3=spans[j]
    var scale_v:=Vector3(offsets[j]/7.,minf(2.52,offsets[j]/7.),1.94)
    var bridge:=new_mesh(base_span,p,walking)
    bridge.scale=scale_v
    arches.append(bridge)
    for side in [-1,1]:
        var v:=abut(j,side)
        var thickness:float=5.8+params[1]*2.7
        var fins:=[]
        var depth:=clampf(height/segments*.83,12.,47.)
        for k in 21:
            var u:=k/20.
            var ring:=PackedVector3Array()
            var reach:float=side*(2.5+17.*pow(u,1.34))
            var slope:=.32+u*depth
            for n in 26:
                var a:=TAU*n/26.
                var r:=1.+.19*sin(3.*a-.64*u+j)+.11*sin(7.*a+1.9*j)+.079*cos(5.3*k+a)
                var x:=cos(a)*r*(4.41+4.62*u)
                var z:=sin(a)*r*(4.21+2.44*sin(u*6.7+j)+2.8*u)
                ring.append(v+Vector3(reach+x,-slope,z+.48*sin(u*7.+j)))
            fins.append(ring)
        surface_grid(fins,buttress,false,true)
        for k in 4:
            var h:=float(k)+1.
            boulder(j*4+k,v+Vector3(side*(4.+.72*h),-1.6-h*.83,-2.14),Vector3(6.7,4.78,7.1+h*.24),j*.83+h*.58,-side*.27,buttress)
        var rings:=[]
        for i in 12:
            var t:=float(i)/11.
            var base:=v+Vector3(t*side*maxf(15.,49.-absf(v.x)),0.,0.)
            var w:=thickness*(.57+.39*t+.056*sin(t*9.67))
            var row:=PackedVector3Array()
            for u in [Vector2(-1.,-2.6),Vector2(-1.06,-.68),Vector2(-.9,-.08),Vector2(0.,-.03),Vector2(.94,-.09),Vector2(1.02,-.7),Vector2(.89,-2.5)]:
                row.append(base+Vector3(0.,u.y,w*u.x))
            rings.append(row)
        surface_grid(rings,walking,side<0)
        beacon(v+Vector3(.95*side,0.,2.15),1.2)
        for k in 6:
            var t:=k/5.
            var x:float=side*offsets[j]*(1.-.19*t)
            boulder(j+7*k,p+Vector3(x,-1.5-.46*cos(9.*t),2.24-.7*t),Vector3(2.6,2.,2.46),j+t,.25,walking)

func redraw():
    var key:=[params[0],params[1]]
    if shell_key==key:
        update_materials()
        for ar in arches:ar.visible=not toggle_a
        return
    shell_key=key
    new_pass()
    spans.clear()
    arches.clear()
    lamps.clear()
    cliffs.clear()
    offsets.clear()
    height=params[0]
    segments=clampi(roundi(height/61.),3,9)
    travel=0.
    cliff_mat=surface(2,5.3,0.,.72)
    walking=surface(3,2.)
    eroded=surface(0,2.3)
    buttress=surface(0,3.8)
    var dark:=surface(1,6.2)
    lantern=basic("ffc177")
    lantern.emission_enabled=true
    lantern.emission=Color("ffb456")
    lantern.emission_energy_multiplier=4.6
    base_span=host.deck.mesh
    for i in segments+1:
        var z:float=(37. if i%2==0 else -51.)+6.6*sin(8.6*i)
        var p:=Vector3(wave(z),-height*i/segments,z)
        spans.append(p)
        offsets.append(20.3-params[1]*5.6+2.7*sin(i*1.4))
    ridge(1)
    ridge(-1)
    for side in [-1,1]:
        for i in range(22):
            var z:float=-104.+i*9.34
            var x:float=wave(z)+side*(33.45+5.23*sin(i*7.9+side))
            var peak:float=10.+26.*sin(4.44*i)+7.*cos(i*13.53)
            needle(Vector3(x,-height-19.,z),height+peak+19.,10.+3.*sin(i*4.2),i*3+side,dark if i%4==0 else buttress)
    for i in 15:
        var x:float=(i%8)*13.-46.
        var z:float=-94.-floorf(i/8.)*24.+sin(2.3*i)*5.
        needle(Vector3(x,-height-20.,z),height+43.+26.*sin(15.*i),rng.randf_range(14.,21.),i,cliff_mat)
    for i in segments+1:
        build_arch(i)
        if i<segments:shelf(i)
        var p:Vector3=spans[i]
        pool(p+Vector3(0,6.,-2.),"9cd9ee",7.3,26.)
        for side in [-1,1]:
            var b:=abut(i,side)
            pool(b+Vector3(0,3.,2.),"ffb560",5.5,12.)
    for j in arches.size():
        for k in range(15):
            var t:float=k/7.-1.+.041*cos(k*1.78+j)
            if absf(t)<.39 or (k+j)%5==0:continue
            var side:=1 if k%2 else -1
            var centre:float=.99*(1.-t*t)+.18*sin(5.*t)
            var half:float=.985+1.23*t*t+.076*sin(17*t)+.093*cos(6*t)
            var p:Vector3=spans[j]+Vector3(t*offsets[j],-.56-.27*abs(t),1.94*(centre+side*half*.91))
            var ledge:MeshInstance3D=boulder(posmod(j+k,9),p,Vector3(2.76+1.14*sin(j+2.*k),.88+.4*cos(k),1.69),k*.31,.22,eroded)
            ledge.reparent(arches[j],true)
    for k in 3:
        var x:float=[-1.8,.15,2.4][k]
        var t:float=x/offsets[0]
        var pt:Vector3=spans[0]+Vector3(x,(.24*(1.-t*t)+.026*cos(12.*t))*arches[0].scale.y,1.94*(.99*(1.-t*t)+.18*sin(5.*t)))
        var fig:=person(["mage","guard","scout"][k],pt,[-95.,47.,34.][k])
        if k==0:pool(fig.to_global(Vector3(-.44,1.91,-.43)),"ffb65c",3.9,8.2)
    for i in range(-4,5):
        needle(Vector3(i*11.,-height-19.,97.+sin(i)*5.),height+33.,14.6,i*5,cliff_mat)
    water=host.copy_material(host.water_new,preload("res://pool.gdshader"),["source","grit","clock"])
    var plane:=PlaneMesh.new()
    plane.size=Vector2(137,299)
    shore=new_mesh(plane,Vector3(0.,-height-1.72,0.),water)
    shore.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    for i in 21:
        var a:=i*2.17
        boulder(i,Vector3(sin(a)*21.,-height-4.,cos(a)*59.),Vector3(4.,4.+8.*absf(sin(i*3.47)),5.),a,.12,buttress)
    for ar in arches:ar.visible=not toggle_a
    air.ambient_light_color=Color("b8ced9")
    air.ambient_light_energy=.29
    air.background_color=Color("273b45")
    if not vista_light:
        vista_light=directional(Vector3(-4.,11.,6.),"e6d7bd",.84,true)
        vista_light.directional_shadow_max_distance=156.
        blue_light=directional(Vector3(2.,6.,-9.),"9fc8db",.42,false)
    update_materials()

func change(k:int):
    super.change(k)
    if k in [30,31,32]:
        # Keep the entire height range visible when changing the cutaway scale.
        if idx==4:params[5]=.5
        elif idx==3:params[5]=0.
        elif idx==2:params[5]=1.-.5/clampi(roundi(params[0]/61.),3,9)
        camera_at()

func altitude()->float:
    return -height*(1.-params[5])

func station(i:int):
    if i==0:params[5]=1.
    elif i==3:params[5]=0.
    elif i==2:params[5]=1.-.5/segments
    elif i==4:params[5]=.5
    elif i==5:params[5]=1.
    super.station(i)

func update_materials():
    super.update_materials()
    # Use the same volume of air for rock, torches and actors.
    air.fog_enabled=not toggle_b
    air.fog_light_color=Color("7098ab")
    air.fog_light_energy=.22
    air.fog_sky_affect=.8
    air.fog_density=1.35/params[4]
    air.fog_aerial_perspective=.12

func camera_at():
    if not spans.size():return
    var u:float=(1.-params[5])*segments
    var j:=clampi(floori(u),0,segments-1)
    var t:=u-j
    var aim:Vector3=spans[j].lerp(spans[j+1],smoothstep(.0,1.,t))
    aim.y=altitude()
    var path:=foot(j,t)
    if idx==2:aim=path
    if idx==4:
        var w:=maxf(153.,height*1.63)
        observe(Vector3(0,altitude()+6.,-8.),w,56.,7.,780.)
        air.fog_enabled=false
    else:
        air.fog_enabled=not toggle_b
        var offset:Vector3=[Vector3(9.,19.,30.),Vector3(-4.,46.,22.),Vector3(-25.,21.,-27.),Vector3(-10.,10.,25.),Vector3.ZERO,Vector3(3.2,2.3,8.6)][idx]
        if idx==2:offset.x*=signf(aim.x);offset.z*=signf(aim.x)
        var q:float=deg_to_rad(heading)
        var angle:=clampf(asin(offset.normalized().y)+deg_to_rad(pitch),-.59,1.49)
        var yaw0:=atan2(offset.x,offset.z)+q
        var rel:=Vector3(sin(yaw0)*cos(angle),sin(angle),cos(yaw0)*cos(angle))*offset.length()
        var pivot_point:=aim+shift
        cam.position=pivot_point+rel
        cam.projection=Camera3D.PROJECTION_PERSPECTIVE
        cam.fov=clampf([64.,67.,65.,69.,55.,62.][idx]*scale_cam,20.,94.)
        cam.look_at(pivot_point)
        if host.panel.visible:
            var sight:Vector3=cam.global_basis.x
            cam.look_at(pivot_point+sight*offset.length()*tan(deg_to_rad(cam.fov*.5))*.417)
    water.set_shader_parameter("mist_distance",0. if toggle_b or idx==4 else params[4]*.81)
    for mat in materials:
        if not host.classic:mat.set_shader_parameter("ravine",0. if toggle_b or idx==4 else params[4]*.81)
    for ob in cliffs:
        var p:Vector3=ob.get_aabb().get_center()
        var d:=cam.global_basis.z
        var near_side:=signf(cam.position.x)==signf(p.x)
        var in_way:=absf(cam.position.x)>23. and near_side and absf(p.x)>17.
        if idx==4:in_way=(absf(d.x)>.15 and near_side and absf(p.x)>18.) or (p.z>77. and d.z>0.)
        elif p.z>79. and cam.position.z>80.:in_way=true
        ob.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if in_way else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
