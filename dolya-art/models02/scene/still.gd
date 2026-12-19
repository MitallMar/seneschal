extends Node3D
# Static exhibition maquette for a lighting / costume study. No game systems.
var cam:Camera3D
var air:=Environment.new()
var key_light:DirectionalLight3D
var back_light:DirectionalLight3D
var people:Array=[]
var slate:StandardMaterial3D
var rocks:Dictionary={}
var asset:Dictionary={}
var rng:=RandomNumberGenerator.new()
var mark:=Vector3.ZERO
var lamp:OmniLight3D

func _ready():
    if scene_file_path=="res://shore.tscn":build(false)

func look(target:Vector3, height:float, angle:float, pitch:float):
    var phi:=deg_to_rad(angle)
    var tilt:=deg_to_rad(pitch)
    cam.size=height
    cam.position=target+Vector3(sin(phi)*cos(tilt),sin(tilt),cos(phi)*cos(tilt))*82.
    cam.look_at(target)

func directional(from:Vector3,color:String,energy:float,shadows:bool):
    var light:=DirectionalLight3D.new()
    add_child(light)
    light.light_energy=energy
    light.light_color=Color(color)
    light.shadow_enabled=shadows
    light.directional_shadow_max_distance=111.
    light.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
    light.shadow_bias=.061
    light.shadow_normal_bias=1.34
    light.light_angular_distance=0.0
    light.position=from
    light.look_at(Vector3.ZERO)
    return light

func light(pos:Vector3,tint:String,energy:float,radius:float,shadows:=false)->OmniLight3D:
    var l:=OmniLight3D.new()
    l.light_color=Color(tint)
    l.light_energy=energy
    l.omni_range=radius
    l.shadow_enabled=shadows
    l.shadow_bias=.08
    l.shadow_normal_bias=1.65
    l.light_size=.19
    l.omni_attenuation=1.48
    add_child(l)
    l.position=pos
    return l

func basic(hex:String,roughness:=.88)->StandardMaterial3D:
    var mat:=StandardMaterial3D.new()
    mat.albedo_color=Color(hex)
    mat.roughness=roughness
    return mat

func show_mesh(m:Mesh,pos:Vector3,mat:Material=null)->MeshInstance3D:
    var instance:=MeshInstance3D.new()
    instance.mesh=m
    if mat:instance.material_override=mat
    add_child(instance)
    instance.position=pos
    return instance

func build(studio:bool):
    rng.seed=4271
    cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.far=210
    cam.near=.15
    cam.environment=air
    add_child(cam)
    cam.current=true
    air.background_mode=Environment.BG_COLOR
    air.background_color=Color("2d353a")
    air.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    air.ambient_light_color=Color("ced7db")
    air.ambient_light_energy=.39
    air.ssao_enabled=true
    air.ssao_radius=.73
    air.ssao_intensity=3.0
    air.tonemap_mode=Environment.TONE_MAPPER_FILMIC
    air.tonemap_exposure=1.22
    key_light=directional(Vector3(-6,7,4),"fff0dc",1.24,true)
    back_light=directional(Vector3(2,4,-6),"c7daff",1.1,false)
    slate=load("res://art/rock_face_03/RockFace03.tres")
    for n in ["gate","buttress","comb","terraces","crown","talus"]:
        var scene:Node=load("res://rocks/"+n+".glb").instantiate()
        var body:MeshInstance3D=scene.find_children("*","MeshInstance3D",true,false)[0]
        rocks[n]=body.mesh
        print(n," ",body.get_aabb())
        scene.free()
    if studio:
        air.tonemap_exposure=.87
        air.ambient_light_energy=.215
        key_light.light_energy=.94
        back_light.light_energy=.73
        air.glow_enabled=true
        air.glow_intensity=.33
        var pl:=PlaneMesh.new()
        pl.size=Vector2(120,120)
        var matte:=ShaderMaterial.new()
        matte.shader=load("res://plinth.gdshader")
        matte.set_shader_parameter("earth",load("res://materials/gravelly_sand_diff_1k.jpg"))
        show_mesh(pl,Vector3.ZERO,matte)
        light(Vector3(1.,1.92,-.59),"ffbc64",.40,2.4)
        light(Vector3(-2.39,2.4,.86),"ebd9b2",.56,2.94)
        for j in 3:
            var person=place(["guard","scout","mage"][j],Vector3((j-1)*1.57,0,0),[28,32,-13][j])
            people.append(person)
        look(Vector3(0,1.08,0),3.05,0,23)
    else:
        shore()

