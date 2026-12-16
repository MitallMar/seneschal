ds=u.get_editor_subsystem(u.DataLayerEditorSubsystem)
dl=next(x for x in ds.get_all_data_layers() if x.get_asset() and x.get_asset().get_name()=="DL_ForestStatic")
def before():
    w=validate()
    st=capture(w)
    check(st,False)
    assert not ds.get_actors_from_data_layer(dl)
    assert settings()[0]==0
    return [st, [cv(k) for k in ("r.ScreenPercentage","t.OverrideFPS","r.VSync","t.MaxFPS","r.DynamicRes.OperationMode","r.Nanite.MaxVisibleAssemblyParts")], dirty()]
before()
