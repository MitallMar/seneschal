extends "res://still.gd"
# Keep the study's lights, characters, sand, dock, water and distant ridges.
var original:Array[Node3D]=[]
var background_faces:Dictionary={}
var backdrop:Array[ShaderMaterial]=[]
var old_gems:Array[Node3D]=[]
var masses:Array[Node3D]=[]
var stone_cache:Dictionary={}
var base:Node3D
var treasures:Node3D
var forms:Array[Node3D]=[]
var pit:Node3D
var creature:Node3D
var player:AnimationPlayer
var pieces:Array[Node3D]=[]
var prism:ShaderMaterial
var waste:Array[Node3D]=[]
var art_mode:=1
var mined:=0
var gem_type:=0
var fixture:=true
var hunter:=true
var waking:=false

func quarry():
    var before:=get_child_count()
    super.quarry()
    for i in range(before,get_child_count()):
        var ob:=get_child(i)
        if ob is Decal:original.append(ob)
        if ob is MeshInstance3D and i-before<28:
            background_faces[ob]=ob.material_override
        if ob is MeshInstance3D and i-before>=28 and i-before<56:
            if ob.position.z<brink(ob.position.x)-3.4: original.append(ob)

func druzy():
    var start:=get_child_count()
    super.druzy()
    for j in range(start,get_child_count()):
        if get_child(j) is MeshInstance3D:old_gems.append(get_child(j))

func family(index:int) -> ShaderMaterial:
    var mat:=ShaderMaterial.new()
    mat.shader=preload("res://strata.gdshader")
    mat.set_shader_parameter("tint",Color(["b8bdb8","ca9f7d","8498b0"][index]))
    mat.set_shader_parameter("facies",index)
    mat.set_shader_parameter("face",slate.albedo_texture)
    mat.set_shader_parameter("detail",slate.normal_texture)
    mat.set_shader_parameter("grit",slate.roughness_texture)
    return mat

func piece(kind:int,ix:int,parent:Node3D,pt:Vector3,sz:Vector3,yaw:float,tilt:float,mat:Material,lightweight:=false)->MeshInstance3D:
    var tag:="r%d%d"%[kind,posmod(ix,9)]
    if not stone_cache.has(tag):
        var obj:Node3D=load("res://kits/"+tag+".glb").instantiate()
        var body:MeshInstance3D=obj.find_children("*","MeshInstance3D",true,false)[0]
        stone_cache[tag]=body.mesh
        obj.free()
    var instance:=MeshInstance3D.new()
    instance.mesh=stone_cache[tag]
    instance.material_override=mat
    var bb:=instance.get_aabb()
    instance.rotation_degrees=Vector3(0,yaw,tilt)
    instance.scale=sz/bb.size
    instance.position=pt-instance.basis*bb.get_center()
    instance.set_meta("profile",tag)
    if lightweight:instance.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    parent.add_child(instance)
    return instance

