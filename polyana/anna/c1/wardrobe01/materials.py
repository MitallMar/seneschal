tex = bring("T_Travel", "jpg")
check(["M_Travel", "Outfit", "Belt"])
mat = at.create_asset("M_Travel", prefix[:-1], u.Material, u.MaterialFactoryNew())
assert mat.get_path_name() == prefix + "M_Travel.M_Travel"
mat.set_editor_property("two_sided", True)
lib = u.MaterialEditingLibrary
lib.set_material_usage(mat, u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
sample = lib.create_material_expression(mat, u.MaterialExpressionTextureSample, -510, 0)
sample.texture = tex
assert lib.connect_material_property(sample, "RGB", u.MaterialProperty.MP_BASE_COLOR)
rough = lib.create_material_expression(mat, u.MaterialExpressionConstant, -320, 350)
rough.set_editor_property("r", 0.72)
assert lib.connect_material_property(rough, "", u.MaterialProperty.MP_ROUGHNESS)
lib.recompile_material(mat)
assert save(mat, False)
outfit = bring("Outfit", "fbx")