func place(n:String,pos:Vector3,angle:float)->MeshInstance3D:
    var dir:="props" if n in ["landing","post"] else "people"
    if not asset.has(n):
        var s:Node=load("res://"+dir+"/"+n+".glb").instantiate()
        var piece:MeshInstance3D=s.find_children("*","MeshInstance3D",true,false)[0]
        var mesh:Mesh=piece.mesh
        for j in mesh.get_surface_count():
            var mat:=mesh.surface_get_material(j) as StandardMaterial3D
            mat.vertex_color_use_as_albedo=true
            mat.vertex_color_is_srgb=false
            if dir=="props":
                mat.roughness=.83
            if mat.resource_name.begins_with("Skin") or mat.resource_name.begins_with("Iris") or mat.resource_name.begins_with("Locks"):
                mat.metallic_specular=.19 if not mat.resource_name.begins_with("Iris") else .36
                mat.roughness=.63 if mat.resource_name.begins_with("Skin") else mat.roughness
            elif mat.resource_name.begins_with("Lamp"):
                mat.emission_enabled=true
                mat.emission=Color("ffb747")
                mat.emission_energy_multiplier=3.6
            else:
                var sample:=ShaderMaterial.new()
                sample.shader=load("res://cloth.gdshader")
                sample.set_shader_parameter("grain",load("res://materials/rocky_trail_diff_1k.jpg"))
                sample.set_shader_parameter("rel",load("res://materials/gravelly_sand_nor_gl_1k.jpg"))
                sample.set_shader_parameter("metal",mat.metallic)
                sample.set_shader_parameter("rough",mat.roughness)
                sample.set_shader_parameter("wood",dir=="props")
                sample.set_shader_parameter("pole",n=="post")
                mesh.surface_set_material(j,sample)
        asset[n]=mesh
        print("asset ",n," ",mesh.get_aabb())
        s.free()
    var obj:=show_mesh(asset[n],pos)
    obj.rotation.y=deg_to_rad(angle)
    return obj

func way(x:float)->float:
    return x*.565+.72*sin(.312*x+.19)+.30*sin(.714*x-.34)

func brink(x:float)->float:
    return way(x)+3.55+.43*sin(.956*x)+.20*cos(2.42*x)+.089*sin(6.34*x+.092)

func toe(x:float)->float:
    return way(x)-3.4+.28*cos(.83*x+.32)

func altitude(x:float,z:float)->float:
    var d:=brink(x)-z
    var e:=z-toe(x)
    var rough:=sin(.93*x-.2)*cos(1.34*z)*.035+cos(z*2.7+x*.2)*.026
    var a:=rough*smoothstep(.72,2.4,abs(z-way(x)))+.010*sin(x*2.+z)+.013*sin(z*1.14)
    a+=maxf(0.,-.38-e)*.37
    if d<.72:
        a-=.096*clampf((.72-d)/.45,0.,1.)+.53*clampf((.33-d)/.49,0.,1.)+maxf(-.19-d,0.)*.29
    return a

