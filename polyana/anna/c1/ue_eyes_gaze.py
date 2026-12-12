"""Off-axis gaze test with a separate asset. Preserve the smooth performance."""

import json
import math
from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name != "UE59_Eyes"
    or root.parent.name != "Anna_C1"
    or not u.SystemLibrary.get_engine_version().startswith("5.9.")
):
    raise RuntimeError("Only in UE59_Eyes 5.9")
out = root.parent / "cache/eyes"
base = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/"
mel = u.MaterialEditingLibrary
lib = u.EditorAssetLibrary
mesh = lib.load_asset(base + "SKM_MHC_Anna_C1_Full_FaceMesh")

d = json.loads((root.parent / "cache/smooth/keys.json").read_text())
# Hold each test direction through a sample pose, including the blinks.
times = [0, 30, 52, 90, 150, 180, 210, 270, 291, 330, 360]
values = [0, 0.58, 0.58, -0.58, 0, -0.5, 0.5, -0.4, -0.4, 0.4, 0]


def sample(n):
    j = next(i for i, t in enumerate(times[1:]) if t >= n)
    w = (1 - math.cos(math.pi * (n - times[j]) / (times[j + 1] - times[j]))) * 0.5
    return values[j] * (1 - w) + values[j + 1] * w


for side in "lr":
    for direction, sign in [("left", 1), ("right", -1)]:
        k = "ctrl_expressions_eyelook" + direction + side
        assert k in d
        d[k] = [max(sign * sample(i), 0) for i in range(361)]
folder = "/Game/Tests"
name = "A_Anna_Gaze"
seqpath = folder + "/LS_Anna_Gaze"
assert not any(lib.does_asset_exist(p) for p in (seqpath, folder + "/" + name))
sk = lib.load_asset("/Game/MetaHumans/Common/Face/Face_Archetype_Skeleton")
factory = u.AnimSequenceFactory()
factory.set_editor_property("target_skeleton", sk)
anim = u.AssetToolsHelpers.get_asset_tools().create_asset(
    name, folder, u.AnimSequence, factory
)
ctrl = anim.controller
print("C1CHECK created", anim, ctrl)
ctrl.open_bracket("C1 curves", False)
try:
    ctrl.set_frame_rate(u.FrameRate(60, 1), False)
    ctrl.set_number_of_frames(u.FrameNumber(360), False)
    times = [i / 60 for i in range(361)]
    for key, v in d.items():
        assert len(v) == len(times)
        u.AnimationLibrary.add_curve(anim, key, u.RawCurveTrackTypes.RCT_FLOAT, False)
        u.AnimationLibrary.add_float_curve_keys(anim, key, times, v)
finally:
    ctrl.close_bracket(False)
print(
    "C1CHECK length",
    anim.get_play_length(),
    len(
        u.AnimationLibrary.get_animation_curve_names(
            anim, u.RawCurveTrackTypes.RCT_FLOAT
        )
    ),
)
assert abs(anim.get_play_length() - 6) < 0.002
seq = lib.duplicate_asset("/Game/Tests/LS_C1_Test", seqpath)
tracks = [
    t
    for b in seq.get_bindings()
    for t in b.get_tracks()
    if isinstance(t, u.MovieSceneSkeletalAnimationTrack)
]
assert len(tracks) == 1
track = tracks[0]
for sec in list(track.get_sections()):
    track.remove_section(sec)
sec = track.add_section()
sec.set_range(0, 360)
params = sec.get_editor_property("params")
params.set_editor_property("animation", anim)
params.set_editor_property("force_custom_mode", True)
sec.set_editor_property("params", params)
assert len(track.get_sections()) == 1
for asset in (anim, seq):
    if not lib.save_loaded_asset(asset, False):
        raise RuntimeError("Save failed")
print("C1CHECK saved", seqpath)
print("C1CHECK done")
