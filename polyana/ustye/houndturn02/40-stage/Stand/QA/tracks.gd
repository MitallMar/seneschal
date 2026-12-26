extends SceneTree
const Actor=preload("res://hound.gd")
func _initialize():call_deferred("test")
func audit(control,trial):
    var differences={}
    var tracks=0
    var keys=0
    assert(control.player.get_animation_list()==trial.player.get_animation_list())
    assert(control.triangles==26792 and control.triangles==trial.triangles)
    for k in control.clips:
        var a=control.player.get_animation(k)
        var b=trial.player.get_animation(k)
        assert(a.length==b.length and a.get_track_count()==96 and b.get_track_count()==96)
        for i in a.get_track_count():
            assert(a.track_get_path(i)==b.track_get_path(i) and a.track_get_type(i)==b.track_get_type(i))
            var name_bone=String(a.track_get_path(i)).get_slice(":",1)
            var n=a.track_get_key_count(i)
            assert(n==b.track_get_key_count(i) and n==control.clips[k].root.size())
            tracks+=1
            for j in n:
                keys+=1
                assert(a.track_get_key_time(i,j)==b.track_get_key_time(i,j))
                assert(absf(a.track_get_key_time(i,j)-j/60.)<.000003)
                if a.track_get_key_value(i,j)!=b.track_get_key_value(i,j):
                    assert(k.begins_with("leap") and a.track_get_type(i)==Animation.TYPE_ROTATION_3D)
                    assert(name_bone in ["ArmL","ArmR","RadiusL","RadiusR","CarpusL","CarpusR","PawFL","PawFR"])
                    var id=k+'_'+name_bone
                    if not differences.has(id):differences[id]=[]
                    differences[id].append(j)
    assert(differences.size()==48 and control.clips.size()==33)
    print("QA imported ",tracks," tracks ",keys," keys with edits in ",differences.size()," tracks")
    return {"tracks":tracks,"keys":keys,"differences":differences}

func test():
    var args=OS.get_cmdline_user_args()
    var control=Actor.new()
    var trial=Actor.new()
    var book=Actor.data()
    root.add_child(control)
    root.add_child(trial)
    control.setup("Original","",book)
    trial.setup(args[1] if args.size()>1 else "Hound","",book)
    var checks=audit(control,trial)
    var f=FileAccess.open(args[0]+"/audit.json",FileAccess.WRITE)
    f.store_string(JSON.stringify(checks,"  "))
    f.close()
    for model in [control,trial]:
        var mesh=model.meshes[0].mesh
        assert(model.meshes.size()==1 and mesh.get_surface_count()==1)
        var face_file=FileAccess.open(args[0]+"/"+model.level+".bin",FileAccess.WRITE)
        face_file.store_buffer(mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX].to_byte_array())
        face_file.close()
    control.free()
    trial.free()
    print("RESULT ","PASS" if checks and checks.keys().size()==3 else "FAIL"," 33 clips, 48 changed tracks")
    quit()
