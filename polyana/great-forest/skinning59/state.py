w = validate()
sub = u.get_editor_subsystem(u.MoviePipelineQueueSubsystem)
assert not sub.is_rendering() and len(sub.get_queue().get_jobs()) == 0
ds = u.get_editor_subsystem(u.DataLayerEditorSubsystem)
dl = next(
    d
    for d in ds.get_all_data_layers()
    if d.get_asset() and d.get_asset().get_name() == "DL_ForestStatic"
)
assert dl.get_initial_runtime_state() == u.DataLayerRuntimeState.UNLOADED


def state():
    s = capture(w)
    check(s, False)
    return [
        len(ds.get_actors_from_data_layer(dl)),
        dl.is_visible(),
        len(g.get_all_actors_of_class(w, u.SkeletalMeshActor)),
        s,
        dirty(),
        cv("r.Nanite.MaxVisibleAssemblyParts"),
    ]


state()
