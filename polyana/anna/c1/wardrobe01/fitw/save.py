"""Persist the fitted garment and preview scene only, never the temporary lab AnimBP."""
prefix='/Game/Wardrobe/'
items=['M_Sleeves','M_TravelWeave','OutfitW']
guard(Path('C:/Polyana/00/03_Codex/Anna_C1/UE59_FigureW/AnnaC1.uproject'),w/'Copy/AnnaC1.uproject','5.9','/Game/Wardrobe',[prefix+n for n in items])
suit,=[a for a in tools.get_all_level_actors() if a.get_actor_label()=='Travel']
coat=suit.get_component_by_class(u.SkeletalMeshComponent)
assert coat.get_skinned_asset().get_path_name()==prefix+'OutfitW.OutfitW'
assert coat.get_material(0).get_path_name()==prefix+'M_TravelWeave.M_TravelWeave'
assert not any("StudyCam" in list(map(str,a.tags)) for a in tools.get_all_level_actors())
assert all((w/n/'data.json').is_file() for n in ['CutW2','baked'])
body.set_material(0,u.load_asset(prefix+'M_Sleeves'))
coat.set_leader_pose_component(body,True,False)
for n in items:
    obj=u.load_asset(prefix+n)
    assert obj.get_path_name()==prefix+n+'.'+n
    assert u.EditorAssetLibrary.save_loaded_asset(obj,False)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert level.save_current_level()
print("FITW SAVED")
