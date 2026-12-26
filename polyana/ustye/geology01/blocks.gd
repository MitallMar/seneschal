extends "res://basin.gd"
var layers:=[]
var falling:=[]
var scar:=[]
var spray:=[]
var gravel:MultiMesh
var silhouette:=[]
var adornments:=[]
var spoil_groups:=[]
var red_blocks:=[]
var heap_height:=-1.
var last_slide:=-1.

func block(kind:int,id:int,where:Vector3,dims:Vector3,yaw:float,tone:int,tilt:=0.,react:=0.)->MeshInstance3D:
    var mesh:Mesh=rocks["r%d%d"%[kind,posmod(id,9)]]
    var obj:=show_mesh(mesh,where,palette[tone])
    var bb:=mesh.get_aabb()
    var basis0:=Basis.from_euler(Vector3(0,deg_to_rad(yaw),deg_to_rad(tilt))).scaled_local(dims/bb.size)
    obj.transform=Transform3D(basis0,where-basis0*bb.get_center())
    if where.z>10. or absf(where.x)>18. or (where.z< -9. and where.y>4.3):silhouette.append([obj,where,dims])
    if react!=0.:layers.append([obj,where,basis0,bb.get_center(),react])
    return obj

func rr(a:float,b:float)->float:
    return rng.randf_range(a,b)

func fold(x:float)->float:
    return -12.+.86*sin(x*.31)+.75*cos(x*.55)

func relief():
    rng.seed=427146
    # Deep ridge, then shoulders of a single dipping unit.
    for j in 3:
        for i in range(-9,10):
            var x:=i*4.2+rr(-1.,1.)
            var h:=rr(9.7,14.4)+j*2.7
            var y:=h*.41+1.
            var z:=fold(x)-5.9-j*4.8
            block(0 if i%4 else 2,i*7+j,Vector3(x,y,z),Vector3(rr(8.,13.),h,rr(7.,11.)),rr(-105.,104.),1 if j>0 else 2,rr(-13.,10.),.39)
    for i in range(-10,11):
        var x:=i*2.89
        if x>2. and x<11.:continue
        var z:=fold(x)
        var h:=rr(5.2,9.3)+1.4*cos(x*.33)
        block(0,i,Vector3(x,h*.39,z-1.6),Vector3(6.7,h+2.,5.8),i*125.,2,0.,.75)
        for k in range(3):
            block(0,i*3+k,Vector3(x,h*(.05+k*.26),z+.22-k*.51),Vector3(rr(4.5,6.6),h*.51,rr(3.2,5.2)),rr(-22.,29.),0 if k==1 else 2,rr(-4.,4.),.87)
    for side in [-1,1]:
        for i in range(-8,10):
            var z:=i*3.4
            var x:float=side*(21.3+rr(-1.1,1.1)+sin(z*.54))
            var h:=rr(6.2,12.)
            block(0,i+side*2,Vector3(x,1.+h*.38,z),Vector3(6.7,h,7.1),i*77.,2,0.,.43)
            block(2,i*7,Vector3(x+side*4.7,h*.52,z),Vector3(9.,h*1.41,12.),i*177.,1)
        for i in range(-7,8):
            var z:=i*2.37
            if (side<0 and abs(z-3.)<4.) or (side>0 and abs(z-1.)<5.):continue
            var x:float=side*(16.92+rr(.0,1.65))
            block(0,i,Vector3(x,2.1,z),Vector3(4.7,rr(4.,8.),5.),rr(-101.,123.),3,0.,.68)
    # Low foreground enclosing the pool, kept below the line to the actors.
    for i in range(-10,11):
        var x:=i*2.2
        var z:=13.86+.92*cos(i*.77)
        var h:=rr(2.,4.7)
        block(0,i*4,Vector3(x,1.07,z),Vector3(5.,h,4.2),rr(-26.,26.),1,0.,.43)
        block(0,i+2,Vector3(x,2.25,z+4.32),Vector3(8.7,6.,7.3),i*72.,1)
        block(2,i,Vector3(x,4.25,z+10.2),Vector3(9.,10.33,9.1),i*80.,1)
    # Shelves, broken ledges and drowned columns make the basin asymmetric.
    for i in range(13):
        var x:=-13.+float(i)*.78
        var z:=-7.55+sin(x*.36)*1.47
        var h:=rr(1.5,5.44)
        block(0,3*i,Vector3(x,h*.36-.48,z),Vector3(3.3,h+1.6,4.4),-12.+i*26.,0,0.,.73)
    for i in 12:
        var x:=-9.+i*.65
        var h:=rr(1.4,6.4)
        block(2,i,Vector3(x,h*.41-1.57,-5.7+1.28*sin(i*.27)),Vector3(1.39,h+2.,2.),26.+37.*i,2,rr(-8.,4.),.23)
    for i in 10:
        var z:=-3.7+rr(-.7,.58)
        block(1,i*5,Vector3(14.98+i*.57,3.54,z-.85),Vector3(3.4,rr(4.,7.4),2.85),rr(-30.,35.),5,4.,.7)
    for i in 5:
        block(2,2*i,Vector3(5.48+rr(-.25,1.03),1.1,1.35-i*.43),Vector3(1.66,rr(3.3,5.5),1.77),i*63.,2,8.,.3)
    for i in range(15):
        var a:=i*TAU/15.
        var x:=4.04+cos(a)*2.59
        var z:=3.08+sin(a)*2.66
        if x<3. and abs(z-3.25)<1.9:continue
        if x>5. and abs(z-3.42)<1.57:continue
        block(0,i,Vector3(x,-.29,z),Vector3(2.42,rr(2.6,4.1),2.2),-i*24.,0,0.,.54)
    for s in [-1,1]:
        for i in 5:
            var x:float=-4.2+s*(6.66+rr(-.34,.5))
            var z:float=3.25+[-1.42,1.55,-.77,1.03,0.][i]
            block(0,i+2*s,Vector3(x,-.72,z),Vector3(2.38,4.51,2.38),i*83.,3,3.,.24)
    for i in 17:
        var x:=rr(-15.,-9.)
        var z:=rr(5.42,7.84)
        block(0,i,Vector3(x,land(x,z)-.35,z),Vector3(rr(.7,3.05),rr(.9,2.14),rr(1.03,2.3)),i*22.,3,3.,.55)

