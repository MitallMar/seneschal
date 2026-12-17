"""Persist only the three figure packages in the stage."""

assert w.name == "Anna_Ribs01" and hasattr(u, "AnnaLabLibrary")
mesh = body.get_skinned_asset()
bp = u.load_asset("/Game/Anna/Figure/ABP_Anna_T")
sk = mesh.get_editor_property("skeleton")
assert mesh.get_editor_property("post_process_anim_blueprint") == bp.generated_class()
assert set(map(str, mesh.get_all_morph_target_names())) == {
    "AnnaBustE",
    "Slimt8",
    "Curvea4T",
    "AnnaFormV",
    "AnnaFormW",
}
expected = [
    "/Game/MetaHumans/Common/Female/Medium/NormalWeight/Body/metahuman_base_skel",
    "/Game/Anna/Figure/ABP_Anna_T",
    "/Game/MetaHumans/MHC_Anna_C1_Full/Body/SKM_MHC_Anna_C1_Full_BodyMesh",
]
for asset, name in zip((sk, bp, mesh), expected):
    assert asset.get_path_name().split(".")[0] == name
    assert u.EditorAssetLibrary.save_loaded_asset(asset, False)
    print("FIGURE saved", name)
