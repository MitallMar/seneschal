"""Persist the candidate in the trial copy. V and W are mutually exclusive."""

assert w.name == "Anna_Ribs01"
mesh = body.get_skinned_asset()
bp = u.load_asset("/Game/Anna/Figure/ABP_Anna_T")
sk = mesh.get_editor_property("skeleton")
assert mesh.get_editor_property("post_process_anim_blueprint") == bp.generated_class()
names = {"AnnaBustE", "Slimt8", "Curvea4T"}
forms = {"AnnaFormV", "AnnaFormW"}
assert set(map(str, mesh.get_all_morph_target_names())) == names | forms
assert sk == u.load_asset(
    "/Game/MetaHumans/Common/Female/Medium/NormalWeight/Body/metahuman_base_skel"
)
lib = u.AnimationLibrary
for k in sorted(forms):
    if not lib.get_curve_meta_data_morph_target(sk, k):
        sk.modify()
        lib.add_curve_meta_data(sk, k, False)
        lib.set_curve_meta_data_morph_target(sk, k, True)
    assert lib.get_curve_meta_data_morph_target(sk, k)
ed = u.BlueprintGraphEditor.get_graph_editor_by_name(bp, "AnimGraph")
(node,) = [
    n
    for n in ed.list_all_nodes()
    if n.get_class().get_name() == "AnimGraphNode_ModifyCurve"
    and set(map(str, n.get_editor_property("node").curve_map)) == names
]
bp.modify()
node.modify()
op = node.get_editor_property("node")
assert op.alpha == 1 and "ApplyMode=Blend" in op.export_text()
op.set_editor_property(
    "curve_map", {k: float(k != "AnnaFormV") for k in sorted(names | forms)}
)
node.set_editor_property("node", op)
u.BlueprintEditorLibrary.compile_blueprint(bp)
assert not ed.list_nodes_with_errors()
print("RIBS READY", node.get_editor_property("node").export_text())
