def install(path):
    bp = u.load_asset(path)
    assert bp.get_path_name().split(".")[0] == path
    ed = u.BlueprintGraphEditor.get_graph_editor_by_name(bp, "AnimGraph")
    (root,) = [
        n
        for n in ed.list_all_nodes()
        if n.get_class().get_name() == "AnimGraphNode_Root"
    ]
    pin = root.find_input_pin("Result")
    (prev,) = pin.list_connected_pins()
    if prev.get_owning_node().get_class().get_name() == "AnimGraphNode_AnnaProportions":
        return
    (opt,) = [
        str(n)
        for n in ed.list_available_nodes([])
        if "annaproportions" in str(n).lower().replace(" ", "")
    ]
    pos = root.get_node_pos()
    node = ed.create_node_from_name(opt, u.Vector2D(pos.x, pos.y), [])
    print("node", node, [str(p.get_pin_name()) for p in node.list_all_pins()])
    assert node.get_class().get_name() == "AnimGraphNode_AnnaProportions"
    root.set_node_pos(u.IntPoint(pos.x + 400, pos.y))
    assert pin.break_single_pin_link(prev)
    assert prev.try_create_connection(node.find_input_pin("SourcePose"))
    assert node.find_output_pin("Pose").try_create_connection(pin)
    u.BlueprintEditorLibrary.compile_blueprint(bp)
    assert not ed.list_nodes_with_errors()
    print("installed", path)


install("/Game/MetaHumans/Common/Body/ABP_Body_PostProcess")
