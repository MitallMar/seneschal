lib = u.EditorAssetLibrary
dest = "/Game/Anna/Figure/ABP_Anna_T"
src = "/Game/MetaHumans/Common/Body/ABP_Body_PostProcess"
mesh = body.get_skinned_asset()
assert (
    mesh.get_editor_property("post_process_anim_blueprint")
    == u.load_asset(src).generated_class()
)
assert not lib.does_asset_exist(dest)
bp = lib.duplicate_asset(src, dest)
assert bp.get_path_name() == dest + ".ABP_Anna_T"
assert u.AnnaLabLibrary.build_figure(bp, mesh)
u.BlueprintEditorLibrary.compile_blueprint(bp)
ed = u.BlueprintGraphEditor.get_graph_editor_by_name(bp, "AnimGraph")
assert not ed.list_nodes_with_errors()
print("FIGURE graph", [(n.get_name()) for n in ed.list_all_nodes()])
assert (
    len(
        [
            n
            for n in ed.list_all_nodes()
            if n.get_class().get_name() == "AnimGraphNode_ModifyBone"
        ]
    )
    >= 14
)