func cliff():
    # The outer rind displaces into the fan while the scar retreats into the cliff.
    for i in 5:
        var x:=2.1+i*2.23
        var exposed:=Vector3(x,4.22,-12.1-.6*sin(i*.68))
        var mass:=block(0,i*4,exposed,Vector3(4.3,10.+1.16*sin(i),4.8),rr(-25.,25.),3,0.)
        scar.append([mass,mass.position,1.8-abs(i-2)*.48])
    for k in 6:
        for j in 6:
            var a:=(k-2.5)*1.35
            var start:=Vector3(6.37+a,1.48+1.32*j,-10.73-j*.25+rr(-.62,.55))
            var d:=rr(.49,1.03)
            var v:=block(0,k+3*j,start,Vector3(rr(2.37,3.12),rr(1.94,2.61),rr(2.16,2.5)),rr(-28.,28.),0)
            var bb:=v.get_aabb()
            var end:=Vector2(5.98+.78*a+rr(-1.7,1.6)-.31*j,-9.6+j*1.12+rr(-.72,.6))
            var size:=Vector3(rr(1.43,2.75),rr(.73,1.52),rr(1.12,2.13))*d
            var final_basis:=Basis.from_euler(Vector3(rr(-.48,.5),rr(-3.,3.),rr(-.7,.7))).scaled_local(size/bb.size)
            falling.append([v,start,v.basis,bb.get_center(),end,final_basis,rr(0.,.24)+absf(a)*.049+j*.044,size.y])
    # Loose rubble is instanced, with a graded grain size towards the foot of the fan.
    var chips:=fragments(3)
    var list:=[]
    for i in 1180:
        var t:=rr(.0,1.)
        var x:=6.56-2.53*t+rr(-1.,1.)*(1.12+3.46*sqrt(t))
        var z:=-10.+t*9.55
        var s:=(.045+.61*pow(rr(.0,1.),3.42))*(1.18-.64*t)
        var b:=Basis.from_euler(Vector3(rr(-.42,.42),rr(-3.,3.),rr(-.47,.47))).scaled_local(Vector3(s,s*rr(.46,.93),s*.74))
        spray.append([Vector3(x,land(x,z),z),fan(x,z),b,t*.45+rr(.0,.47)])
        list.append(Transform3D(b,Vector3(x,-10.,z)))
    gravel=batch(chips,list,palette[6])
    gravel.custom_aabb=AABB(Vector3(-2,-6,-14),Vector3(17,19,17))

