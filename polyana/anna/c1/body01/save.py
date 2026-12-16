assert actor.get_actor_location().to_tuple()==(0,0,500)
assert sorted(a.get_actor_label() for a in tools.get_all_level_actors())==['AnnaStage','BP_MHC_Anna_C1_Full','PointLight','PointLight2','PointLight3']
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
print('BODYVIEW saved',u.EditorLoadingAndSavingUtils.get_dirty_map_packages())
