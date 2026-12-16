import math


def smooth(x):
    t = min(1, max(0, x))
    return t * t * (3 - 2 * t)


def delta(p, name):
    x, y, z = p.to_tuple()
    if name == "AnnaWaistE":
        k = (
            0.1
            * math.exp(-(((z - 105) / 10) ** 2))
            * smooth((25 - abs(x)) / 5)
            * smooth((128 - z) / 6)
        )
        return u.Vector(-x * k, 0, 0)
    k = smooth((134 - z) / 4)
    dy = (
        1.8
        * min(1, max(0, (y - 5) / 8))
        * math.exp(-(((z - 124.6) / 6.7) ** 2))
        * min(1, max(0, (18 - abs(x)) / 6))
    )
    return u.Vector(0, dy * k, 0)


def morph(mesh, name):
    lib = u.GeometryScript_AssetUtils
    before = set(map(str, mesh.get_all_morph_target_names()))
    assert name not in before
    dm, ok = lib.copy_mesh_from_skeletal_mesh(
        mesh,
        u.DynamicMesh(),
        u.GeometryScriptCopyMeshFromAssetOptions(),
        u.GeometryScriptMeshReadLOD(),
    )
    assert ok == u.GeometryScriptOutcomePins.SUCCESS
    deltas = []
    for i in range(dm.get_num_vertex_i_ds()):
        p, valid = dm.get_vertex_position(i)
        if not valid:
            continue
        if name != "AnnaBustE":
            old, shift = lookup[str(i)]
            assert (p - u.Vector(*old)).length() < 0.001
            v = u.Vector(*shift)
        else:
            v = delta(p, name)
        if v.length() > 0.001:
            _, ok = dm.set_vertex_position(i, p + v, True)
            assert ok
            deltas.append(v.length())
    print("shape", name, mesh, len(deltas), max(deltas))
    assert max(deltas) > (1.77 if name == "AnnaBustE" else 1.1)
    dm.recompute_normals(u.GeometryScriptCalculateNormalsOptions())
    opt = u.GeometryScriptCopyMorphTargetToAssetOptions()
    opt.set_editor_property("copy_normals", True)
    _, ok = lib.copy_morph_target_to_skeletal_mesh(
        dm, mesh, name, opt, u.GeometryScriptMeshWriteLOD()
    )
    assert ok == u.GeometryScriptOutcomePins.SUCCESS
    assert set(map(str, mesh.get_all_morph_target_names())) == before | {name}


import json

for part, mesh in [
    ("Coat", u.load_asset("/Game/Wardrobe/OutfitC")),
    ("Body", body.get_skinned_asset()),
]:
    if "Slimt8" not in map(str, mesh.get_all_morph_target_names()):
        lookup = json.loads((w / (part + "_t8.json")).read_text())
        morph(mesh, "AnnaBustE")
        morph(mesh, "Slimt8")
    for n in "T":
        lookup = json.loads((w / (part + "_a4" + n + ".json")).read_text())
        morph(mesh, "Curvea4" + n)
