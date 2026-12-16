mesh = body.get_skinned_asset()
bp = u.load_asset("/Game/Anna/Figure/ABP_Anna_T")
assert mesh.get_editor_property("post_process_anim_blueprint") == bp.generated_class()
sk = mesh.get_editor_property("skeleton")
lib = u.AnimationLibrary
keys = {"AnnaBustE", "Slimt8", "Curvea4T"}
assert set(map(str, mesh.get_all_morph_target_names())) == keys
assert all(lib.get_curve_meta_data_morph_target(sk, k) for k in keys)
ed = u.BlueprintGraphEditor.get_graph_editor_by_name(bp, "AnimGraph")
assert not ed.list_nodes_with_errors()
assert not any(
    "AnnaProportions" in n.get_class().get_name() for n in ed.list_all_nodes()
)
if w.name == "target":
    assert not hasattr(u, "AnnaLabLibrary")
print("FIGURE saved check OK", bp, mesh)
