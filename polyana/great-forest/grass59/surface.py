path = "/Game/Lab/Ground"
check("/Game/Lab", [path])
assert not lib.does_asset_exist(path)
z = json.loads((work / "z.json").read_text())
n = len(z)
buf = u.GeometryScriptSimpleMeshBuffers()
buf.vertices = [
    u.Vector(j * 35 - 4200, i * 35 - 4200, v)
    for i, row in enumerate(z)
    for j, v in enumerate(row)
]
buf.uv0 = [u.Vector2D(j / 10, i / 10) for i in range(n) for j in range(n)]
buf.triangles = [
    t
    for i in range(n - 1)
    for j in range(n - 1)
    for k in [i * n + j]
    for t in (u.IntVector(k, k + n, k + 1), u.IntVector(k + 1, k + n, k + n + 1))
]
dyn = u.DynamicMesh()
dyn.append_buffers_to_mesh(buf)
dyn.set_per_vertex_normals()
ground, result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
    dyn, path, u.GeometryScriptCreateNewStaticMeshAssetOptions()
)
assert ground.get_path_name().split(".")[0] == path
assert lib.save_loaded_asset(ground, False)
