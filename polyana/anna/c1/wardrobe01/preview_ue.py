"""Run in the dedicated copy's editor to preview the walk in PIE. No package writes."""

import unreal as u, runpy
from pathlib import Path

w = Path("C:/Polyana/00/03_Codex/Anna_C1")
guard = runpy.run_path(
    str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
)["require_copy"]
guard(
    w / "UE59_Chin01B/AnnaC1.uproject",
    w / "UE59_Wardrobe01/AnnaC1.uproject",
    "5.9",
    "/Game/Wardrobe",
    ["/Game/Wardrobe/OutfitC", "/Game/Wardrobe/M_Sleeves"],
)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert editor.get_editor_world().get_path_name() == "/Game/Tests/L_Anna_C1.L_Anna_C1"


def attach(game):
    (a,) = [
        a
        for a in u.GameplayStatics.get_all_actors_of_class(game, u.Actor)
        if "BP_MHC_Anna_C1_Full" in a.get_name()
    ]
    (s,) = u.GameplayStatics.get_all_actors_with_tag(game, "Travel")
    coat = s.get_component_by_class(u.SkeletalMeshComponent)
    (body,) = [
        p
        for p in a.get_components_by_class(u.SkeletalMeshComponent)
        if p.get_name() == "Body"
    ]
    assert coat.get_skinned_asset().get_path_name() == "/Game/Wardrobe/OutfitC.OutfitC"
    coat.set_leader_pose_component(body, True, False)
    body.set_material(0, u.load_asset("/Game/Wardrobe/M_Sleeves"))
    body.play_animation(u.load_asset("/Game/BenchAnna/WalkStable"), True)
    assert coat.leader_pose_component == body
    print("WARDROBE attached", game.get_path_name())


def hook():
    last = None

    def tick(dt):
        nonlocal last
        game = editor.get_game_world()
        if (
            game is not None
            and game != last
            and "UEDPIE" in game.get_path_name()
            and "L_Anna_C1" in game.get_path_name()
            and u.GameplayStatics.get_player_controller(game, 0)
        ):
            last = game
            attach(game)
        if game is None:
            last = None

    return u.register_slate_post_tick_callback(tick)


if hasattr(u, "wardrobe_preview"):
    u.unregister_slate_post_tick_callback(u.wardrobe_preview)
u.wardrobe_preview = hook()
