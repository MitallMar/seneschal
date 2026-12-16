import json

for label in ["Belt", "Outfit", "OutfitB", "OutfitC"]:
    asset = u.load_asset("/Game/Wardrobe/" + label)
    dm = u.DynamicMesh()
    status = u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(
        asset,
        dm,
        u.GeometryScriptCopyMeshFromAssetOptions(),
        u.GeometryScriptMeshReadLOD(),
    )
    print(
        status,
        dm.get_vertex_count(),
        dm.get_triangle_count(),
        dm.get_vertex_position(0),
    )
    pts = [
        dm.get_vertex_position(i)[0].to_tuple()
        for i in range(dm.get_num_vertex_i_ds())
        if dm.is_valid_vertex_id(i)
    ]
    (w / (label + "UE.json")).write_text(json.dumps(pts))
