load = u.EditorAssetLibrary.load_asset
level = u.get_editor_subsystem(u.LevelEditorSubsystem)
assert not any(a.get_actor_label() == "Travel" for a in tools.get_all_level_actors())
outfit = load("/Game/Wardrobe/Outfit")
assert outfit.skeleton == body.get_skinned_asset().skeleton
suit = tools.spawn_actor_from_object(outfit, actor.get_actor_location())
suit.set_actor_label("Travel")
suit.tags = ["Travel"]
part = suit.get_component_by_class(u.SkeletalMeshComponent)
print(part, part.get_world_transform(), part.get_material(0))
part.set_leader_pose_component(body, True, False)
for name, p, power in [
    ("PointLight", (-125, 158, 708), 4.6),
    ("PointLight2", (135, 130, 570), 3.7),
    ("PointLight3", (55, -183, 672), 5.2),
]:
    (obj,) = [a for a in tools.get_all_level_actors() if a.get_actor_label() == name]
    obj.set_actor_location(u.Vector(*p), False, False)
    l = obj.get_component_by_class(u.PointLightComponent)
    l.set_intensity(power)
    l.set_source_radius(22.0)
(sync,) = [
    x
    for x in actor.get_components_by_class(u.ActorComponent)
    if x.get_class().get_name() == "LODSyncComponent"
]
sync.set_editor_property("forced_lod", 0)
editor.set_level_viewport_camera_info(
    u.Vector(-115, 368, 603),
    u.MathLibrary.find_look_at_rotation(u.Vector(-115, 368, 603), u.Vector(0, 0, 586)),
)
tools.set_selected_level_actors([])
print(
    "dirty",
    u.EditorLoadingAndSavingUtils.get_dirty_map_packages(),
    u.EditorLoadingAndSavingUtils.get_dirty_content_packages(),
)
