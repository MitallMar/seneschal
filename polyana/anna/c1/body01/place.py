level=u.get_editor_subsystem(u.LevelEditorSubsystem)
key=level.get_active_viewport_config_key()
print('viewport',key,editor.get_level_viewport_camera_info(),level.get_viewport_config_keys())
level.editor_set_game_view(True,key)

level.set_level_viewport_fov(56.,key)
for part in (body,face):part.set_update_animation_in_editor(True)
assert not any(x.get_actor_label()=='AnnaStage' for x in tools.get_all_level_actors())
mesh=u.load_asset('/Engine/BasicShapes/Cylinder')
floor=tools.spawn_actor_from_object(mesh,u.Vector(0,0,497.8))
floor.set_actor_label('AnnaStage')
floor.set_actor_scale3d(u.Vector(2.6,2.6,.04))
for name,p,power in [('PointLight',(-125,158,708),3.9),('PointLight2',(150,119,585),2.3),('PointLight3',(55,-183,672),4.8)]:
    obj,=[a for a in tools.get_all_level_actors() if a.get_actor_label()==name]
    obj.set_actor_location(u.Vector(*p),False,False)
    l=obj.get_component_by_class(u.PointLightComponent)
    l.set_intensity(power)
    l.set_source_radius(22.)
tools.set_selected_level_actors([actor])
editor.set_level_viewport_camera_info(u.Vector(-115,368,603),u.MathLibrary.find_look_at_rotation(u.Vector(-115,368,603),u.Vector(0,0,586)))
level.editor_invalidate_viewports()
print('done',editor.get_level_viewport_camera_info(),level.get_level_viewport_fov(key))
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sync,=[x for x in actor.get_components_by_class(u.ActorComponent) if x.get_class().get_name()=='LODSyncComponent']
print('view now',editor.get_level_viewport_camera_info())
sync.set_editor_property('forced_lod',0)
floor,=[x for x in tools.get_all_level_actors() if x.get_actor_label()=='AnnaStage']
floor.set_actor_scale3d(u.Vector(1.7,1.7,.04))
for name,p,power in [('PointLight',(-125,158,708),4.6),('PointLight2',(135,130,570),3.7),('PointLight3',(55,-183,672),5.2)]:
    obj,=[a for a in tools.get_all_level_actors() if a.get_actor_label()==name]
    obj.set_actor_location(u.Vector(*p),False,False)
    l=obj.get_component_by_class(u.PointLightComponent)
    l.set_intensity(power)
    l.set_source_radius(22.)
tools.set_selected_level_actors([actor])
level.editor_invalidate_viewports()
print('ready',sync.forced_lod,level.get_level_viewport_fov(level.get_active_viewport_config_key()))
