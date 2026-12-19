extends SceneTree
# Run with: --audio-driver Dummy --headless --script res://verify_pack.gd -- res://path/to/RockFace03.tres
func _initialize():
    var args := OS.get_cmdline_user_args()
    if args.is_empty() or not args[0].begins_with("res://"):
        push_error("Provide a res://.../RockFace03.tres path")
        quit(1)
        return
    var m := load(args[0]) as StandardMaterial3D
    if not m or not m.normal_enabled or not m.ao_enabled or not m.uv1_triplanar or not m.uv1_world_triplanar or m.texture_filter!=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC:
        push_error("Missing material or channel flags")
        quit(1)
        return
    for pair in [[m.albedo_texture,"diff"],[m.roughness_texture,"rough"],[m.ao_texture,"ao"],[m.normal_texture,"nor_gl"]]:
        var tex: Texture2D = pair[0]
        if not tex or tex.resource_path != args[0].get_base_dir().path_join("rock_face_03_"+pair[1]+"_1k.jpg") or tex.get_size()!=Vector2(1024,1024):
            push_error("Wrong map: "+str(pair[1]))
            quit(1)
            return
        var config := ConfigFile.new()
        if config.load(tex.resource_path+".import") != OK or not config.get_value("params","mipmaps/generate",false):
            push_error("Enable mipmaps for "+tex.resource_path)
            quit(1)
            return
        print(tex.resource_path," ",tex.get_size())
    if args.size()>1:
        var gate:Node3D = load(args[1]).instantiate()
        var body:MeshInstance3D = gate.find_children("*","MeshInstance3D",true,false)[0]
        var bound := body.get_active_material(0)==m
        gate.free()
        if not bound:
            push_error("Material is not bound to the test mesh")
            quit(1)
            return
        print("EXTERNAL_OK")
    print("PACKAGE_OK")
    quit()
