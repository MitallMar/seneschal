for p in (body, face):
    mesh = p.get_skinned_asset()
    inst = p.get_post_process_instance()
    print(
        p,
        mesh,
        mesh.skeleton,
        inst,
        mesh.get_editor_property("post_process_anim_blueprint"),
        p.get_world_transform(),
    )
    print(
        "head", p.get_socket_transform("head", u.RelativeTransformSpace.RTS_COMPONENT)
    )
bp = u.load_asset("/Game/MetaHumans/Common/Body/ABP_Body_PostProcess")
ed = u.BlueprintGraphEditor.get_graph_editor_by_name(bp, "AnimGraph")
print([n.get_name() for n in ed.list_all_nodes()])
print([str(n) for n in ed.list_available_nodes([]) if "proportion" in str(n).lower()])
print(u.AnnaLabLibrary.sample_face(face), u.AnnaLabLibrary.sample_face(body))
print(actor.get_actor_location())
