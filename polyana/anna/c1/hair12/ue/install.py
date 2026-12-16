def save(g,path):
 assert g.get_path_name()==path+'.'+path.split('/')[-1]
 assert u.EditorAssetLibrary.save_loaded_asset(g,False)
 print('G12 saved',g)
def get(x,k):return x.get_editor_property(k)
def task():
 guard(bp.rsplit('/',1)[0],[bp])
 old=load(prefix+'/AnnaFringe')
 dest=prefix+'/Anna12D'
 path=prefix+'/Bind12D'
 if not u.EditorAssetLibrary.does_asset_exist(dest):
  t=u.AssetImportTask()
  opt=u.GroomImportOptions()
  conv=u.GroomConversionSettings()
  conv.set_editor_property('rotation',u.Vector(0,0,0))
  conv.set_editor_property('scale',u.Vector(1,1,1))
  opt.set_editor_property('conversion_settings',conv)
  for k,v in dict(automated=True,save=False,filename=str(w/'Anna12D.abc'),destination_path=prefix,destination_name='Anna12D',options=opt,factory=u.HairStrandsFactory()).items():t.set_editor_property(k,v)
  u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
  g,=t.get_objects()
  assert g.get_path_name()==dest+'.Anna12D'
  for key in ['hair_groups_materials','hair_groups_rendering','hair_groups_interpolation','hair_groups_physics']:
   g.set_editor_property(key,list(get(old,key)))
   for i in range(24):yield
  save(g,dest)
 else:g=load(dest)
 for key in ['hair_groups_materials','hair_groups_rendering','hair_groups_interpolation','hair_groups_physics','hair_groups_lod']:
  eq=[v.export_text() for v in get(old,key)]==[v.export_text() for v in get(g,key)]
  print('G12 compare',key,eq)
  assert eq
 assert [get(x,'num_curves') for x in get(g,'hair_groups_info')]==[72032,4094,600,3384,2900]
 assert [get(x,'num_guides') for x in get(g,'hair_groups_info')]==[2305,163,48,270,116]
 if not u.EditorAssetLibrary.does_asset_exist(path):
  bind=u.GroomLibrary.create_new_groom_binding_asset_with_path(path,g,load(mp))
  for i in range(64):yield
  save(bind,path)
 else:bind=load(path)
 print('G12 binding',[x.export_text() for x in get(bind,'group_infos')])
 assert get(bind,'groom')==g and get(bind,'target_skeletal_mesh')==load(mp)
 verify12(g,bind)
 a=load(bp)
 sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
 lib=u.SubobjectDataBlueprintFunctionLibrary
 comps=[lib.get_object_for_blueprint(lib.get_data(hd),a) for hd in sub.k2_gather_subobject_data_for_blueprint(a)]
 hair,=[x for x in comps if x and x.get_name()=='Hair_GEN_VARIABLE']
 assert get(hair,'physics_asset')==load(prefix+'/PA_Hair')
 assert get(hair,'groom_asset')==old and get(hair,'binding_asset')==load(prefix+'/BindFringe')
 before=get(hair,'simulation_settings').export_text()
 a.modify()
 hair.modify()
 hair.set_editor_property('groom_asset',g)
 hair.set_binding_asset(bind)
 assert get(hair,'groom_asset')==g and get(hair,'binding_asset')==bind
 assert get(hair,'simulation_settings').export_text()==before
 assert u.BlueprintEditorLibrary.compile_blueprint(a)
 save(a,bp)
 yield
