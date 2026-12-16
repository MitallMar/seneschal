editor()
guard(["M_Suit"])
assert not u.EditorAssetLibrary.does_asset_exist(base + "/M_Suit")
m = u.EditorAssetLibrary.duplicate_asset(
    "/Engine/BasicShapes/BasicShapeMaterial", base + "/M_Suit"
)
assert m.get_path_name() == base + "/M_Suit.M_Suit"
m.set_editor_property("used_with_skeletal_mesh", True)
u.MaterialEditingLibrary.recompile_material(m)
assert u.EditorAssetLibrary.save_loaded_asset(m, False)
[m.get_editor_property("used_with_skeletal_mesh"), dirty()]