func strata():
    var st:=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var nx:=242
    var nz:=73
    for i in nx:
        var x:float=(i-nx*.5)*.24
        for j in nz:
            var z:float=brink(x)+(j-54)*.27
            st.set_uv(Vector2(x,z)*.28)
            st.set_uv2(Vector2(z-way(x),0))
            st.add_vertex(Vector3(x,altitude(x,z),z))
            if i>=1 and j>=1:
                var t:=i*nz+j
                for index in [t-nz-1,t-1,t,t-nz-1,t,t-nz]: st.add_index(index)
    st.generate_normals()
    st.generate_tangents()
    var sm:=ShaderMaterial.new()
    sm.shader=load("res://silt.gdshader")
    for spec in [["fine","gravelly_sand"],["broken","rocky_trail"]]:
        for m in [["","diff"],["_n","nor_gl"],["_r","rough"]]:
            sm.set_shader_parameter(spec[0]+m[0],load("res://materials/"+spec[1]+"_"+m[1]+"_1k.jpg"))
    sm.set_shader_parameter("feet",PackedVector3Array([people[0].position,people[1].position,people[2].position]))
    show_mesh(st.commit(),Vector3.ZERO,sm).name="Ledge"
    var water:=ShaderMaterial.new()
    water.shader=load("res://water.gdshader")
    water.set_shader_parameter("grit",load("res://materials/rocky_trail_rough_1k.jpg"))
    water.set_shader_parameter("source",mark)
    var surface:=PlaneMesh.new()
    surface.size=Vector2(100,100)
    var lake:=show_mesh(surface,Vector3(0,-.415,0),water)
    lake.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    lake.name="Scree lake"

var mineral:Array=[]
var cobbles:Dictionary={}
func rock(n:String,p:Vector3,dims:Vector3,angle:float,tone:=0,lean:=0.,rake:=0.):
    var obj:=show_mesh(rocks[n],p,mineral[tone])
    obj.rotation_degrees=Vector3(lean,angle,rake)
    obj.scale=dims
    return obj

func pebble(n:String,pos:Vector3,scale_v:Vector3,angle:float,tone:int):
    var key:=n+str(tone)
    var entry:=Transform3D(Basis.from_euler(Vector3(rng.randf_range(-.32,.32),angle,rng.randf_range(-.31,.31))).scaled_local(scale_v),pos)
    if not cobbles.has(key):cobbles[key]=[]
    cobbles[key].append(entry)

func chip_mesh(idx:int)->ArrayMesh:
    var st:=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var top:=Vector3(-1.6,5.5,.9)
    var bottom:=Vector3(.4,-1.6,.24)
    var r1:=PackedVector3Array()
    var r2:=PackedVector3Array()
    for i in 7:
        var a:=i*TAU/7.
        var k:=1.+.14*sin(i*7.+idx*4.52)
        r1.append(Vector3(4.6*k*cos(a),.12*sin(2.*a),3.7*k*sin(a)))
        r2.append(Vector3(3.21*k*cos(a)-.6,3.8+.9*sin(a*2.+idx),2.52*k*sin(a)+.21))
    for i in 7:
        var j:=(i+1)%7
        for v in [r1[i],r1[j],r2[i],r2[i],r1[j],r2[j],r2[i],r2[j],top,r1[j],r1[i],bottom]:st.add_vertex(v)
    st.set_smooth_group(-1)
    st.generate_normals()
    return st.commit()

