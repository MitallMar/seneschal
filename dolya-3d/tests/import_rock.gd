extends SceneTree

func _initialize():
	var source=load("res://buttress.glb").instantiate()
	var node:MeshInstance3D=source.find_children("*","MeshInstance3D")[0]
	var mesh:=node.mesh
	var colors:PackedColorArray=mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR]
	var low:=1.0
	for c in colors: low=minf(low,c.r)
	var box:=mesh.get_aabb()
	print("Mesh ",box," AO ",low," material ",mesh.surface_get_material(0).resource_path)
	var ok:=node.transform.is_equal_approx(Transform3D.IDENTITY) and low<.45
	ok=ok and box.size.distance_to(Vector3(9.228,9.484,5.172))<.01 and abs(box.position.y+.78)<.01
	ok=ok and mesh.surface_get_material(0)==load("res://slate.tres")
	source.free()
	quit(0 if ok else 1)
