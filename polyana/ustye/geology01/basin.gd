extends "res://common.gd"

# X/Z metres, Y up. A reproducible section of an old lake, no global game state.
const CENTRE:=Vector3(-4.2,1.77,3.25)
const STATIONS:=[Vector3(0,1.0,0),Vector3(-3.4,.4,4.2),Vector3(5.5,2.1,-7.2),Vector3(15,3.8,1.4),Vector3(-4.3,1.27,3.5),Vector3(9.2,.25,3.5)]
const FACTORY:=[-.18,.58,14.,18.,1.66,1.36]
var values:=FACTORY.duplicate()
var water_mesh:MeshInstance3D
var deck:MeshInstance3D
var water_mat:=ShaderMaterial.new()
var soil:=ShaderMaterial.new()
var palette:Array[ShaderMaterial]=[]
var arch_mat:ShaderMaterial
var show_line:=true
var still_time:=0.
var rise_curve:=PackedFloat32Array()
var elevations:=PackedFloat32Array()
const CELL:=.22
const HALF_X:=168
const HALF_Z:=128

func land(x:float,z:float)->float:
    var coarse:=.47*sin(.58*x+.11*z)+.41*sin(.68*z+.23*x)+.12*sin(2.07*z-.74*x)
    var detail:=.041*cos(2.17*x-1.6*z)+.052*sin(2.22*z+x*.27)*cos(3.*x)+.033*sin(5.*z+2.03*x)
    var r:=Vector2((x+1.)/15.2,(z-1.)/11.2).length()+.051*coarse
    var y:=-3.2+5.25*smoothstep(.45,1.12,r)+.33*coarse+detail
    # Deep inlet spanned by the arch. The two stone abutments stay above high water.
    var channel:=Vector2((x+4.4)/6.,(z-3.4)/6.7).length()
    y=minf(y,-2.61+5.3*smoothstep(.42,1.2,channel)+coarse*.18)
    var cape:=Vector2((x+14.)/5.45,(z-3.32)/4.32).length()
    var isle:=Vector2((x-4.12)/3.76,(z-3.14)/3.51).length()+coarse*.057
    y=maxf(y,1.74-4.62*smoothstep(.58,1.39,cape)+detail*.54)
    y=maxf(y,1.76-4.52*smoothstep(.53,1.34,isle)+detail*.57)
    # A shallow sill between the island and the dry shelf.
    var ford_z:=3.4+.68*sin((x-5.)*.46)
    if x>=4. and x<=16.:
        var w:=absf(z-ford_z)
        var offtake:=smoothstep(.41,2.,w)
        var apron:=1.725-2.694*smoothstep(.15,4.52,x-4.)+.055*sin(x*3.1+w)+detail*.54
        y=maxf(y,apron-3.1*offtake)
        y=maxf(y,-.85+.06*sin(x*2.)+.105*coarse+detail-2.7*smoothstep(.47,2.8,w))
    # Ancient mine dump, raised and dry even at the high stand.
    var terrace:=Vector2((x-17.83)/6.2,(z-.27)/7.6).length()
    y=maxf(y,2.64-5.7*smoothstep(.59,1.33,terrace)+coarse*.21+detail)
    if x>8. and x<15.:
        var shelf:=2.64-3.52*smoothstep(.45,5.51,15.-x)+detail
        y=maxf(y,shelf-3.*smoothstep(.28,2.1,absf(z-ford_z)))
    return y

func mound(x:float,z:float)->float:
    var r:=Vector2((x-15.5)/3.7,(z-2.03)/4.5).length()
    return 1.-smoothstep(.0,1.,r)

func fan(x:float,z:float)->float:
    var t:=clampf((z+11.4)/10.7,0.,1.)
    var c:=6.56-2.53*t
    var r:=absf(x-c)/(.75+4.2*sqrt(t))
    return (1.-smoothstep(.21,1.,r))*(1.-smoothstep(.03,1.,t))*smoothstep(-12.7,-9.6,z)*(2.68+.21*cos(x*2.7+z))

