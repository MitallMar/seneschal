extends "res://studio.gd"
# Reuse the workshop lights and actual Godot framing, with the combat parent scale.
func run():
    dst=OS.get_cmdline_user_args()[0]
    var specs=JSON.parse_string(FileAccess.get_file_as_string("res://models.json"))
    var jobs=JSON.parse_string(FileAccess.get_file_as_string(dst.path_join(OS.get_cmdline_user_args()[1])))
    build_stage()
    var actual={}
    for spec in specs:
        bind_model(spec)
        actor.scale=Vector3.ONE*float(spec.scale)
        lit=""
        for job in jobs[spec.id]:
            await frame(job,spec)
            var a=camera.global_transform
            actual[job.filename]=[a.origin.x,a.origin.y,a.origin.z,a.basis.x.x,a.basis.x.y,a.basis.x.z,a.basis.y.x,a.basis.y.y,a.basis.y.z,a.basis.z.x,a.basis.z.y,a.basis.z.z,camera.size]
        actor.free()
    var f=FileAccess.open(dst.path_join(OS.get_cmdline_user_args()[1]+".cameras"),FileAccess.WRITE)
    f.store_string(JSON.stringify(actual,"",false,true))
    f.close()
    print("FIELD OK ",seen)
    quit()
