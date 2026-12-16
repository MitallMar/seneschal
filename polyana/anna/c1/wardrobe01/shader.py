prefix = "/Game/Wardrobe/"
check(["M_TravelPBR"])
mat = at.create_asset("M_TravelPBR", prefix[:-1], u.Material, u.MaterialFactoryNew())
assert mat.get_path_name() == prefix + "M_TravelPBR.M_TravelPBR"
mat.set_editor_property("two_sided", True)
lib = u.MaterialEditingLibrary
lib.set_material_usage(mat, u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
for i, (ch, prop, tp) in enumerate(
    [
        ("", "BASE_COLOR", "COLOR"),
        ("_roughness", "ROUGHNESS", "MASKS"),
        ("_metallic", "METALLIC", "MASKS"),
        ("_normal", "NORMAL", "NORMAL"),
    ]
):
    sample = lib.create_material_expression(
        mat, u.MaterialExpressionTextureSample, -510, 330 * i
    )
    sample.texture = load(prefix + "T_Travel" + ch)
    sample.set_editor_property(
        "sampler_type", getattr(u.MaterialSamplerType, "SAMPLERTYPE_" + tp)
    )
    assert lib.connect_material_property(
        sample,
        "R" if tp == "MASKS" else "RGB",
        getattr(u.MaterialProperty, "MP_" + prop),
    )
lib.recompile_material(mat)
assert save(mat, False)
