assert [
    x.get_path_name() for x in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
] == ["/Game/Tests/L_Anna_C1"]
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
