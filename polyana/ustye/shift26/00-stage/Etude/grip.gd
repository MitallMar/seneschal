extends Node3D
## A short leather sample and a loose end, separate from the creature GLB.
## The measured contact segment is 36 x 8 x 200 mm.
var rig
var palm_i:=0
var local_socket:Transform3D
var keys:Array[Transform3D]=[]
var stop:Transform3D
var segment:Node3D
var ribbon:MeshInstance3D
var source:Dictionary
var last_origin:=Vector3.ZERO
var leather:StandardMaterial3D
func v(q:Array)->Vector3:return Vector3(q[0],q[1],q[2])
func socket(def:Dictionary)->Transform3D:
    return Transform3D(Basis(v(def.across),v(def.normal),v(def.along)),v(def.origin))
func dye(hex:String):
    var m=StandardMaterial3D.new()
    m.albedo_color=Color(hex)
    m.roughness=.83
    m.cull_mode=BaseMaterial3D.CULL_DISABLED
    return m
func piece(dims:Vector3,at:Vector3,material:Material):
    var box=BoxMesh.new()
    box.size=dims
    var m=MeshInstance3D.new()
    m.mesh=box
    m.material_override=material
    segment.add_child(m)
    m.position=at

func start(crab,ref:String):
    rig=crab
    source=JSON.parse_string(FileAccess.get_file_as_string(ref))
    palm_i=rig.bones.find_bone(source.bone)
    local_socket=socket(source.bone_local)
    for k in source.poses:keys.append(socket(k.strip))
    stop=Transform3D(rig.basis,rig.origin+rig.basis*(rig.step*3.+rig.braking))
    transform=stop
    segment=Node3D.new()
    add_child(segment)
    leather=dye("a03921")
    piece(v(source.size),Vector3.ZERO,leather)
    var stitch=dye("e3b976")
    for j in [-1,1]:
        for side in [-1,1]:
            for i in 12:
                piece(Vector3(.0019,.00045,.009),Vector3(side*.013,.004*j,-.086+i*.015),stitch)
    ribbon=MeshInstance3D.new()
    ribbon.material_override=leather
    add_child(ribbon)
    # The loose end of a tensioned strap is attached to a quay post.
    var post=load("res://props/post.glb").instantiate()
    add_child(post)
    post.position=keys[0].origin+Vector3(-.72,-.61,.68)
    post.scale=Vector3.ONE*.83
    for m in post.find_children("*","MeshInstance3D",true,false):
        var timber=dye("664733")
        m.material_override=timber
    fit(0.)

func fit(t:float)->float:
    var sub:float=clampf(t*60.,0.,96.)
    var i=floori(sub)
    var prescribed=keys[i].interpolate_with(keys[mini(i+1,96)],sub-float(i))
    var actual=stop.affine_inverse()*rig.bones.global_transform*rig.bones.get_bone_global_pose(palm_i)*local_socket
    var held=t>=.7-.00001 and t<=35./30.+.00001
    var gap=actual.origin.distance_to(prescribed.origin) if held else 0.
    segment.transform=actual if held else prescribed
    if t>35./30.:
        var elapsed=t-35./30.
        var s=minf(1.,elapsed/.346)
        var q=smoothstep(0.,1.,s)
        var old=segment.basis.z
        var forward=Vector3(old.x,0.,old.z).normalized()
        var settled=Basis(Vector3.UP.cross(forward),Vector3.UP,forward)
        segment.basis=segment.basis.slerp(settled,q)
        segment.position+=Vector3(-.035*q,0,.077*q)
        segment.position.y=maxf(.007,.007+absf(.1*segment.basis.z.y)+absf(.018*segment.basis.x.y))
        segment.position.y=maxf(segment.position.y,keys[70].origin.y-4.905*elapsed*elapsed)
    last_origin=segment.position
    # Loose end beyond the tested straight section. The tab bends down
    # beyond the tips towards the off-screen load.
    var begin=segment.position+segment.basis.z*.1
    var end=keys[0].origin+Vector3(-.72,-.046,.68)
    var reach=begin+segment.basis.z*.20
    var mid=begin.lerp(end,.53)+Vector3(-.04,-.22,.064)
    var geo=SurfaceTool.new()
    geo.begin(Mesh.PRIMITIVE_TRIANGLES)
    for j in 35:
        var w=j/34.
        var p=begin.bezier_interpolate(reach,mid,end,w)
        p.y=maxf(.012,p.y)
        var lateral=segment.basis.x.lerp(Vector3(.75,0,.62),w).normalized()*.018
        geo.add_vertex(p-lateral)
        geo.add_vertex(p+lateral)
        if j>0:
            var h=j*2
            for q in [h-2,h-1,h,h,h-1,h+1]:geo.add_index(q)
    geo.generate_normals()
    ribbon.mesh=geo.commit()
    return gap
