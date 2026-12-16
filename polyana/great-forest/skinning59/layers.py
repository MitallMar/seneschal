w = validate()
ds = u.get_editor_subsystem(u.DataLayerEditorSubsystem)
layers = {
    d.get_asset().get_name(): d for d in ds.get_all_data_layers() if d.get_asset()
}
dl = layers["DL_ForestStatic"]
src = ds.get_actors_from_data_layer(dl)
pairs = []
for a in g.get_all_actors_of_class(w, u.Actor):
    if a.get_actor_label() in ["GF_WindTrees", "GF_StaticTrees"]:
        for c in a.get_components_by_class(u.InstancedSkinnedMeshComponent):
            for x in c.get_editor_property("instance_data"):
                pairs.append(
                    [
                        a.get_actor_label(),
                        c.get_editor_property("skinned_asset").get_name(),
                        c.get_world_transform().export_text(),
                        x.export_text(),
                    ]
                )
(work / "pairs.json").write_text(json.dumps(pairs))
(work / "labels.json").write_text(json.dumps([a.get_actor_label() for a in src]))
[
    [
        [
            name,
            d.is_visible(),
            d.is_effective_visible(),
            str(d.get_initial_runtime_state()),
            d.get_editor_property("is_initially_loaded_in_editor"),
            len(ds.get_actors_from_data_layer(d)),
        ]
        for name, d in layers.items()
        if "Forest" in name
    ],
    pairs[:1],
    len(pairs),
]
