extends SceneTree
func _initialize():
    call_deferred("inspect")

func inspect():
    for path in ["actors/hound", "actors/radan", "geology/G01", "geology/G02", "geology/G03", "geology/G05", "geology/G06"]:
        var node = load("res://"+path+".glb").instantiate()
        root.add_child(node)
        var first = true
        var bounds = AABB()
        var parts = []
        for m in node.find_children("*","MeshInstance3D",true,false):
            var box:AABB=m.global_transform*m.get_aabb()
            if first: bounds=box
            else: bounds=bounds.merge(box)
            first=false
            parts.append(m.name)
        print("QA ",path," ",bounds," ",parts if path.begins_with("actors") else parts.size())
        node.free()
    var info = {}
    for type in ["RenderingServer","RenderingDevice","Skeleton3D","MeshInstance3D"]:
        info[type]=[]
        for item in ClassDB.class_get_method_list(type,true):
            if "timestamp" in item.name or "measure" in item.name or "bake" in item.name or "force_update" in item.name or "rendering_info" in item.name:info[type].append(item.name)
    print("QA ",info)
    print("RESULT PASS inventory")
    quit()
