game = editor.get_game_world()
(suit,) = u.GameplayStatics.get_all_actors_with_tag(game, "Travel")
coat = suit.get_component_by_class(u.SkeletalMeshComponent)
print(
    "PREVIEW",
    coat.leader_pose_component,
    coat.leader_pose_component.get_material(0),
    coat.leader_pose_component.get_position(),
)
u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play()