func quarry():
    for tint in ["898f98","768391","959da0","b7b7ab","bcb2a0","788380"]:
        var mat:=slate.duplicate() as StandardMaterial3D
        mat.albedo_color=Color(tint)
        mat.normal_scale=.78
        mat.roughness=.91
        mat.metallic_specular=.27
        mineral.append(mat)
    # Large plates, smaller shoulders and a single forked outcrop.
    var names:=["terraces","buttress","crown","terraces","comb","talus"]
    for i in range(-6,7):
        var x:=i*4.85
        rock(names[posmod(i+4,6)],Vector3(x,-2.7,toe(x)-6.5),Vector3(1.66,1.8,1.95),-32.+rng.randf_range(-22.,21.),1,rng.randf_range(-16.,4.))
    # Close the upper edge of the wide study with a dark ridge.
    for j in range(-6,8):
        var x:=j*5.01
        rock(names[posmod(3*j+1,6)],Vector3(x,-3.3,toe(x)-14.3),Vector3(1.7,2.4,2.35),-35.+7*cos(2.83*j),1,-7.)
    rock("buttress",Vector3(24.,0,-12.),Vector3(3.2,2.2,3.5),-31.,1)
    for k in range(-5,6):
        var x:=k*4.56
        if k!=1:
            var yaw:float=rng.randf_range(-48.,-9.)
            if k%2==0:yaw+=180.
            rock(names[posmod(k+3,6)],Vector3(x,-1.34,toe(x)-2.27),Vector3(1.26,rng.randf_range(.85,1.32),1.2),yaw,rng.randi_range(0,1),-13.,rng.randf_range(-14.,14.))
    for k in range(-9,10):
        var x:=k*2.6
        if absf(x-4.05)<2.05:continue
        var n:String=names[posmod(k+2,6)]
        var scale_v:=Vector3(.50,rng.randf_range(.24,.62),.65)
        rock(n,Vector3(x,-.45,toe(x)-.85),scale_v,rng.randf_range(-57.,16.)+float(k%2)*180.,rng.randi_range(0,2),-7.)
    var gateway:MeshInstance3D=rock("gate",Vector3(4.44,-.58,toe(4.44)-.51),Vector3(.69,.64,.59),-19.,3,-5.,-4.)
    scratches(gateway)
    for j in range(1,46):
        var x:=j*.78-18.
        var n:="talus" if j%3!=0 else "buttress"
        var k:=rng.randf_range(.36,.92)
        rock(n,Vector3(x,-.47,brink(x)-.08),Vector3(.18,.086,.164)*k,-30.+rng.randf_range(-27.,27.)+j%2*180,5)
    rock("terraces",Vector3(-11,-1.32,6.6),Vector3(.80,.45,.60),-42.,1,2.,-7.)
    rock("talus",Vector3(-9,-.85,7.1),Vector3(.64,.21,.53),-24.,5)
    rock("buttress",Vector3(-7.3,-1.06,5.9),Vector3(.34,.19,.3),-69.,1)
    for k in 111:
        var x:=rng.randf_range(-18.,18.)
        var z:=toe(x)+rng.randf_range(-.35,1.09)
        var s:=pow(rng.randf(),2.)*.072+.045
        pebble("talus",Vector3(x,-s*.75,z),Vector3(1.,.73,1.)*s,rng.randf()*TAU,rng.randi_range(0,3))
    for k in 1200:
        var x:=rng.randf_range(-19.,19.)
        var w:=rng.randf()
        var z:=toe(x)+pow(rng.randf(),2.)*2.3-.1
        if w<.42:z=brink(x)-pow(rng.randf(),1.7)*1.48+.38
        elif w>.95:z=way(x)+rng.randf_range(-2.2,2.2)
        var s:float=.0036+pow(rng.randf(),3.)*(.011 if w>=.95 else .04)
        var c:int=rng.randi_range(0,4)
        pebble("talus" if k%5 else "terraces",Vector3(x,altitude(x,z)-s*.87,z),Vector3(1.,rng.randf_range(.34,.79),rng.randf_range(.64,1.27))*s,rng.randf()*TAU,c)
    for key in cobbles:
        var name_key:String=key.left(-1)
        var m:=MultiMesh.new()
        m.transform_format=MultiMesh.TRANSFORM_3D
        m.mesh=chip_mesh(0 if name_key=="talus" else 1)
        m.instance_count=cobbles[key].size()
        for i in m.instance_count:m.set_instance_transform(i,cobbles[key][i])
        var instance:=MultiMeshInstance3D.new()
        instance.multimesh=m
        instance.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        instance.material_override=mineral[int(key.right(1))]
        add_child(instance)