func floor_y(x:float,z:float)->float:
    return land(x,z)+fan(x,z)*values[1]+mound(x,z)*values[5]

func ford_point(x:float)->Vector3:
    var z:=3.4+.68*sin((x-5.)*.46)
    return Vector3(x,mesh_height(x,z),z)

func mesh_height(x:float,z:float)->float:
    # Match the indexed floor, then evaluate the two analytic height offsets.
    var p:=Vector2(x,z)/CELL+Vector2(HALF_X,HALF_Z)
    var ix:=floori(p.x)
    var iz:=floori(p.y)
    var k:=ix*(2*HALF_Z+1)+iz
    var u:=p.x-ix
    var v:=p.y-iz
    var nz:=2*HALF_Z+1
    var f:float=elevations[k]*(1.-maxf(u,v))+elevations[k+nz+1]*minf(u,v)
    f+=elevations[k+1]*maxf(v-u,0.)+elevations[k+nz]*maxf(u-v,0.)
    return f+fan(x,z)*values[1]+mound(x,z)*values[5]

func ground():
    var surface:=SurfaceTool.new()
    surface.begin(Mesh.PRIMITIVE_TRIANGLES)
    const NX=337
    const NZ=257
    for i in NX:
        var x:=(i-HALF_X)*CELL
        for j in NZ:
            var z:=(j-HALF_Z)*CELL
            surface.set_uv(Vector2(x,z))
            surface.set_uv2(Vector2(fan(x,z),mound(x,z)))
            elevations.append(land(x,z))
            surface.add_vertex(Vector3(x,elevations[-1],z))
            if i>=1 and j>=1:
                var t:=i*NZ+j
                for index in [t-NZ-1,t-1,t,t-NZ-1,t,t-NZ]:surface.add_index(index)
    surface.generate_normals()
    soil.shader=preload("res://earth.gdshader")
    for s in [["sand","gravelly_sand_diff"],["shale","rocky_trail_diff"],["normal_s","gravelly_sand_nor_gl"],["normal_g","rocky_trail_nor_gl"]]:
        soil.set_shader_parameter(s[0],load("res://materials/"+s[1]+"_1k.jpg"))
    var bed:=show_mesh(surface.commit(),Vector3.ZERO,soil)
    bed.name="Basin"
    bed.extra_cull_margin=4.
    water_mat.shader=preload("res://lake.gdshader")
    water_mat.set_shader_parameter("grit",load("res://materials/rocky_trail_rough_1k.jpg"))
    var plane:=PlaneMesh.new()
    plane.size=Vector2(49,39)
    water_mesh=show_mesh(plane,Vector3.ZERO,water_mat)
    water_mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    for i in 121:rise_curve.append(ford_point(5.+float(i)/12.).y)

func configure():
    cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.near=.12
    cam.far=195.
    cam.environment=air
    add_child(cam)
    cam.current=true
    air.background_mode=Environment.BG_COLOR
    air.background_color=Color("111c22")
    air.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    air.ambient_light_energy=.245
    air.ambient_light_color=Color("a3b8c5")
    air.ssao_enabled=true
    air.ssao_radius=1.44
    air.ssao_intensity=3.
    air.tonemap_mode=Environment.TONE_MAPPER_FILMIC
    air.tonemap_exposure=.92
    air.glow_enabled=true
    air.glow_intensity=.42
    air.glow_strength=1.04
    air.glow_bloom=.045
    key_light=directional(Vector3(-7,10,5),"ccdeec",.48,true)
    back_light=directional(Vector3(4,4,-7),"98b4d7",.19,false)
    slate=load("res://art/rock_face_03/RockFace03.tres")
    for i in range(3):
        for j in range(9):
            var nm:="r%d%d"%[i,j]
            var src:Node3D=load("res://kits/"+nm+".glb").instantiate()
            var part:MeshInstance3D=src.find_children("*","MeshInstance3D",true,false)[0]
            rocks[nm]=part.mesh
            src.free()
    for tint in ["b4b8b2","777f8e","818b93","d0bfa5","d9a477","b08965","b0a994","bdc3b4"]:
        var mat:=ShaderMaterial.new()
        mat.shader=preload("res://stone.gdshader")
        mat.set_shader_parameter("tint",Color(tint))
        mat.set_shader_parameter("face",slate.albedo_texture)
        mat.set_shader_parameter("detail",slate.normal_texture)
        mat.set_shader_parameter("grit",slate.roughness_texture)
        mat.set_shader_parameter("strata",palette.size()!=6)
        mat.set_shader_parameter("facies",1 if palette.size() in [4,5] else 0)
        palette.append(mat)
    arch_mat=palette[7]
    arch_mat.set_shader_parameter("neck",true)
    var ar:Node3D=load("res://kits/neck.glb").instantiate()
    var m:Mesh=ar.find_children("*","MeshInstance3D",true,false)[0].mesh
    deck=show_mesh(m,CENTRE,arch_mat)
    deck.extra_cull_margin=1.5
    ar.free()

