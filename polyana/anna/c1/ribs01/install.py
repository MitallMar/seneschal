"""Additional independent targets for the T body. In-memory only."""

import json

assert w.name == "Anna_Ribs01"
mesh = body.get_skinned_asset()
assert mesh == u.load_asset(
    "/Game/MetaHumans/MHC_Anna_C1_Full/Body/SKM_MHC_Anna_C1_Full_BodyMesh"
)
assert (
    mesh.get_editor_property("post_process_anim_blueprint")
    == u.load_asset("/Game/Anna/Figure/ABP_Anna_T").generated_class()
)
assert set(map(str, mesh.get_all_morph_target_names())) == {
    "Slimt8",
    "Curvea4T",
    "AnnaBustE",
}
util = u.GeometryScript_AssetUtils
for lod in range(4):
    for tag in "VW":
        read = u.GeometryScriptMeshReadLOD()
        read.set_editor_property("lod_index", lod)
        dm, ok = util.copy_mesh_from_skeletal_mesh(
            mesh, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), read
        )
        assert ok == u.GeometryScriptOutcomePins.SUCCESS
        data = json.loads((w / f"S{tag}{lod}.json").read_text())
        for key, (old, d) in data.items():
            i = int(key)
            p, valid = dm.get_vertex_position(i)
            assert valid and (p - u.Vector(*old)).length() < 0.0001
            _, ok = dm.set_vertex_position(i, p + u.Vector(*d), True)
            assert ok
        dm.recompute_normals(u.GeometryScriptCalculateNormalsOptions())
        opt = u.GeometryScriptCopyMorphTargetToAssetOptions()
        opt.set_editor_property("copy_normals", True)
        opt.set_editor_property("overwrite_existing_target", False)
        opt.set_editor_property("defer_mesh_post_edit_change", lod < 3 or tag != "W")
        write = u.GeometryScriptMeshWriteLOD()
        write.set_editor_property("lod_index", lod)
        _, ok = util.copy_morph_target_to_skeletal_mesh(
            dm, mesh, "AnnaForm" + tag, opt, write
        )
        assert ok == u.GeometryScriptOutcomePins.SUCCESS
        print("RIBS morph", tag, lod, len(data))
assert set(map(str, mesh.get_all_morph_target_names())) == {
    "Slimt8",
    "Curvea4T",
    "AnnaBustE",
    "AnnaFormV",
    "AnnaFormW",
}
print("RIBS INSTALLED")