func scratches(gateway:MeshInstance3D):
    # A hand-cut pair of chalk slashes, projected on the face of the cleft.
    var faces:PackedVector3Array=gateway.mesh.get_faces()
    var where:=Vector3(3.13,1.72,-12)
    var ray:=Vector3(3.13,1.72,10.)
    for i in range(0,faces.size(),3):
        var hit=Geometry3D.ray_intersects_triangle(ray,Vector3.FORWARD,gateway.to_global(faces[i]),gateway.to_global(faces[i+1]),gateway.to_global(faces[i+2]))
        if hit!=null and hit.z>where.z:where=hit
    assert(where.z > -10.)
    var paint:=Decal.new()
    var field:=Image.create_empty(128,128,false,Image.FORMAT_RGBA8)
    var chalk:=RandomNumberGenerator.new()
    chalk.seed=129
    for j in 128:
        for i in 128:
            var x:float=(i-64.)/64.
            var y:float=(j-64.)/64.
            var u:float=.80*x+.60*y
            var v:float=-.6*x+.8*y
            var d:=absf(absf(u)-.174+.014*sin(22.*v)+.007*cos(45.*v))
            var k:=absf(v-.071*signf(u))
            var w:=.089*(1.-smoothstep(.38,.78,k))*(.84+.3*chalk.randf())
            var alpha:=smoothstep(0.,.019,w-d)*(.61+.38*chalk.randf())
            if chalk.randf()<.044:alpha*=.25
            field.set_pixel(i,j,Color(.96,.91,.77,alpha))
    field.generate_mipmaps()
    paint.texture_albedo=ImageTexture.create_from_image(field)
    paint.size=Vector3(1.,1.4,1.03)
    paint.rotation_degrees=Vector3(66.,-9.,-4.)
    paint.position=where
    add_child(paint)
    print("CHALK ",where)

func rope(p:Vector3,q:Vector3,slack:float):
    var st:=SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var tangent:Vector3=(p-q).normalized()
    var across:=tangent.cross(Vector3.UP).normalized()
    var up:=across.cross(tangent).normalized()
    for j in 17:
        var w:=j/16.
        var a:=p.lerp(q,w)-Vector3.UP*(slack*4*w*(1.-w))
        for i in 7:
            var t:=i*TAU/7.
            st.add_vertex(a+.037*(up*cos(t)+across*sin(t)))
            if j>0:
                var b:=j*7+i
                var c:=j*7+(i+1)%7
                for index in [b-7,b,c,c,c-7,b-7]:st.add_index(index)
    st.generate_normals()
    var cord:=basic("947657")
    cord.cull_mode=BaseMaterial3D.CULL_DISABLED
    show_mesh(st.commit(),Vector3.ZERO,cord)

func landing():
    var x:=-6.66
    place("landing",Vector3(x,.002,brink(x)-.21),-29.)
    var last:Vector3
    for a in [-16.,-12.65,-9.6,-4.12,-1.23,1.69,4.52,7.22,10.43,13.23,16.1]:
        var v:=Vector3(a,0,brink(a)-.52)
        v.y=altitude(a,v.z)
        var obj:=place("post",v,rng.randf_range(-35.,25.))
        obj.rotation.z=rng.randf_range(-.095,.095)
        obj.scale=Vector3.ONE*rng.randf_range(.85,1.07)
        var tie:=obj.to_global(Vector3(0,.691,0))
        if a!=-16. and a!=-4.12 and a!=10.43:rope(last,tie,rng.randf_range(.22,.39))
        last=tie