func markers():
    for s in [["mage",-12.2,3.57,66],["scout",-12.98,2.12,78],["guard",3.9,3.32,-65]]:
        var point:=Vector3(s[1],floor_y(s[1],s[2]),s[2])
        var walker:=place(s[0],point,s[3])
        people.append(walker)
    mark=people[0].to_global(Vector3(-.472,1.886,-.418))
    lamp=light(mark+Vector3(-.14,-.27,.14),"ffbd70",4.4,8.2,true)
    lamp.omni_attenuation=1.15
    light(mark+Vector3(.4,.1,.4),"ffb555",1.24,4.6)
    water_mat.set_shader_parameter("source",mark)
    light(Vector3(3.42,4.5,4.55),"ffd590",2.4,6.6,true)
    light(Vector3(-4.,6.,3.2),"aeddf5",6.35,12.4)
    light(Vector3(-4.,.25,4.),"57b7b2",1.74,7.4)
    light(Vector3(5.,6.4,-5.7),"eee0b9",6.8,13.)
    light(Vector3(12.,6.,3.),"ffc170",3.6,8.)
    light(Vector3(-9.,4.,-7.),"8ac4e5",5.2,10.)
    light(Vector3(1.,4.,-7.),"69c4cb",2.6,10.)
    var rig:Node3D=load("res://kits/shoring.glb").instantiate()
    add_child(rig)
    rig.position=Vector3(15.96,2.72,-1.69)
    rig.rotation_degrees.y=-29.
    var iron:=basic("494038",.51)
    iron.metallic=.67
    var gold:=basic("ffbf64")
    gold.emission_enabled=true
    gold.emission=Color("ff993a")
    gold.emission_energy_multiplier=3.5
    var timber:=[]
    for j in 2:
        var mat:=ShaderMaterial.new()
        mat.shader=preload("res://wood.gdshader")
        mat.set_shader_parameter("grain",load("res://materials/rocky_trail_diff_1k.jpg"))
        mat.set_shader_parameter("axis",j)
        timber.append(mat)
    for ob in rig.find_children("*","MeshInstance3D",true,false):
        var nm:=str(ob.name)
        if nm.begins_with("amber"):ob.material_override=gold
        elif nm.begins_with("iron") or nm.begins_with("pin") or nm=="chain":ob.material_override=iron
        else:ob.material_override=timber[int(nm.begins_with("lintel"))]
    light(rig.to_global(Vector3(-1.09,1.91,.73)),"ffb65c",2.55,5.8,true)

func surface_update():
    for mat in palette:
        mat.set_shader_parameter("water",values[0])
        mat.set_shader_parameter("dip",deg_to_rad(values[2]))
        mat.set_shader_parameter("course",deg_to_rad(values[3]))
        mat.set_shader_parameter("trace",show_line)
    arch_mat.set_shader_parameter("breadth",values[4]/1.66012)
    water_mesh.position.y=values[0]
    soil.set_shader_parameter("water",values[0])
    soil.set_shader_parameter("slide",values[1])
    soil.set_shader_parameter("heap",values[5])
    soil.set_shader_parameter("trace",show_line)
