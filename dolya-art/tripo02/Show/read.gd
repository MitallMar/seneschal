extends SceneTree
func _initialize():
    var doc=GLTFDocument.new()
    var state=GLTFState.new()
    var result=doc.append_from_file(OS.get_cmdline_user_args()[0],state)
    print("READ ",result)
    if result==OK:
        var scene=doc.generate_scene(state)
        var objs=scene.find_children("*","MeshInstance3D",true,false)
        for o in objs:
            print("NODE ",o.name," ",o.get_aabb()," ",o.mesh.get_surface_count()," ",o.mesh.surface_get_array_len(0))
        scene.free()
    quit()