func update_rocks():
    var dir:=deg_to_rad(values[3])
    var axis:=Vector3(-sin(dir),0,cos(dir))
    var angle:=deg_to_rad(values[2])
    for rec in layers:
        var b:Basis=Basis(axis,angle*rec[4])*rec[2]
        rec[0].transform=Transform3D(b,rec[1]-b*rec[3])
    var level:float=values[1]
    for rec in scar:rec[0].position=rec[1]+Vector3(0,-rec[2]*level,-rec[2]*.94*level)
    for rec in falling:
        var t:=smoothstep(rec[6],rec[6]+.33,level)
        var scale_a:Vector3=rec[2].get_scale()
        var scale_b:Vector3=rec[5].get_scale()
        var pre:Basis=Basis(axis,angle*.76)*rec[2].orthonormalized()
        var post:Basis=rec[5].orthonormalized()
        var b:=pre.slerp(post,t).scaled_local(scale_a.lerp(scale_b,t))
        var target:Vector2=rec[4]
        var finish:=Vector3(target.x,floor_y(target.x,target.y)+rec[7]*.121,target.y)
        var ground_shift:=smoothstep(.41,1.,t)
        var center:Vector3=rec[1].lerp(finish,ground_shift)
        var settling:=lerpf(rec[1].y,finish.y,smoothstep(.0,.84,t))
        center.y=maxf(settling,floor_y(center.x,center.z)+rec[7]*.07)
        rec[0].transform=Transform3D(b,center-b*rec[3])
    if is_equal_approx(last_slide,level):return
    last_slide=level
    for i in spray.size():
        var rec=spray[i]
        var a:=smoothstep(rec[3],rec[3]+.12,level)
        var pt:Vector3=rec[0]
        pt.y+=(level*rec[1]-.012) if a>0 else -5.
        gravel.set_instance_transform(i,Transform3D(rec[2].scaled_local(Vector3.ONE*maxf(a,.0001)),pt))

func fragments(seed_id:int)->ArrayMesh:
    var st:=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var low:=[]
    var high:=[]
    for i in 7:
        var a:=i*TAU/7.
        var k:=1.+.21*sin(i*7.+seed_id*4.52)
        low.append(Vector3(k*cos(a),-.21+.12*sin(2.*a),.83*k*sin(a)))
        high.append(Vector3(.76*k*cos(a)-.14,.55+.23*sin(a*2.+seed_id),.65*k*sin(a)+.11))
    for i in 7:
        var j:=(i+1)%7
        for v in [low[i],low[j],high[i],low[j],high[j],high[i],high[i],high[j],Vector3(-.2,.96,.04),low[j],low[i],Vector3(.1,-.82,.12)]:st.add_vertex(v)
    st.set_smooth_group(-1)
    st.generate_normals()
    return st.commit()

func batch(mesh:Mesh,list:Array,mat:Material)->MultiMesh:
    var node:=MultiMeshInstance3D.new()
    var multi:=MultiMesh.new()
    multi.transform_format=MultiMesh.TRANSFORM_3D
    multi.mesh=mesh
    multi.instance_count=list.size()
    for i in list.size():multi.set_instance_transform(i,list[i])
    node.multimesh=multi
    node.material_override=mat
    add_child(node)
    return multi

