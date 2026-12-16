check(["M_Probe"])
mat = at.create_asset("M_Probe", prefix[:-1], u.Material, u.MaterialFactoryNew())
assert mat.get_path_name() == prefix + "M_Probe.M_Probe"
lib = u.MaterialEditingLibrary
lib.set_material_usage(mat, u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
mat.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
sample = lib.create_material_expression(
    mat, u.MaterialExpressionConstant3Vector, -300, 0
)
sample.set_editor_property("constant", u.LinearColor(0, 0.12, 0, 1))
assert lib.connect_material_property(sample, "", u.MaterialProperty.MP_EMISSIVE_COLOR)
lib.recompile_material(mat)
assert save(mat, False)