func druzy():
    var origin:=Vector3(4.47,.009,toe(4.47)+1.147)
    for i in 13:
        var size:=.78 if i==0 else rng.randf_range(.14,.46)
        var geometry:=SurfaceTool.new()
        geometry.begin(Mesh.PRIMITIVE_TRIANGLES)
        var tip:=Vector3(.048,1.203,.05)*size
        for edge in 6:
            var u1:=float(edge)*TAU/6.+.45*i
            var u2:=u1+TAU/6.
            var p:=Vector3(cos(u1),0,sin(u1))*size*.172
            var q:=Vector3(cos(u2),0,sin(u2))*size*.172
            var a:=p*.733+Vector3.UP*(.88+.12*sin(u1))*size
            var b:=q*.733+Vector3.UP*(.88+.12*sin(u2))*size
            var pigment:=.67+.27*sin(u1*3.65+float(i))
            var shade:=Color(.46,.59,.53).srgb_to_linear()
            for v in [p,q,b,p,b,a,a,b,tip]:
                var col:Color=shade*minf(1.6,(.17+1.6*v.y/size)*pigment)
                if v==tip:col=Color(.61,.71,.64)
                col.a=1.
                geometry.set_color(col)
                geometry.add_vertex(v)
        geometry.generate_normals()
        var crystal:=basic("ffffff",.251)
        crystal.vertex_color_use_as_albedo=true
        crystal.cull_mode=BaseMaterial3D.CULL_DISABLED
        crystal.emission_enabled=true
        crystal.emission=Color("526d59")
        crystal.emission_energy_multiplier=.185
        var axis:=Vector3(rng.randf_range(-.58,.58),1.,rng.randf_range(-.55,.14)).normalized()
        if i==0:axis=Vector3(.21,1.,-.24).normalized()
        var foot:=origin+Vector3(rng.randf_range(-.41,.4),-.05,rng.randf_range(-.27,.28))
        var prism:=show_mesh(geometry.commit(),foot,crystal)
        prism.basis=Basis(Quaternion(Vector3.UP,axis))
    light(origin+Vector3(-.2,.45,.2),"A6D3BE",.057,1.82)

func shore():
    var pos:=[Vector2(2.12,.44),Vector2(-2.45,.61),Vector2(-.22,-.25)]
    for i in 3:
        var x:float=pos[i].x
        var z:float=way(x)+pos[i].y
        var person:=place(["guard","scout","mage"][i],Vector3(x,altitude(x,z),z),[44.,52.,39.][i])
        people.append(person)
    mark=people[2].to_global(Vector3(-.472,1.886,-.418))
    print("SOURCE ",mark)
    strata()
    quarry()
    landing()
    druzy()
    air.ambient_light_energy=.176
    air.ambient_light_color=Color("94a8bc")
    air.tonemap_exposure=.93
    air.glow_enabled=true
    air.glow_intensity=.42
    air.glow_strength=.98
    air.glow_bloom=.045
    air.ssao_radius=1.45
    key_light.light_energy=.35
    key_light.light_color=Color("c2d2e0")
    key_light.position=Vector3(-8,6,3)
    key_light.look_at(Vector3.ZERO)
    back_light.light_energy=.185
    back_light.light_color=Color("adc4d6")
    lamp=light(mark+Vector3(-.14,-.27,.14),"ffb95d",2.57,7.2,true)
    lamp.omni_attenuation=1.07
    light(mark+Vector3(-.38,.29,.12),"ffb955",.31,5.3)
    light(Vector3(2.5,4.8,1.85),"abc9ea",3.41,8.35)
    light(Vector3(-6.66,4.9,-1.16),"9bb4c9",5.6,9.3)
    light(Vector3(8.7,6.64,4.),"a5bcca",1.55,8.9)
    light(Vector3(2.1,2.4,4.6),"b6ccdf",.7,5.7)
    light(Vector3(5.35,1.8,1.38),"9cb2aa",.46,3.8)
    light(Vector3(-9.,6.1,-3.93),"a1bada",4.85,8.3)
    look(Vector3(0,.56,0),16,0,49)
