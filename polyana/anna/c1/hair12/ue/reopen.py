def task():
    g=load(prefix+'/Anna12D')
    bind=load(prefix+'/Bind12D')
    verify12(g,bind)
    a=load(bp)
    sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
    lib=u.SubobjectDataBlueprintFunctionLibrary
    comps=[lib.get_object_for_blueprint(lib.get_data(hd),a) for hd in sub.k2_gather_subobject_data_for_blueprint(a)]
    hair,=[x for x in comps if x and x.get_name()=='Hair_GEN_VARIABLE']
    assert hair.get_editor_property('groom_asset')==g
    assert hair.get_editor_property('binding_asset')==bind
    assert hair.get_editor_property('physics_asset')==load(prefix+'/PA_Hair')
    print('G12 saved blueprint',hair.get_editor_property('simulation_settings').export_text())
    yield
