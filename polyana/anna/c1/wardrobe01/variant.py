item = bring("OutfitB", "fbx")
mat = load(prefix + "M_TravelPBR")
slots = item.materials
slot = slots[0]
slot.material_interface = mat
slots[0] = slot
item.materials = slots
assert save(item, False)
(suit,) = u.GameplayStatics.get_all_actors_with_tag(world, "Travel")
part = suit.get_component_by_class(u.SkeletalMeshComponent)
suit.modify()
part.modify()
part.set_skeletal_mesh_asset(item)
assert part.get_material(0) == mat
part.set_leader_pose_component(body, True, False)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
