editor()
stable = (work / "stable.json").is_file()
name = "WalkStable" if stable else "Walk120"
assert not dirty()
guard([name])
assert not u.EditorAssetLibrary.does_asset_exist(base + "/" + name)
data = json.loads((work / ("stable.json" if stable else "keys.json")).read_text())
raw = json.loads((work / "joints.json").read_text())
assert len(raw) == len(data) == 46
clip = u.EditorAssetLibrary.duplicate_asset(
    base + "/MF_Unarmed_Walk_Fwd", base + "/" + name
)
assert clip.get_path_name() == base + "/" + name + "." + name
for x, y in zip(data, raw):
    x["root"] = [[0, y["root"][2][1] * 0.65, 0], y["root"][3]]
ctrl = clip.controller
ctrl.open_bracket("Anna walking trial", False)
try:
    for name in data[0]:
        assert ctrl.set_bone_track_keys(
            name,
            [u.Vector(*row[name][0]) for row in data],
            [u.Quat(*row[name][1]) for row in data],
            [u.Vector(1, 1, 1)] * len(data),
            False,
        ), name
finally:
    ctrl.close_bracket(False)
assert u.EditorAssetLibrary.save_loaded_asset(clip, False)
[dirty(), clip.get_play_length(), clip.get_editor_property("force_root_lock")]
