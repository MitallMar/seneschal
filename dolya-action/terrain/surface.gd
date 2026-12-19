extends SceneTree
# No visual proxy is trusted for navigation. Compare what is actually sent
# to the GPU with the sampler used under the party's boots.
func _initialize():
    call_deferred("_run")

func _run():
    var ground = load("res://ground.gd").new()
    if not ground.load_map():
        quit(1)
        return
    var view = load("res://terrain.gd").new()
    root.add_child(view)
    view.setup(ground)
    var chunks = {}
    var triangles = 0
    var maximum = 0.
    var rays = 0
    var failures = 0
    var points = ground.places.values()
    for sample in ground.info.finds:
        points.append(ground.vec(sample.approach))
    for p in points:
        var key = Vector2i((p/(ground.scale_m*view.CHUNK)).floor())
        if not chunks.has(key):
            var chunk = view._make_chunk(key)
            chunks[key] = chunk
            for body in chunk.get_children():
                if not body is MeshInstance3D or body.material_override != view.silt: continue
                var faces = body.mesh.get_faces()
                for i in range(0,faces.size(),3):
                    var q = (faces[i]+faces[i+1]+faces[i+2])/3.
                    var test = Vector2(q.x,q.z)
                    if not ground.open(test,0.): failures+=1
                    maximum = maxf(maximum,absf(q.y-ground.altitude(test)))
                    triangles += 1
        view._horizon(0,p)
        # One R8 range unit is 60/255 m. Probe just outside rounding error.
        for i in view.ANGLES:
            var r = view.cuts[i]*view.REACH/255.
            var v = view.azimuth[i]
            if not ground.ray(p,p+v*(r-.17)): failures+=1
            if r<view.REACH-.17 and ground.ray(p,p+v*(r+.17)): failures+=1
            rays += 1
    print("SURFACE chunks=",chunks.size()," triangles=",triangles," max_m=",maximum," rays=",rays," failures=",failures)
    quit(1 if triangles==0 or failures>0 or maximum>.001 else 0)
