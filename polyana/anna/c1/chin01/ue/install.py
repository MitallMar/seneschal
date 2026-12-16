def task():
    yield from range(15)
    mesh = load(mp)
    abp = load(mp.rsplit("/", 1)[0] + "/ABP_Anna_Trait")
    sk = load("/Game/MetaHumans/Common/Face/Face_Archetype_Skeleton")
    assert mesh.get_editor_property("skeleton") == sk
    assert mesh.get_editor_property("post_process_anim_blueprint") == abp.generated_class()
    chin = "AnnaChin01B"
    lib = u.AnimationLibrary
    orig = set(json.loads((base / "cache/amber/original_morphs.json").read_text())) | {"AnnaElf"}
    assert set(map(str, mesh.get_all_morph_target_names())) == orig
    assert lib.get_curve_meta_data_morph_target(sk, "AnnaElf")
    assert not lib.get_curve_meta_data_morph_target(sk, chin)
    editor = u.BlueprintGraphEditor.get_graph_editor_by_name(abp, "AnimGraph")
    (node,) = [
        n
        for n in editor.list_all_nodes()
        if n.get_class().get_name() == "AnimGraphNode_ModifyCurve"
    ]
    val = node.get_editor_property("node")
    assert (
        val.alpha == 1
        and "ApplyMode=Blend" in val.export_text()
        and val.curve_map["AnnaElf"] == 1
        and len(val.curve_map) == 1
    )
    assert (
        node.find_output_pin("Pose")
        .list_connected_pins()[0]
        .get_owning_node()
        .get_class()
        .get_name()
        == "AnimGraphNode_Root"
    )
    for path in [
        "/Game/Tests/A_Anna_Amber",
        "/Game/Tests/A_Anna_Smooth",
        "/Game/Tests/A_Anna_Gaze",
        "/Game/Anna/Lips/Gaze_Anim",
    ]:
        curves = set(
            map(str, lib.get_animation_curve_names(load(path), u.RawCurveTrackTypes.RCT_FLOAT))
        )
        assert curves.isdisjoint([chin, "AnnaElf"])
    util = u.GeometryScript_AssetUtils
    for lod in range(8):
        read = u.GeometryScriptMeshReadLOD()
        read.set_editor_property("lod_index", lod)
        dm, res = util.copy_mesh_from_skeletal_mesh(
            mesh, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), read
        )
        assert res == u.GeometryScriptOutcomePins.SUCCESS
        ref = json.loads((base / f"cache/honey/verts{lod}.json").read_text())
        data = json.loads((w / f"chin{lod}.json").read_text())
        assert dm.get_vertex_count() == len(ref)
        for i, xyz in enumerate(ref):
            pos, ok = dm.get_vertex_position(i)
            assert ok and max(abs(x - y) for x, y in zip(pos.to_tuple(), xyz)) < 0.0001
            if str(i) in data:
                _, ok = dm.set_vertex_position(i, pos + u.Vector(*data[str(i)]), True)
                assert ok
        dm.recompute_normals(u.GeometryScriptCalculateNormalsOptions())
        opt = u.GeometryScriptCopyMorphTargetToAssetOptions()
        opt.set_editor_property("copy_normals", True)
        opt.set_editor_property("overwrite_existing_target", False)
        opt.set_editor_property("defer_mesh_post_edit_change", lod < 7)
        write = u.GeometryScriptMeshWriteLOD()
        write.set_editor_property("lod_index", lod)
        _, res = util.copy_morph_target_to_skeletal_mesh(dm, mesh, chin, opt, write)
        print("CHIN morph", lod, len(data), res)
        assert res == u.GeometryScriptOutcomePins.SUCCESS
    yield from range(25)
    assert set(map(str, mesh.get_all_morph_target_names())) == orig | {chin}
    if not lib.get_curve_meta_data_morph_target(sk, chin):
        sk.modify()
        lib.add_curve_meta_data(sk, chin, False)
        lib.set_curve_meta_data_morph_target(sk, chin, True)
    assert lib.get_curve_meta_data_morph_target(sk, chin)
    abp.modify()
    node.modify()
    val.set_editor_property("curve_map", {"AnnaElf": 1.0, chin: 1.0})
    node.set_editor_property("node", val)
    u.BlueprintEditorLibrary.compile_blueprint(abp)
    assert not editor.list_nodes_with_errors()
    print("CHIN post", node.get_editor_property("node").export_text())
    assert mesh.get_editor_property("post_process_anim_blueprint") == abp.generated_class()
    for asset in (sk, abp, mesh):
        assert u.EditorAssetLibrary.save_loaded_asset(asset, False)
    yield from range(20)
