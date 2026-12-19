"""Editor-only wardrobe preview for the standalone Anna W scene. No asset writes."""
import unreal as u
from pathlib import Path

def install_preview():
    root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if root.name!="UE59_FitW" or not u.SystemLibrary.get_engine_version().startswith("5.9."):
        return
    editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
    attached={}
    def tick(dt):
        world=editor.get_game_world() or editor.get_editor_world()
        if not world or world.get_name() not in ("L_Anna_C1","UEDPIE_0_L_Anna_C1"):
            attached.clear()
            return
        if attached.get("world")!=world or not u.SystemLibrary.is_valid(attached.get("coat")):
            suits=u.GameplayStatics.get_all_actors_with_tag(world,"Travel")
            if len(suits)!=1:return
            actors=[a for a in u.GameplayStatics.get_all_actors_of_class(world,u.Actor) if "BP_MHC_Anna_C1_Full" in a.get_name()]
            if len(actors)!=1:return
            coat=suits[0].get_component_by_class(u.SkeletalMeshComponent)
            body,=[p for p in actors[0].get_components_by_class(u.SkeletalMeshComponent) if p.get_name()=="Body"]
            if not coat or not coat.get_skinned_asset() or coat.get_skinned_asset().get_path_name()!="/Game/Wardrobe/OutfitW.OutfitW":return
            if body.get_skinned_asset().skeleton!=coat.get_skinned_asset().skeleton:return
            attached.update(world=world,coat=coat,body=body)
            print("FITW preview",world.get_name())
        coat,body=attached["coat"],attached["body"]
        if coat.leader_pose_component!=body:
            coat.set_leader_pose_component(body,True,False)
        if world==editor.get_game_world():
            forward=body.get_right_vector()
            for side in "LR":
                delta=body.get_socket_location("calf_"+side.lower())-body.get_socket_location("thigh_"+side.lower())
                a=min(1.,max(0.,(sum(x*y for x,y in zip(delta.to_tuple(),forward.to_tuple()))-16.)/18.))
                coat.set_morph_target("Fitv10"+side,a*a*(3-2*a))
    def safe(dt):
        try:tick(dt)
        except Exception:
            import traceback
            u.log_error(traceback.format_exc())
            u.unregister_slate_post_tick_callback(u.fitw_hook)
    if hasattr(u,'fitw_hook'):u.unregister_slate_post_tick_callback(u.fitw_hook)
    u.fitw_hook=u.register_slate_post_tick_callback(safe)
install_preview()
