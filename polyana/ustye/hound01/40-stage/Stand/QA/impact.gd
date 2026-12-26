extends SceneTree
const Actor=preload("res://hound.gd")
const SetModel=preload("res://field.gd")
const Guard=preload("res://defender.gd")

func _initialize():
    call_deferred("test")

func test():
    var args=OS.get_cmdline_user_args()
    var field=SetModel.new()
    root.add_child(field)
    field.build()
    var unit=Actor.new()
    field.add_child(unit)
    unit.setup(args[1],args[2],Actor.data())
    unit.contact_shade(true)
    var guard=Guard.new().build(field)
    var moment=0.
    for event in unit.clips.strike.events:
        if event.name=="contact":moment=event.t
    unit.pose("strike",moment)
    guard.place(unit.fang(),moment,unit.edge())
    print("QA target ",guard.site," alignment mm ",guard.alignment*1000.)
    var ok=absf(guard.alignment)<.00025 and guard.site.z< -1.6
    var shots=DisplayServer.get_name()!="headless"
    var mesh=unit.meshes[0].mesh
    var binary=FileAccess.open(args[0]+"/shield.bin",FileAccess.WRITE)
    binary.store_32(guard.shield_faces.size())
    binary.store_buffer(guard.shield_faces.to_byte_array())
    binary.store_32(mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX].size())
    binary.store_buffer(mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX].to_byte_array())
    for op in ["strike","miss"]:
        for sample in roundi(240*unit.clips[op].duration)+1:
            guard.act(op,sample/240.)
            var xf=guard.part.GearL.global_transform
            binary.store_buffer(PackedVector3Array([xf.basis.x,xf.basis.y,xf.basis.z,xf.origin]).to_byte_array())
    binary.close()
    var points=[]
    for mode in ["strike","miss"]:
        for i in range(roundi(unit.clips[mode].duration*60)+1):
            unit.pose(mode,i/60.)
            guard.act(mode,i/60.)
            var tooth=unit.edge()
            var nose=unit.marker("Head",Vector3(0.,.748,-1.09))
            var gap=tooth.z-guard.pierce(tooth)
            var muzzle=nose.z-guard.pierce(nose)
            points.append([mode,i,null if not is_finite(gap) else gap,null if not is_finite(muzzle) else muzzle])
            if absf(i/60.-moment)<.0001:
                if mode=="strike":ok=ok and absf(gap)<.001
                else:ok=ok and not is_finite(gap)
            if i>=15 and i<=21 and mode=="strike":print("QA ",mode," ",i," fang %.3f nose %.3f"%[gap,muzzle])
            if shots and i in [0,11,15,16,17,18,21,28,40,58]:
                field.look(Vector3(0.,.77,-1.35),2.82,286.,19.)
                for k in 3:await process_frame
                await RenderingServer.frame_post_draw
                ok=ok and root.get_texture().get_image().save_png(args[0]+"/%s-%02d.png"%[mode,i])==OK
                if i==17:
                    field.look(tooth,1.04,254.,8.)
                    for k in 3:await process_frame
                    await RenderingServer.frame_post_draw
                    ok=ok and root.get_texture().get_image().save_png(args[0]+"/%s-detail.png"%mode)==OK
    var out=FileAccess.open(args[0]+"/rays.json",FileAccess.WRITE)
    out.store_string(JSON.stringify(points))
    out.close()
    field.free()
    print("RESULT ","PASS" if ok else "FAIL"," impact")
    quit(0 if ok else 1)