func build_wall(j:int):
    var parent:=Node3D.new()
    add_child(parent)
    masses.append(parent)
    var mat:=family(j)
    var rear:=family(j)
    rear.set_shader_parameter("tint",Color(["9b9e9d","ac8972","748295"][j]))
    backdrop.append(rear)
    var dice:=RandomNumberGenerator.new()
    dice.seed=1827
    # Lower faces step back from the path. Bulk and rhythm vary with the rock.
    for i in range(-10,11):
        var x:=i*2.52
        var dip:=-27.+dice.randf_range(-6.,6.)
        var tall:=dice.randf_range(4.5,8.2)
        var notch:=absf(x-4.45)<2.35 or absf(x+5.1)<1.9
        var z:=toe(x)-2.46-(.73 if notch or absf(x+1.85)<2.2 else 0.)
        if j==0:
            piece(j,i,parent,Vector3(x,tall*.34,z),Vector3(5.92,tall,5.25),dip,8.,mat)
            piece(j,i+3,parent,Vector3(x+.73,tall*.77,z-1.28),Vector3(6.,tall*.83,4.7),dip-12.,-7.,mat)
        elif j==1:
            for a in range(4):
                var y:=tall*(a*.258+.033)
                piece(j,i*3+a,parent,Vector3(x+.3*cos(i+a),y,z-a*.15),Vector3(7.6,tall*.44,5.27),dip-8.+a*4,-7.2,mat)
        else:
            for col in range(3):
                var h:=tall*(.83+.28*sin(col*3.732+i))
                var c:=i*3+col
                var q:=x+col*.85
                piece(j,c,parent,Vector3(q,h*.4,toe(q)-1.75-(.66 if notch or absf(q+1.85)<2.35 else 0.)),Vector3(1.98,h,2.73),dip+c*41.,-4.2,mat)
            piece(j,i,parent,Vector3(x,tall*.53,z-2.6),Vector3(6.7,tall*1.67,4.8),dip,1.,mat)
        if not notch and absf(x+1.85)>2.02:
            var h:=dice.randf_range(.85,2.9)
            piece(j,i*2,parent,Vector3(x,h*.22,toe(x)-.54),Vector3(3.47,h,2.45),dip,8.,mat)
    for i in range(-4,5):
        var x:=5.8*i
        piece(j,3*i+1,parent,Vector3(x,3.8,toe(x)-7.),Vector3(10.,10.4+sin(i*4.44)*3.,8.3),-33.+12*sin(i),-6.,mat)
    for i in range(41):
        var x:=i*1.21-24.65
        if absf(x-4.42)<1.54 or absf(x+5.2)<1.93 or absf(x+1.93)<2.03: continue
        var y:=dice.randf_range(.42,1.3)
        piece(j,i*7,parent,Vector3(x,y*.17,toe(x)+.24),Vector3(2.23,y,1.6),-27.+i*12.,cos(i)*8.,mat)
    parent.visible=false

func pile():
    # Keep loose stone and the support of the animals below the crest.
    var sand:=RandomNumberGenerator.new()
    sand.seed=641
    var groups:={}
    for i in 445:
        var x:=sand.randf_range(-16.,16.)
        var bank:=i%4==0
        var z:=brink(x)-.09+ sand.randf_range(-.55,.28) if bank else toe(x)+.46+pow(sand.randf(),1.7)*1.44
        var size:=.033+.33*pow(sand.randf(),2.7)
        if bank:size*=.72
        if absf(x+1.83)<1.35 and z>toe(x)+.72:continue
        if absf(x-4.45)<1.4 and z>toe(x)+1.2:continue
        var rot:=Basis.from_euler(Vector3(sand.randf_range(-.22,.22),sand.randf()*6.28,sand.randf_range(-.3,.3)))
        var key:=i%5
        if not groups.has(key):groups[key]=[]
        groups[key].append(Transform3D(rot.scaled_local(Vector3(1.,.53,.81)*size*.22),Vector3(x,altitude(x,z)-size*.08,z)))
    # A broken, wet ribbon over the existing shore. Leave the dock clear.
    for i in 115:
        var x:=-17.+i*.297
        if abs(x+6.66)<1.86 or sin(x*1.07)<-.58:continue
        var z:=brink(x)+sand.randf_range(-.26,.19)
        var s:=sand.randf_range(.046,.089)
        var key:=7 if i%3 else 8
        if not groups.has(key):groups[key]=[]
        var rot:=Basis.from_euler(Vector3(.19,sand.randf_range(-.9,.35),-.2))
        groups[key].append(Transform3D(rot.scaled_local(Vector3(s,s*.41,s*.57)),Vector3(x,maxf(altitude(x,z),-.48)-.07,z)))
    for k in groups:
        var node:=MultiMeshInstance3D.new()
        var mm:=MultiMesh.new()
        mm.transform_format=MultiMesh.TRANSFORM_3D
        mm.mesh=chip_mesh(k)
        mm.instance_count=groups[k].size()
        for i in mm.instance_count:mm.set_instance_transform(i,groups[k][i])
        node.multimesh=mm
        node.material_override=mineral[k%6]
        if k>=7:
            var damp:=slate.duplicate() as StandardMaterial3D
            damp.albedo_color=Color("718285" if k==7 else "777463")
            damp.roughness=.29
            node.material_override=damp
        base.add_child(node)

func at_edge(x:float,advance:float)->Vector3:
    var z:=toe(x)+advance
    return Vector3(x,altitude(x,z),z)

