extends SceneTree
var view
var ground
var room
var camera

func _initialize():
    call_deferred("_run")
func _run():
    ground=load("res://ground.gd").new()
    if not ground.load_map():
        quit(1)
        return
    print("depth ",ground.info.depth)
    room=Node3D.new()
    root.add_child(room)
    camera=Camera3D.new()
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    room.add_child(camera)
    camera.near=.15
    camera.far=210
    camera.current=true
    view=load("res://terrain.gd").new()
    room.add_child(view)
    view.setup(ground)
    if ground.info.depth == 1: view.set_trail(["fork","turn","high","niche","bridge","arch","bank","guard","watch","shallows","hall","south","cut","gate","mouth"])
    var d = ground.places
    var names = ["mouth","fork","turn","arch","watch","bank"] if ground.info.depth == 1 else ["up2","bend","ridge","fork"]
    var poly = PackedVector2Array([d[names[0]]])
    for i in range(1,names.size()):
        var path = ground.path(poly[-1],d[names[i]])
        assert(path.size()>0)
        poly.append_array(path)
    var locs = PackedVector2Array()
    for i in 6:
        locs.append(poly[0])
    var center = poly[0]
    var costs = []
    var deltas = []
    var counts = []
    var t1 = Time.get_ticks_usec()
    var progress=1
    var t = 0
    var gap = 0
    var distance = 0.
    while t < 1150 and progress < poly.size():
        var delta= .41 if t>50 else .0
        var here=center
        center=center.move_toward(poly[progress],delta)
        distance+=here.distance_to(center)
        if center==poly[progress]:progress+=1
        camera.size=24+14*sin(.051*t)
        var v=ground.point(center,.6)
        var yaw=.009*t
        camera.position=v+Vector3(sin(yaw)*.6,.8,cos(yaw)*.6)*82
        camera.look_at(v)
        for i in 6:
            var origin=center+Vector2(((i%3)-1)*1.6,(floor(i/3.)-.5)*1.9)
            locs[i]=ground.nearest(origin)
        var t0=Time.get_ticks_usec()
        view.set_observers(locs)
        view.update_view(center,camera,.016)
        if t==0:print("cold us ",Time.get_ticks_usec()-t0)
        if t > 48:
            costs.append(Time.get_ticks_usec()-t0)
            counts.append(view.chunks.size())
            deltas.append(t0-t1)
            for k in 6:
                var test=center+Vector2.from_angle(k*TAU/6.)*camera.size*1.05
                if not view.chunks.has(Vector2i((test/20.).floor())) and ground.open(test):gap+=1
        t1=t0
        t+=1
        await process_frame
    print("frames ",t," distance ",distance," gap ",gap)
    for series in [costs,deltas,counts]:
        series.sort()
        var i=series.size()
        print("min p50 p95 p99 max ",series[0]," ",series[i/2]," ",series[int(i*.95)]," ",series[int(i*.99)]," ",series[-1])
    print("done")
    quit(1 if gap > 0 else 0)
