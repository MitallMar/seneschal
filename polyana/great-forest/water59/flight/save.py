assert project.samefile("C:/Polyana/_work/WaterFlight1712/Copy/Polyana.uproject")
assert (
    "-WaterStageB" in u.SystemLibrary.get_command_line()
    and "-BogMaskTrial" in u.SystemLibrary.get_command_line()
)
w = editor()
assert u.SystemLibrary.get_engine_version().startswith("5.9.0-61469031")
assert not u.get_editor_subsystem(u.MoviePipelineQueueSubsystem).is_rendering()
runpy.run_path(
    str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
)["require_copy"](
    "C:/Polyana/Unreal/Forest59_1212/Polyana.uproject",
    str(project),
    "5.9",
    "/Game/Polyana",
    [mask_path, mat_path],
)
tex, mat = exact(mask_path), exact(mat_path)
node = tint()
assert params(lake(w)) == json.loads((work / "old.json").read_text())["current"]
assert dirty() == [mask_path] and tex.blueprint_get_size_x() == 2048
node.modify()
node.set_editor_property("default_value", u.LinearColor(0.27, 0.17, 0.12, 1))
u.MaterialEditingLibrary.recompile_material(mat)
assert set(dirty()) == {mask_path, mat_path}
for item in (tex, mat):
    assert u.EditorAssetLibrary.save_loaded_asset(item)
assert not dirty()
inspect_water()
