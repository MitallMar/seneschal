extends SceneTree
## Three cycles, direct support probes in world coordinates, plus a planar incline.
const Actor=preload("res://hound.gd")
var report=[]
var ok=true

func _initialize():
    call_deferred("test")

func test():
    var args=OS.get_cmdline_user_args()
    var unit=Actor.new()
    root.add_child(unit)
    unit.setup(args[1],"",Actor.data())
    for deg in [0.,12.,-12.]:
        var up=Vector3.UP.rotated(Vector3.RIGHT,deg_to_rad(deg))
        var f=Vector3.FORWARD.slide(up).normalized()
        var right=f.cross(up).normalized()
        var origin=Transform3D(Basis(right,up,-f),Vector3(-.55,.61,1.4))
        for move in ["walk","trot","run"]:
            var clip=unit.clips[move]
            var route=unit.route([move,move,move])
            var lock={}
            var peak=0.
            var below=0.
            var drift=0.
            var supports=0
            var max_tilt=0.
            var step_count=roundi(route.length*240.)
            for j in step_count+1:
                var t=j/240.
                unit.sample(route,t,origin)
                var snap=unit.local_sec
                var dot_y=(unit.global_basis.y).dot(up)
                max_tilt=maxf(max_tilt,absf(1.-dot_y))
                for i in 4:
                    var leg=Actor.PAWS[i]
                    var planted=false
                    for contact in clip.contacts[leg]:
                        if snap>=contact[0]-.000001 and snap<=contact[1]+.000001:planted=true
                    if not planted:
                        lock.erase(i)
                        continue
                    var paw=unit.paw(i)
                    if not lock.has(i):lock[i]=paw
                    var diff=paw-lock[i]
                    peak=maxf(peak,diff.slide(up).length())
                    below=maxf(below,absf((paw-origin.origin).dot(up)))
                    supports+=1
                var target=origin*Vector3(0.,0.,clip.root[-1][2]*t/clip.duration)
                drift=maxf(drift,unit.global_position.distance_to(target))
            var length=absf(clip.root[-1][2]*3.)
            var actual=unit.global_position.distance_to(origin.origin)
            ok=ok and supports>=72 and absf(actual-length)<.0002 and peak<.005 and below<.005 and max_tilt<.00001
            report.append({"degrees":deg,"clip":move,"cycles":3,"ticks":step_count+1,"support_samples":supports,"lock_xz_mm":peak*1000.,"normal_mm":below*1000.,"path_m":actual,"wanted_m":length,"deviation_linear_mm":drift*1000.,"tilt_error_dot":max_tilt})
            print("VERIFY ",deg," ",move," support ",supports," lock %.3f normal %.3f travel %.5f"%[peak*1000.,below*1000.,actual])
    # Stop in front of an obstacle by reserving the braking distance from the
    # actual track and the maximum forward extent of the face in the stopping pose.
    var route=unit.route(["start","run","run","stop"])
    var wall=-2.7
    var reserve=.055
    var over=0.
    var stop=unit.clips.stop
    for i in roundi(stop.duration*240.)+1:
        unit.pose("stop",i/240.)
        over=maxf(over,-unit.marker("Head",Vector3(unit.book.nose_rest[0],unit.book.nose_rest[1],unit.book.nose_rest[2])).z)
    var base=Actor.at(Vector3(0.,0.,wall+over+reserve-route.start[-1][2].origin.z))
    var closest=INF
    for i in roundi(route.length*240.)+1:
        unit.sample(route,i/240.,base)
        var nose=unit.marker("Head",Vector3(unit.book.nose_rest[0],unit.book.nose_rest[1],unit.book.nose_rest[2]))
        closest=minf(closest,nose.z-wall)
    var last=unit.transform
    unit.sample(route,route.length+1.,base)
    ok=ok and closest>.035 and closest<.075 and last.is_equal_approx(unit.transform)
    report.append({"brake_m":-stop.root[-1][2],"nose_to_wall_m":closest,"reserve_m":reserve})
    var fp=FileAccess.open(args[0]+"/terrain.json",FileAccess.WRITE)
    fp.store_string(JSON.stringify(report,"\t"))
    fp.close()
    unit.free()
    print("RESULT ","PASS" if ok else "FAIL"," support planes / wall ",closest)
    quit(0 if ok else 1)
