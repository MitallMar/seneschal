extends SceneTree
var failures:=0
var record:FileAccess
func _initialize():
    run.call_deferred()

func expect(value:bool,reason:String):
    if not value:
        push_error(reason)
        failures+=1

func vector(a:Array)->Vector3:
    return Vector3(a[0],a[1],a[2])

func metre():
    var unit=load("res://geology/M01.glb").instantiate()
    root.add_child(unit)
    var m=unit.find_children("*","MeshInstance3D",true,false)[0]
    var box:AABB=m.global_transform*m.get_aabb()
    # The renderer pads its culling box. Calibrate only on imported vertices.
    var measured:=AABB(m.global_transform*m.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX][0],Vector3.ZERO)
    for i in m.mesh.get_surface_count():
        for p in m.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
            measured=measured.expand(m.global_transform*p)
    expect(measured.size.is_equal_approx(Vector3.ONE) and absf(measured.position.y)<.00001,"Wrong cube "+str(measured))
    print("CAL measured ",measured)
    var front:=Vector3.ZERO
    var count:=0
    for i in m.mesh.get_surface_count():
        var mat=m.mesh.surface_get_material(i)
        if mat.resource_name.begins_with("Iron bloom"):
            var a=m.mesh.surface_get_arrays(i)
            for p in a[Mesh.ARRAY_VERTEX]:
                front+=m.global_transform*p
                count+=1
    expect(count>0 and front.z>0 and absf(front.z/count-.5)<.0001,"Front must face +Z "+str(front))
    print("CAL metre ",box," axis ",front/maxi(1,count))
    unit.free()

func bone_map(rig:Skeleton3D)->Dictionary:
    var indices:={}
    for i in rig.get_bone_count():
        var name=String(rig.get_bone_name(i))
        indices[name.replace(".","_")]=i
    return indices

func pose(rig:Skeleton3D)->Array[Transform3D]:
    var a:Array[Transform3D]=[]
    for i in rig.get_bone_count():a.append(rig.get_bone_global_pose(i))
    return a

func delta(first:Array[Transform3D],last:Array[Transform3D])->Vector2:
    var d:=Vector2.ZERO
    for i in first.size():
        d.x=maxf(d.x,first[i].origin.distance_to(last[i].origin))
        for axis in 3:d.y=maxf(d.y,first[i].basis[axis].distance_to(last[i].basis[axis]))
    return d

func animal(code:String,model:String):
    var actor=preload("res://performer.gd").new()
    root.add_child(actor)
    var config=JSON.parse_string(FileAccess.get_file_as_string("res://cast.json"))[code]
    if not actor.start(code,model,config):
        expect(false,"Could not bind "+model)
        actor.free()
        return
    var ref=model.get_basename()+".json"
    var points=JSON.parse_string(FileAccess.get_file_as_string(ref)) if FileAccess.file_exists(ref) else {}
    var lookup=bone_map(actor.bones)
    var ids:={}
    if code in ["F01","F03","F02"]:
        for name in points:
            var alias=name.replace(".","_")
            if lookup.has(alias):ids[name]=lookup[alias]
        expect(ids.size()==(4 if code=="F02" else 8),"Unexpected number of foot anchors "+str(ids))
    var phases=["move","brake","act"] if actor.brake_length>0. else ["move","act"]
    if actor.player.has_animation("F02_Crawl"):phases.append("passage")
    var previous:Array[Transform3D]=[]
    for phase in phases:
        var duration=3.*actor.cycle_length if phase=="move" else actor.action_length
        if phase=="brake":duration=actor.brake_length
        if phase=="passage":duration=4.8
        var n=roundi(duration*60.)
        var contacts:={}
        var slip:=0.
        var lift:=0.
        var worst:=""
        var min_ground:=100.
        var min_count:=999
        var max_pose:=Vector2.ZERO
        var first:Array[Transform3D]
        var last:Array[Transform3D]
        var max_jump:=0.
        for j in range(n+1):
            var t=j/60.
            if phase=="move":actor.move_at(t)
            elif phase=="brake":actor.brake_at(t)
            elif phase=="passage":actor.traverse(t)
            else:actor.act_at(t)
            var current=pose(actor.bones)
            if j==0:first=current
            else:max_jump=maxf(max_jump,delta(last,current).x)
            last=current
            var motion=delta(first,current)
            max_pose.x=maxf(max_pose.x,motion.x)
            max_pose.y=maxf(max_pose.y,motion.y)
            var hits:=0
            for name in ids:
                var a=points[name]
                var v=actor.tip(ids[name],vector(a.local))
                var f=fposmod(t/actor.cycle_length+float(a.phase_offset)+.000001,1.)
                var down=phase=="act" or f<=config.stance+.000002
                if phase=="brake":
                    if code=="F02":down=t/duration>=a.brake_ground[0]-.000001 and t/duration<=a.brake_ground[1]+.000001
                    else:
                        down=true
                        if a.brake_air.size()==2:down=not (t/duration>a.brake_air[0]+.00001 and t/duration<a.brake_air[1]-.00001)
                if phase in ["act","passage"] and code=="F02":
                    var crawl=phase=="passage" and (t>1.2 and t<4.4)
                    var u=fposmod((t-1.2)/.8,1.) if crawl else ((t-3.2 if t>=4.4 else t)/1.6)
                    down=true
                    for interval in (a.crawl_air if crawl else a.duck_air):
                        if u>interval[0]+.00001 and u<interval[1]-.00001:down=false
                min_ground=minf(min_ground,v.y)
                if down:
                    hits+=1
                    if not contacts.has(name):contacts[name]=v
                    var ds=Vector2(v.x,v.z).distance_to(Vector2(contacts[name].x,contacts[name].z))
                    if ds>slip:
                        slip=ds
                        worst=str(name,"@",t)
                    lift=maxf(lift,absf(v.y))
                else:contacts.erase(name)
                record.store_csv_line(PackedStringArray([code,phase,str(j),name,str(v.x),str(v.y),str(v.z),str(int(down))]))
            min_count=mini(min_count,hits)
        var loop=delta(first,last)
        print("QA ",code," ",phase," samples=",n+1," displacement=",max_pose," max_jump=",max_jump," return=",loop," slip_mm=",slip*1000," contact_mm=",lift*1000," minimum_y_mm=",min_ground*1000 if ids else "n/a"," feet=",min_count," peak=",worst)
        expect(max_pose.y>.04,"Pose frozen "+phase)
        if phase!="brake":expect(loop.x<.002 and loop.y<.015,"Loop gap "+phase)
        if previous.size()>0 and actor.brake_length>0.:
            var gap=delta(previous,first)
            print("QA transition to ",phase," ",gap)
            expect(gap.x<.002 and gap.y<.018,"Transition discontinuity "+phase)
        previous=last
        if ids:
            var least:int=(0 if phase=="move" else 2) if code=="F02" else 4
            expect(min_count>=least,"Lost support")
            expect(slip<.004 and lift<.004 and min_ground>-.004,"Foot drift or penetration")
    actor.free()

func run():
    var args=OS.get_cmdline_user_args()
    var dest=args[0]
    DirAccess.make_dir_recursive_absolute(dest)
    record=FileAccess.open(dest.path_join("contacts.csv"),FileAccess.WRITE)
    record.store_line("id,clip,frame60,bone,x,y,z,stance")
    metre()
    for arg in args.slice(1):
        var code=arg.left(3)
        animal(code,"res://animals/"+arg+".glb")
    record.close()
    print("SUMMARY failed=",failures)
    quit(1 if failures>0 else 0)
