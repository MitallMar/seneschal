prefix = "/Game/Wardrobe/"
load = u.EditorAssetLibrary.load_asset
save = u.EditorAssetLibrary.save_loaded_asset
at = u.AssetToolsHelpers.get_asset_tools()


def check(names):
    print(
        guard(
            w.parent / "UE59_Chin01B/AnnaC1.uproject",
            w.parent / "UE59_Wardrobe01/AnnaC1.uproject",
            "5.9",
            prefix[:-1],
            [prefix + n for n in names],
        )
    )


def bring(name, suffix):
    check([name])
    assert not u.EditorAssetLibrary.does_asset_exist(prefix + name)
    t = u.AssetImportTask()
    t.filename = str(w / (name + "." + suffix))
    t.destination_path = prefix[:-1]
    t.destination_name = name
    t.automated = True
    t.save = False
    if suffix == "fbx":
        u.SystemLibrary.execute_console_command(
            world, "Interchange.FeatureFlags.Import.FBX 0"
        )
        options = u.FbxImportUI()
        for k, val in dict(
            automated_import_should_detect_type=False,
            mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH,
            import_as_skeletal=True,
            import_mesh=True,
            import_animations=False,
            import_materials=False,
            import_textures=False,
            create_physics_asset=False,
            skeleton=body.get_skinned_asset().skeleton,
        ).items():
            options.set_editor_property(k, val)
        options.skeletal_mesh_import_data.set_editor_property(
            "import_morph_targets", False
        )
        t.options = options
    at.import_asset_tasks([t])
    print("import", t.imported_object_paths)
    (obj,) = t.get_objects()
    assert obj.get_path_name() == prefix + name + "." + name
    if suffix == "fbx":
        print(obj.get_bounds(), obj.skeleton, body.get_skinned_asset().get_bounds())
        assert obj.skeleton == body.get_skinned_asset().skeleton
    assert save(obj, False)
    return obj