func deposits():
    var bins:=[[],[],[],[],[],[]]
    for i in 6100:
        var x:=rr(-16.,18.)
        var z:=rr(-10.,12.5)
        var dump:=i<1720
        if dump:
            var phi:=rr(0.,TAU)
            var t:=sqrt(rr(.0,1.))
            x=15.45+cos(phi)*t*3.32
            z=2.15+sin(phi)*t*3.32
        var y:=land(x,z)
        if not dump and mound(x,z)>.05:continue
        if not dump and (y< -2.05 or y>1.92 or fan(x,z)>.12):continue
        if (x< -10. and absf(z-3.25)<1.9) or (absf(x-4.)<1.6 and absf(z-3.4)<1.34):continue
        var s:=(.035+pow(rr(.0,1.),4.)*(.44 if dump else .31))
        if not dump and y>1.31:s*=.57
        var k:=i%3+(3 if dump else 0)
        var shape:=Vector3(s,s*rr(.29,.83),s*rr(.5,.91))
        var rot:=Basis.from_euler(Vector3(rr(-.29,.29),rr(0,TAU),rr(-.35,.35)))
        bins[k].append(Transform3D(rot.scaled_local(shape),Vector3(x,y-.05*s,z)))
    for i in 6:
        var group:=batch(fragments(i),bins[i],palette[[2,3,6,3,4,5][i]])
        if i>=3:
            group.custom_aabb=AABB(Vector3(10.,1.,-3.),Vector3(11.,7.,11.))
            spoil_groups.append([group,bins[i]])
    for i in 19:
        var x:=rr(13.45,17.74)
        var z:=rr(.47,4.68)
        var h:=rr(.31,1.26)
        var rock:=block(1,i,Vector3(x,land(x,z)+.07,z),Vector3(h*1.42,h*.79,h),rr(-187.,180.),4 if i%3 else 5,rr(-20.,12.))
        red_blocks.append([rock,rock.transform,mound(x,z)])

func update_pile():
    if is_equal_approx(heap_height,values[5]):return
    heap_height=values[5]
    var ratio:=clampf(sqrt(heap_height/1.36),.04,1.25)
    for it in red_blocks:
        var xf:Transform3D=it[1]
        xf.origin.y+=heap_height*it[2]
        xf.basis=xf.basis.scaled_local(Vector3.ONE*ratio)
        it[0].visible=heap_height>.04
        it[0].transform=xf
    for row in spoil_groups:
        var group:MultiMesh=row[0]
        group.visible_instance_count=clampi(roundi(group.instance_count*ratio),0,group.instance_count)
        for i in group.visible_instance_count:
            var xf:Transform3D=row[1][i]
            xf.origin.y+=heap_height*mound(xf.origin.x,xf.origin.z)
            xf.basis=xf.basis.scaled_local(Vector3.ONE*ratio)
            group.set_instance_transform(i,xf)

func setup():
    configure()
    ground()
    relief()
    cliff()
    deposits()
    markers()
    update_pile()
    weather_bridge()
    surface_update()
    update_rocks()

func weather_bridge():
    for s in [-1,1]:
        for i in range(35):
            var t:float=rr(-.97,.97)
            var k:=1.-smoothstep(.0,.94,absf(t))
            var mid:=.99*(1.-t*t)+.18*sin(5.*t)
            var w:=.985+1.23*t*t+.076*sin(17*t)+.093*cos(6*t)
            var chip:=show_mesh(fragments(i%4),Vector3.ZERO,palette[3 if i%3 else 2])
            var sz:=rr(.07,.214)+absf(t)*.245
            chip.scale=Vector3(sz,sz*rr(.42,.93),sz*rr(.72,1.1))
            chip.rotation_degrees=Vector3(rr(-28.,17.),rr(-41.,38.),rr(-13.,17.))
            var anchor:=CENTRE+Vector3(t*7.,.24*(1.-t*t)-sz*.47-.093,mid)
            adornments.append([chip,anchor,s*w,k])
        for j in 4:
            var x:float= -4.2+s*(6.55+.24*j)
            for edge in [-1,1]:
                var pt:=Vector3(x,1.37,3.25+edge*(1.72+rr(-.19,.18)))
                block(0,j*7,pt,Vector3(1.28,rr(.84,1.22),1.1),rr(0,177),3,rr(-13.,14.))
    update_bridge()

func update_bridge():
    for part in adornments:
        var k:float=1.+(values[4]/1.66012-1.)*part[3]
        part[0].position=part[1]+Vector3(0,0,k*part[2])

func cutaway(target:Vector3,bearing:float,tilt:float):
    var axis:=Vector3(sin(deg_to_rad(bearing)),0.,cos(deg_to_rad(bearing)))
    for rec in silhouette:
        var along:=axis.dot(rec[1]-target)
        var outside:bool=along>4.5 and target.y+along*tan(deg_to_rad(tilt))<rec[1].y+rec[2].y*.52+4.4
        rec[0].cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if outside else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
