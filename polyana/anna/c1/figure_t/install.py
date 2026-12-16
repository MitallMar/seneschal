"""Only in the stage, after probe.py, graph.py and the external projection."""

import json

assert w.name == "Anna_T01"
bp = u.load_asset("/Game/Anna/Figure/ABP_Anna_T")
mesh = body.get_skinned_asset()
sk = mesh.get_editor_property("skeleton")
assert sk == u.load_asset(
    "/Game/MetaHumans/Common/Female/Medium/NormalWeight/Body/metahuman_base_skel"
)
assert mesh == u.load_asset(
    "/Game/MetaHumans/MHC_Anna_C1_Full/Body/SKM_MHC_Anna_C1_Full_BodyMesh"
)
assert not list(mesh.get_all_morph_target_names())
util = u.GeometryScript_AssetUtils
lib = u.AnimationLibrary
keys = ["AnnaBustE", "Slimt8", "Curvea4T"]
for name in keys:
    assert not lib.get_curve_meta_data_morph_target(sk, name)
for lod in range(4):
    data = json.loads((w / f"morph{lod}.json").read_text())
    ref = json.loads((w / f"ref{lod}.json").read_text())
    for name in keys:
        read = u.GeometryScriptMeshReadLOD()
        read.set_editor_property("lod_index", lod)
        dm, ok = util.copy_mesh_from_skeletal_mesh(
            mesh, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), read
        )
        assert (
            ok == u.GeometryScriptOutcomePins.SUCCESS
            and dm.get_vertex_count() == len(ref)
        )
        for key, d in data[name].items():
            i = int(key)
            p, valid = dm.get_vertex_position(i)
            assert valid and (p - u.Vector(*ref[key])).length() < 0.0001
            _, ok = dm.set_vertex_position(i, p + u.Vector(*d), True)
            assert ok
        dm.recompute_normals(u.GeometryScriptCalculateNormalsOptions())
        opt = u.GeometryScriptCopyMorphTargetToAssetOptions()
        opt.set_editor_property("copy_normals", True)
        opt.set_editor_property("overwrite_existing_target", False)
        opt.set_editor_property(
            "defer_mesh_post_edit_change", lod < 3 or name != keys[-1]
        )
        wr = u.GeometryScriptMeshWriteLOD()
        wr.set_editor_property("lod_index", lod)
        _, ok = util.copy_morph_target_to_skeletal_mesh(dm, mesh, name, opt, wr)
        assert ok == u.GeometryScriptOutcomePins.SUCCESS
        print("FIGURE morph", name, lod, len(data[name]))
assert set(map(str, mesh.get_all_morph_target_names())) == set(keys)
for name in keys:
    if not lib.get_curve_meta_data_morph_target(sk, name):
        sk.modify()
        lib.add_curve_meta_data(sk, name, False)
        lib.set_curve_meta_data_morph_target(sk, name, True)
    assert lib.get_curve_meta_data_morph_target(sk, name)
bp.modify()
u.BlueprintEditorLibrary.compile_blueprint(bp)
assert not u.BlueprintGraphEditor.get_graph_editor_by_name(
    bp, "AnimGraph"
).list_nodes_with_errors()
mesh.modify()
mesh.set_editor_property("post_process_anim_blueprint", bp.generated_class())
assert mesh.get_editor_property("post_process_anim_blueprint") == bp.generated_class()
print("FIGURE assigned", mesh, bp)
