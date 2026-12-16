import json

for key, mesh in [
    ("Body", body.get_skinned_asset()),
    ("Coat", u.load_asset("/Game/Wardrobe/OutfitC")),
]:
    dm, ok = u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(
        mesh,
        u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),
        u.GeometryScriptMeshReadLOD(),
    )
    assert ok == u.GeometryScriptOutcomePins.SUCCESS
    pts = {}
    for i in range(dm.get_num_vertex_i_ds()):
        p, valid = dm.get_vertex_position(i)
        if valid:
            pts[i] = p.to_tuple()
    (w / (key + ".json")).write_text(json.dumps(pts))
    print(key, len(pts))
