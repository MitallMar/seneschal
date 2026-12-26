extends SceneTree
func _initialize():
    call_deferred("test")

func test():
    var field=preload("res://field.gd").new()
    root.add_child(field)
    var guard=field.stand_in("radan")
    guard.rotation.y=PI
    for m in guard.find_children("*","MeshInstance3D",true,false):
        var bounds=AABB()
        var first=true
        for i in m.mesh.get_surface_count():
            for vert in m.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
                var pt=m.global_transform*vert
                if first: bounds=AABB(pt,Vector3.ZERO)
                else:bounds=bounds.expand(pt)
                first=false
        print("GUARD ",m.name," parent ",m.get_parent().name," ",m.global_position," ",bounds.position," ",bounds.end)
    field.free()
    print("RESULT PASS guard")
    quit()
