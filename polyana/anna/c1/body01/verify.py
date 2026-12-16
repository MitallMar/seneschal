print('current',editor.get_level_viewport_camera_info(),body.get_predicted_lod_level(),face.get_predicted_lod_level())
print('actors',[(a.get_actor_label(),a.get_actor_location().to_tuple()) for a in tools.get_all_level_actors()])
print('dirty',u.EditorLoadingAndSavingUtils.get_dirty_map_packages(),u.EditorLoadingAndSavingUtils.get_dirty_content_packages())
