prefix = "/Game/Wardrobe/"
lib = u.MaterialEditingLibrary


def build(name, green):
    check([name])
    mat = at.create_asset(name, prefix[:-1], u.Material, u.MaterialFactoryNew())
    assert mat.get_path_name() == prefix + name + "." + name
    lib.set_material_usage(mat, u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    mat.set_editor_property("blend_mode", u.BlendMode.BLEND_MASKED)

    def node(cls, x, y):
        return lib.create_material_expression(
            mat, getattr(u, "MaterialExpression" + cls), x, y
        )

    def link(src, pin, dst, inp):
        assert lib.connect_material_expressions(src, pin, dst, inp)

    def output(src, pin, key):
        assert lib.connect_material_property(
            src, pin, getattr(u.MaterialProperty, "MP_" + key)
        )

    position = node("PreSkinnedPosition", -1220, 610)
    interp = node("VertexInterpolator", -920, 610)
    link(position, "", interp, "")
    mask = node("Custom", -620, 610)
    inp = u.CustomInput()
    inp.set_editor_property("input_name", "P")
    mask.set_editor_property("inputs", [inp])
    mask.set_editor_property("output_type", u.CustomMaterialOutputType.CMOT_FLOAT1)
    mask.set_editor_property(
        "code", "return (abs(P.x)>40.0 || (P.z>134.0 && abs(P.x)<9.0)) ? 1.0 : 0.0;"
    )
    link(interp, "", mask, "P")
    output(mask, "", "OPACITY_MASK")
    if green:
        mat.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
        col = node("Constant3Vector", -410, 0)
        col.set_editor_property("constant", u.LinearColor(0, 0.12, 0, 1))
        output(col, "", "EMISSIVE_COLOR")
    else:
        for i, (ch, tp, prop, pin) in enumerate(
            [
                ("BC", "COLOR", "BASE_COLOR", "RGB"),
                ("SRMF", "MASKS", "ROUGHNESS", "G"),
                ("N", "NORMAL", "NORMAL", "RGB"),
            ]
        ):
            sample = node("TextureSample", -460, -680 + 340 * i)
            sample.texture = load(
                "/Game/MetaHumans/MHC_Anna_C1_Full/Body/Baked/T_Body_" + ch
            )
            sample.set_editor_property(
                "sampler_type", getattr(u.MaterialSamplerType, "SAMPLERTYPE_" + tp)
            )
            output(sample, pin, prop)
    lib.recompile_material(mat)
    assert save(mat, False)


build("M_ProbeCut", True)
build("M_Sleeves", False)
