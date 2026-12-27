extends SceneTree
func _initialize():
    go.call_deferred()
func go():
    var args=OS.get_cmdline_user_args()
    var home=args[0]
    var folder=args[1]
    var file=FileAccess.open(folder.path_join("godot-morph.bin"),FileAccess.WRITE)
    for k in ["steel","steel_lod"]:
        var doc=GLTFDocument.new()
        var state=GLTFState.new()
        assert(doc.append_from_file(home.path_join(k+".glb"),state)==OK)
        var scene=doc.generate_scene(state,60,false,false)
        root.add_child(scene)
        var ob=scene.find_children("*","MeshInstance3D",true,false)[0]
        print("BR_MORPH ",k," ",ob.get_blend_shape_count()," ",ob.mesh.blend_shape_mode)
        var a=[]
        for i in ob.get_blend_shape_count():a.append(ob.mesh.get_blend_shape_name(i))
        print("BR_TARGETS ",a)
        for t in range(3):
            var weights=[[0.,0.,0.,0.,0.,0.,0.,0.],[.0,.6,.0,.0,.0,.0,.0,.0],[.4,.33,.2,.1,.15,.32,.05,.79]][t]
            for i in weights.size():ob.set_blend_shape_value(i,weights[i])
            await process_frame
            var mesh=ob.bake_mesh_from_current_blend_shape_mix()
            assert(mesh!=null)
            var v=mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array
            var bytes=v.to_byte_array()
            file.store_32(v.size())
            file.store_buffer(bytes)
        scene.free()
    file.close()
    print("BR_MORPH_OK")
    quit()
