def load(p):
    x = u.load_asset(p)
    assert x and x.get_path_name() == p + "." + p.split("/")[-1], p
    return x


def verify12(g, bind):
    def get(x, k):
        return x.get_editor_property(k)

    old = load(prefix + "/AnnaFringe")
    for key in [
        "hair_groups_materials",
        "hair_groups_rendering",
        "hair_groups_interpolation",
        "hair_groups_physics",
        "hair_groups_lod",
    ]:
        assert [v.export_text() for v in get(old, key)] == [
            v.export_text() for v in get(g, key)
        ], key
    curves = [72032, 4094, 600, 3384, 2900]
    guides = [2305, 163, 48, 270, 116]
    groups = get(g, "hair_groups_info")
    rows = [[get(x, k) for k in ("num_curves", "num_guides")] for x in groups]
    print("CHIN groups", rows)
    assert rows == [list(x) for x in zip(curves, guides)]
    assert get(bind, "groom") == g and get(bind, "target_skeletal_mesh") == load(mp)
    info = [
        [
            get(x, k)
            for k in (
                "ren_root_count",
                "sim_root_count",
                "ren_lod_count",
                "sim_lod_count",
            )
        ]
        for x in get(bind, "group_infos")
    ]
    print("CHIN bind verified", info)
    assert info == [r + [8, 8] for r in rows]


prefix = "/Game/Anna/HairE"
mp = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/SKM_MHC_Anna_C1_Full_FaceMesh"
assert face.get_skinned_asset() == load(mp)
verify12(load(prefix + "/Anna12D"), load(prefix + "/Bind12D"))
get = u.MaterialEditingLibrary.get_material_instance_texture_parameter_value
for i, side in enumerate("LR"):
    eye = load("/Game/Anna/Eyes/MI_Anna_" + side)
    assert face.get_material(3 + i) == eye
    assert get(eye, "Iris Basecolor Baked") == load("/Game/Anna/Eyes/T_AnnaIris_11")
print(
    "SKIN",
    face.get_material(0),
    face.get_material(0).get_texture_parameter_value("Basecolor Baked"),
)
print("MORPH", len(face.get_skinned_asset().get_all_morph_target_names()))
assert face.get_material(0).get_texture_parameter_value("Basecolor Baked") == load(
    "/Game/Anna/F6/T_F6"
)
print("RIG verified")
