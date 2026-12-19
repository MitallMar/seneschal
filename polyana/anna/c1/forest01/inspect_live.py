g=u.GameplayStatics
world=editor.get_game_world()
assert world and 'L_TerrainTest' in world.get_path_name()
pc=g.get_player_controller(world,0)
p=g.get_player_character(world,0)
actors=g.get_all_actors_with_tag(world,'AnnaW')
result=dict(world=world.get_path_name(),player=p.get_name(),loc=p.get_actor_location().to_tuple(),source=p.mesh.get_skinned_asset().get_name(),visible=p.mesh.is_visible(),mode=g.get_game_mode(world).get_class().get_name(),number=len(actors))
if actors:
    a,=actors
    parts={c.get_name():c for c in a.get_components_by_class(u.SkeletalMeshComponent)}
    body,face,coat=[parts[k] for k in ('Body','Face','TravelW')]
    def bones(c):
        return {k:[round(v,1) for v in c.get_socket_transform(k,u.RelativeTransformSpace.RTS_COMPONENT).translation.to_tuple()] for k in ['pelvis','head','hand_l','foot_l','foot_r']}
    hair,=[h for h in a.get_components_by_class(u.GroomComponent) if h.get_name()=='Hair']
    result.update(meshes=list(parts),driver=bones(p.mesh),anna=bones(body),pose=body.get_anim_instance().get_class().get_name(),
        leader=coat.leader_pose_component==body,coat=coat.get_material(0).get_name(),mask=body.get_material(0).get_name(),
        rig=body.get_post_process_instance().get_class().get_name(),face=face.get_post_process_instance().get_class().get_name(),
        form=body.get_post_process_instance().get_curve_value('AnnaFormW'),
        skin=face.get_material(0).get_texture_parameter_value('Basecolor Baked').get_name(),
        eye=face.get_material(3).get_texture_parameter_value('Iris Basecolor Baked').get_name(),
        hair=hair.get_editor_property('groom_asset').get_name(),lod=[c.get_predicted_lod_level() for c in [body,face,coat]])
result
