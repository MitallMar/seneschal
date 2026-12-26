extends SceneTree
# Contact and temporal checks on the actual imported GLBs.
var bad:=0
func _initialize():
    test.call_deferred()
func verify(ok:bool,msg:String):
    if not ok:
        bad+=1
        push_error(msg)
func off(t:float,intervals:Array)->bool:
    for pair in intervals:
        if t>pair[0]+.00001 and t<pair[1]-.00001:return true
    return false

func test():
    var args=OS.get_cmdline_user_args()
    var config=JSON.parse_string(FileAccess.get_file_as_string("res://cast.json"))
    DirAccess.make_dir_recursive_absolute(args[0])
    for file in args.slice(1):
        var id=file.split("_")[0]
        var specimen=preload("res://performer.gd").new()
        root.add_child(specimen)
        var base="res://animals/"+file
        if id=="K01":specimen.scale=Vector3.ONE*1.5
        var presets=config.F01 if id=="K01" else config[id]
        verify(specimen.start(id,base+".glb",presets),"Binding error "+id)
        var anchors=JSON.parse_string(FileAccess.get_file_as_string(base+".json")) if FileAccess.file_exists(base+".json") else {}
        var rig=specimen.bones
        var before:=[]
        var active:={}
        var peak_drift:=0.
        var max_step:=0.
        var maximum_y:=0.
        var min_contact:=100
        var total=roundi(specimen.duration()*120.)
        var low:=99.
        var still:=0.
        var action_count=specimen.player.get_animation_list().size()
        var switches:=[]
        var name_before:=""
        var f=FileAccess.open(args[0].path_join(id+".csv"),FileAccess.WRITE)
        f.store_line("tick,clip,contacts,max_joint_delta,drift")
        for tick in range(total+1):
            var t=tick/120.
            specimen.play_take(t)
            var seen=String(specimen.player.current_animation)
            var pose:=[]
            var delta_p:=0.
            for j in rig.get_bone_count():
                var p:Transform3D=rig.global_transform*rig.get_bone_global_pose(j)
                pose.append(p)
                if tick>0:
                    var distance:float=p.origin.distance_to(before[j].origin)
                    delta_p=maxf(delta_p,distance)
                    still=maxf(still,p.basis.z.distance_to(before[j].basis.z))
            if seen!=name_before:
                switches.append([tick,seen,snappedf(delta_p,.00001)])
                name_before=seen
            before=pose
            max_step=maxf(max_step,delta_p)
            var count:=0
            for key in anchors:
                var a=anchors[key]
                var touch=true
                if id=="K01":
                    var dead=a.ambush_air_seconds
                    touch=not(t>dead[0]+.00001 and t<dead[1]-.00001)
                if id=="F05" and t>=1.6 and t<=4.0:touch=not off((t-1.6)/2.4,a.turn_air)
                if id=="M3":
                    if t>=4.4:touch=not off(t-4.4,a.charge_air_seconds)
                    elif t>2.8:touch=not off(t-2.8,a.ram_air_seconds)
                var n=rig.find_bone(key)
                if n<0:verify(false,"Anchor "+key);break
                var q=a.local
                var point:Vector3=pose[n]*Vector3(q[0],q[1],q[2])
                low=minf(low,point.y)
                if touch:
                    count+=1
                    if not active.has(key):active[key]=point
                    peak_drift=maxf(peak_drift,point.distance_to(active[key]))
                    maximum_y=maxf(maximum_y,absf(point.y))
                else:active.erase(key)
            min_contact=mini(min_contact,count)
            f.store_line(str(tick,",",seen,",",count,",",delta_p,",",peak_drift))
        f.close()
        print("QA ",id," n=",total+1," min=",min_contact," vertical_mm=",maximum_y*1000," drift_mm=",peak_drift*1000," low=",low if anchors else "NA"," delta=",max_step," turn=",still," changes=",switches)
        verify(still>.001 or max_step>.00001,"No motion in "+id)
        verify(max_step<.16,"Jump "+id)
        if anchors:
            verify(maximum_y<.004 and peak_drift<.006 and low>-.004,"Contact failure "+id)
            verify(min_contact>=int(ceil(anchors.size()*.5)),"Lost contacts "+id)
        if id=="K01":verify(specimen.player.has_animation("K01_Ambush") and action_count==4,"No ambush")
        specimen.free()
    print("SUMMARY failed=",bad)
    quit(1 if bad else 0)
