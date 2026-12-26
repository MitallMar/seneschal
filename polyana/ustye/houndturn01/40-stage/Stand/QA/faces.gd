extends SceneTree
func _initialize():call_deferred("test")
func test():
    var h=load("res://hound.gd")
    var dog=h.new();root.add_child(dog);dog.setup("M","",h.data())
    var file=FileAccess.open(OS.get_cmdline_user_args()[0]+"/indices.bin",FileAccess.WRITE)
    var offset=0
    var faces=0
    for m in dog.meshes:
        if m.skin==null:continue
        for i in m.mesh.get_surface_count():
            var a=m.mesh.surface_get_arrays(i)
            var indices=a[Mesh.ARRAY_INDEX]
            for j in indices.size():indices[j]+=offset
            file.store_buffer(indices.to_byte_array())
            offset+=a[Mesh.ARRAY_VERTEX].size()
            faces+=int(indices.size()/3.)
    file.close()
    dog.free()
    var ok=faces==26792
    print("RESULT ","PASS" if ok else "FAIL"," vertices=",offset," triangles=",faces)
    quit(0 if ok else 1)
