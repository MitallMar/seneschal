"""Restore two proven missing pass-through connections in generated C1 assets only."""

import runpy
from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name != "UE59"
    or root.parent.name != "Anna_C1"
    or not (root / "AnnaC1.uproject").is_file()
):
    raise RuntimeError("Expected C1 staging project")
probe = runpy.run_path(str(root / "Scripts/ue_graph.py"))
report = probe["report"]
repairs = {
    "CR_MetaHuman_HeadMovement_IK_Proc": (
        "Multiply.Result.Z",
        "RerouteNode_1.Value",
        "Add.C",
    ),
    "Face_ControlBoard_CtrlRig": (
        "MathFloatAdd_6_1.Result",
        "RerouteNode_19_1.Value",
        "SetControlVector2D_1_1.Vector.X",
    ),
}
changed = []
for name, (a, b, c) in repairs.items():
    expected = {("RigVMModel", a, b), ("RigVMModel", b, c)}
    state = report[name]
    if set(state["missing"]) != expected or state["extra"]:
        raise RuntimeError("Unexpected difference " + name)
    path = "/Game/MetaHumans/Common/Face/" + name
    asset = u.load_asset(path)
    if not (root.parent / "cache/rig_originals" / (name + ".uasset")).is_file():
        raise RuntimeError("No snapshot")
    model = next(g for g in asset.get_all_models() if g.get_name() == "RigVMModel")
    if (
        not model.find_pin(a)
        or not model.find_pin(c)
        or any(t == c for s, t in state["build"]["RigVMModel"])
    ):
        raise RuntimeError("Endpoint mismatch " + name)
    ctrl = asset.get_controller(model)
    if not ctrl.add_link(a, c, False, False):
        raise RuntimeError("Link failed " + name)
    asset.recompile_vm()
    after = probe["named"](probe["links"](path))
    if after != probe["named"](state["build"]) | {("RigVMModel", a, c)}:
        raise RuntimeError("Unexpected change " + name)
    changed.append(asset)
for asset in changed:
    if not u.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError("Save failed " + asset.get_name())
    print("C1CHECK saved", asset.get_name())
