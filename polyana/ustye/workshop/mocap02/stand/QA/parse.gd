extends SceneTree
func _initialize():
    var scene=load("res://lab.tscn")
    var lab=scene.instantiate()
    assert(lab.has_method("update_pose"))
    assert(load("res://QA/drive.gd").can_instantiate())
    assert(load("res://QA/director.gd").can_instantiate())
    lab.free()
    print("RESULT PASS valid scene")
    quit()
