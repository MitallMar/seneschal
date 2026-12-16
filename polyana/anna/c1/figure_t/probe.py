import json

mesh = body.get_skinned_asset()
print(
    "FIGURE source",
    mesh,
    mesh.get_editor_property("post_process_anim_blueprint"),
    mesh.get_editor_property("skeleton"),
)
print("FIGURE existing", list(mesh.get_all_morph_target_names())[:30])
util = u.GeometryScript_AssetUtils
sub = u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem)
count = sub.get_lod_count(mesh)
print("FIGURE LODs", count)
for lod in range(count):
    opt = u.GeometryScriptMeshReadLOD()
    opt.set_editor_property("lod_index", lod)
    dm, ok = util.copy_mesh_from_skeletal_mesh(
        mesh, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), opt
    )
    assert ok == u.GeometryScriptOutcomePins.SUCCESS
    pts = {}
    for i in range(dm.get_num_vertex_i_ds()):
        p, good = dm.get_vertex_position(i)
        if good:
            pts[i] = p.to_tuple()
    print("FIGURE lod", lod, len(pts), dm.get_num_vertex_i_ds())
    with (w / f"ref{lod}.json").open("x") as f:
        json.dump(pts, f)