func add_pit():
    pit=load("res://kits/shoring.glb").instantiate()
    base.add_child(pit)
    pit.position=at_edge(-5.32,1.02)
    pit.rotation_degrees.y=-26.
    var metal:=basic("494038",.51)
    metal.metallic=.67
    var glow:=basic("ffbf64")
    glow.emission_enabled=true
    glow.emission=Color("ff993a")
    glow.emission_energy_multiplier=3.5
    for ob in pit.find_children("*","MeshInstance3D",true,false):
        var nm:=str(ob.name)
        if nm.begins_with("amber"):ob.material_override=glow
        elif nm.begins_with("iron") or nm.begins_with("pin") or nm=="chain":ob.material_override=metal
        else:
            var wood:=ShaderMaterial.new()
            wood.shader=preload("res://wood.gdshader")
            wood.set_shader_parameter("grain",load("res://materials/rocky_trail_diff_1k.jpg"))
            wood.set_shader_parameter("axis",1 if nm.begins_with("lintel") else 0)
            ob.material_override=wood
    print("PIT ",pit.get_child_count())

func add_crop(key:String):
    treasures=load("res://kits/"+key+".glb").instantiate()
    forms.append(treasures)
    base.add_child(treasures)
    treasures.position=at_edge(4.47,1.2)
    treasures.rotation_degrees.y=-22.

    for item in treasures.find_children("*","MeshInstance3D",true,false):
        var label:=str(item.name)
        if label.begins_with("crystal") or label.begins_with("splint"):
            item.material_override=prism
            item.set_meta("crop",int(label.split("_")[0].right(1)))
            pieces.append(item)
        else:item.material_override=mineral[3 if label=="matrix" else label.to_int()%4]
func add_vein():
    prism=ShaderMaterial.new()
    prism.shader=preload("res://prism.gdshader")
    for key in ["vein","amber","needle"]:add_crop(key)
    print("VEIN removable=",pieces.size())
    for i in 24:
        var debris:=show_mesh(chip_mesh(i),Vector3.ZERO,mineral[i%4])
        debris.reparent(base)
        var x:=4.49+sin(i*31.15)*1.54
        debris.position=at_edge(x,2.03+.49*cos(i*2.22))
        debris.position.y+=.018
        debris.rotation.y=i*3.3
        debris.scale=Vector3(.022,.012,.014)*(1.+.47*sin(i))
        waste.append(debris)

func add_hunter():
    creature=load("res://animals/K01_v01.glb").instantiate()
    base.add_child(creature)
    creature.position=at_edge(-1.58,1.42)
    creature.rotation_degrees.y=-12
    creature.scale=Vector3.ONE*1.5
    player=creature.find_children("*","AnimationPlayer",true,false)[0]
    for part in creature.find_children("*","MeshInstance3D",true,false):
        for k in part.mesh.get_surface_count():
            var coat=part.mesh.surface_get_material(k).duplicate()
            coat.albedo_color=Color("c4bbb1")
            part.set_surface_override_material(k,coat)
    player.play("K01_Ambush")
    player.seek(0.,true)
    player.advance(0.)
    player.pause()
    print("AMBUSH ",player.get_animation_list())

func refresh():
    for ob in original:ob.visible=art_mode==0
    for ob in background_faces:
        ob.material_override=background_faces[ob] if art_mode==0 else backdrop[art_mode-1]
    for ob in old_gems:ob.visible=art_mode==0 or not fixture
    for i in masses.size():masses[i].visible=i==art_mode-1
    base.visible=art_mode!=0 and fixture
    for node in pieces:node.visible=node.get_meta("crop")>mined
    for i in waste.size():waste[i].visible=i<mined*8
    prism.set_shader_parameter("style",float(gem_type))
    for k in forms.size():forms[k].visible=k==gem_type
    creature.visible=hunter

func assemble():
    build(false)
    base=Node3D.new()
    add_child(base)
    for j in 3:build_wall(j)
    pile()
    add_vein()
    add_pit()
    add_hunter()
    refresh()
    print("ARCHIVE ",original.size()," / ",old_gems.size()," PROFILES ",stone_cache.size())
