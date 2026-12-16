actor, body, face = anna(editor())
assert not dirty()
m = "/Game/Characters/Mannequins/"
quinn = u.load_asset(m + "Meshes/SKM_Quinn_Simple")
target = body.get_skeletal_mesh_asset()
paths = [
    m + "Anims/Unarmed/" + s
    for s in ("MM_Idle", "Walk/MF_Unarmed_Walk_Fwd", "Jog/MF_Unarmed_Jog_Fwd")
]
names = [s.split("/")[-1] for s in paths]
guard(names)
assert all(not u.EditorAssetLibrary.does_asset_exist(base + "/" + n) for n in names)
assets = [u.EditorAssetLibrary.find_asset_data(s) for s in paths]
assert all(a.is_valid() for a in assets)
ik = u.IKRetargetBatchOperation
rig1, rig2 = [u.new_object(u.IKRigDefinition) for _ in range(2)]
rt = u.new_object(u.IKRetargeter)
generated = ik.auto_generate_retarget_assets(quinn, target, rig1, rig2, rt)
inputs = u.IKRetargetBatchOperationInputs()
inputs.set_editor_properties(
    dict(
        source_mesh=quinn,
        target_mesh=target,
        assets_to_retarget=assets,
        ik_retarget_asset=rt,
        target_path=base,
        include_referenced_assets=False,
        overwrite_existing_files=False,
    )
)
out = ik.run_batch_retarget(inputs)
clips = [x.get_asset() for x in out]
assert len(clips) == 3
for c in clips:
    assert (
        c.get_name() in names
        and c.get_path_name() == base + "/" + c.get_name() + "." + c.get_name()
    )
    assert c.get_editor_property("skeleton") == target.get_editor_property("skeleton")
    assert u.EditorAssetLibrary.save_loaded_asset(c, False)
[[(c.get_name(), c.get_play_length()) for c in clips], dirty()]
