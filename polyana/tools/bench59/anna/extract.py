editor()
a = u.load_asset(base + "/MF_Unarmed_Walk_Fwd")
op = u.AnimPoseEvaluationOptions()
op.set_editor_property(
    "optional_skeletal_mesh", anna(editor())[1].get_skeletal_mesh_asset()
)
p = u.AnimPoseExtensions
n = u.AnimationLibrary.get_num_frames(a)
bones = ["root", "pelvis"] + [
    part + "_" + side for side in "lr" for part in ["thigh", "calf", "foot", "ball"]
]
out = []
for ix in range(n + 1):
    po = p.get_anim_pose_at_time(a, ix * a.get_play_length() / n, op)
    row = {}
    for b in bones:
        v = p.get_bone_pose(po, b, u.AnimPoseSpaces.WORLD)
        l = p.get_bone_pose(po, b, u.AnimPoseSpaces.LOCAL)
        row[b] = [
            v.translation.to_tuple(),
            v.rotation.to_tuple(),
            l.translation.to_tuple(),
            l.rotation.to_tuple(),
        ]
    out.append(row)
(work / "joints.json").write_text(json.dumps(out))
[n, a.get_play_length(), out[0]["ball_l"][0], out[-1]["ball_l"][0], dirty()]
