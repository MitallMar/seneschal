extends SceneTree
# Skin vertices with the engine's imported tracks. Clip each triangle at the
# leading and trailing edge of the roof. Testing only vertices misses grazing.
var mesh_data:Array=[]
var actor
var tested:=0
var roof_max:=-100.
var roof_tick:=0
var start_z:=0.
var footprint:=Vector3.ZERO
var floor_min:=100.
var floor_tick:=0
var duration:=0.
var firstframe:=true
var fs:FileAccess
var test_roof:=false
var maximum_behind:=-100.
var min_jamb:=100.
var wall_z0:=.42
var wall_z1:=.71

func _initialize():
    run.call_deferred()

func bind():
    for m in actor.model.find_children("*","MeshInstance3D",true,false):
        if not m.skin:continue
        var binds:=[]
        for i in m.skin.get_bind_count():
            var bone=m.skin.get_bind_bone(i)
            if m.skin.get_bind_name(i)!="":bone=actor.bones.find_bone(m.skin.get_bind_name(i))
            if bone<0:push_error("Missing bind")
            binds.append([bone,m.skin.get_bind_pose(i)])
        for k in m.mesh.get_surface_count():
            var a=m.mesh.surface_get_arrays(k)
            var flat=PackedInt32Array()
            var weights=PackedFloat32Array()
            var lookup=PackedInt32Array()
            var w:PackedFloat32Array=a[Mesh.ARRAY_WEIGHTS]
            var joints:PackedInt32Array=a[Mesh.ARRAY_BONES]
            var verts:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
            var width=w.size()/verts.size()
            for j in verts.size():
                lookup.append(flat.size())
                for n in width:
                    if w[j*width+n]>.0000001:
                        flat.append(joints[j*width+n])
                        weights.append(w[j*width+n])
            lookup.append(flat.size())
            mesh_data.append([verts,a[Mesh.ARRAY_INDEX],binds,flat,weights,lookup])

func examine(tick:int):
    var highest:=-100.
    var lowest:=100.
    var widest:=0.
    var global_pose=actor.bones.global_transform
    for data in mesh_data:
        var coords:PackedVector3Array=data[0]
        var faces:PackedInt32Array=data[1]
        var xforms:Array[Transform3D]=[]
        for b in data[2]:xforms.append(global_pose*actor.bones.get_bone_global_pose(b[0])*b[1])
        var ids:PackedInt32Array=data[3]
        var influence:PackedFloat32Array=data[4]
        var offsets:PackedInt32Array=data[5]
        var pts:=PackedVector3Array()
        pts.resize(coords.size())
        var local_top:=-100.
        for j in coords.size():
            var p:=Vector3.ZERO
            for n in range(offsets[j],offsets[j+1]):
                p+=(xforms[ids[n]]*coords[j])*influence[n]
            p.z-=start_z
            lowest=minf(lowest,p.y)
            if firstframe:footprint=footprint.max(p.abs())
            local_top=maxf(local_top,p.y)
            if p.z>=wall_z0 and p.z<=wall_z1:
                highest=maxf(highest,p.y)
                widest=maxf(widest,absf(p.x))
            pts[j]=p
        if test_roof and local_top>highest:
            for j in range(0,faces.size(),3):
                var a:Vector3=pts[faces[j]]
                var b:Vector3=pts[faces[j+1]]
                var c:Vector3=pts[faces[j+2]]
                if maxf(a.y,maxf(b.y,c.y))<=highest:continue
                if maxf(a.z,maxf(b.z,c.z))<wall_z0 or minf(a.z,minf(b.z,c.z))>wall_z1:continue
                for k in 3:
                    var u:Vector3=pts[faces[j+k]]
                    var v:Vector3=pts[faces[j+(k+1)%3]]
                    for edge in [wall_z0,wall_z1]:
                        if (u.z-edge)*(v.z-edge)<0.:
                            highest=maxf(highest,lerpf(u.y,v.y,(edge-u.z)/(v.z-u.z)))
        tested+=coords.size()
    firstframe=false
    if highest>roof_max:
        roof_max=highest
        roof_tick=tick
    if lowest<floor_min:
        floor_min=lowest
        floor_tick=tick
    min_jamb=minf(min_jamb,.189-widest)
    fs.store_csv_line(PackedStringArray([str(tick),str(lowest),str(highest if highest>=-.001 else ""),str(widest)]))

func run():
    var args=OS.get_cmdline_user_args()
    var output=args[0]
    var id=args[1]
    var code=id.left(3)
    var config=JSON.parse_string(FileAccess.get_file_as_string("res://cast.json"))[code]
    DirAccess.make_dir_recursive_absolute(output)
    fs=FileAccess.open(output.path_join("skin.csv"),FileAccess.WRITE)
    fs.store_line("tick_120hz,min_y,roof_max_y,half_width_inside")
    actor=preload("res://performer.gd").new()
    root.add_child(actor)
    if not actor.start(code,"res://animals/"+id+".glb",config):quit(1);return
    bind()
    start_z=actor.step.z*3.+actor.braking.z
    if args.size()>2:wall_z0=args[2].to_float()
    if args.size()>3:wall_z1=args[3].to_float()
    var total=roundi(actor.duration()*120.)
    for j in range(total+1):
        actor.play_take(j/120.)
        test_roof=code=="F02" and j>=roundi((actor.cycle_length*3.+actor.brake_length)*120.)-1
        examine(j)
    fs.close()
    print("QA ",id," n=",total+1," vertices=",tested," y_min=",floor_min," tick=",floor_tick," roof_max=",roof_max," tick=",roof_tick," clearance_mm=",1000.*(.27-roof_max)," approx_side_mm=",1000.*min_jamb," extent=",footprint)
    var fail=not tested or (code=="F02" and (roof_max>.27 or roof_max<.1 or min_jamb<0)) or floor_min<-.004
    quit(1 if fail else 0)
