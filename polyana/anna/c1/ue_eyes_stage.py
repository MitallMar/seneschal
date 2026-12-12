import json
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

folder = "/Game/Anna/Eyes"
for name in [f"T_AnnaIris_{i}" for i in range(8)] + ["T_AnnaStudy4"]:
    dim = 4096 if name == "T_AnnaStudy4" else 2048
    dest = folder + "/" + name
    if lib.does_asset_exist(dest):
        raise RuntimeError("Will not replace " + dest)
    task = u.AssetImportTask()
    for k, v in {
        "automated": True,
        "filename": str(out / (name + ".png")),
        "destination_path": folder,
        "destination_name": name,
        "save": True,
        "replace_existing": False,
        "async_": False,
    }.items():
        task.set_editor_property(k, v)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = lib.load_asset(dest)
    if (
        not task.imported_object_paths
        or not isinstance(tex, u.Texture2D)
        or not tex.get_editor_property("srgb")
        or (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) != (dim, dim)
    ):
        raise RuntimeError("Texture import failed")
    print("C1CHECK imported", task.imported_object_paths)


def links(path):
    asset = u.load_asset(path)
    if not asset:
        raise RuntimeError(path)
    if hasattr(asset, "get_all_models"):
        models = asset.get_all_models()
    else:
        models = [asset.get_controller().get_graph()]
    result = {}
    for graph in models:
        if not graph:
            continue
        pairs = []
        for edge in graph.get_links():
            src = edge.get_source_pin()
            dst = edge.get_target_pin()
            if src and dst:
                pairs.append([src.get_pin_path(), dst.get_pin_path()])
            else:
                raise RuntimeError(
                    "Unbound link: " + edge.get_pin_path_representation()
                )
        if pairs:
            result[graph.get_name()] = pairs
    if not result:
        raise RuntimeError("No graphs")
    return result


report = {}
for name in ["CR_MetaHuman_HeadMovement_IK_Proc", "Face_ControlBoard_CtrlRig"]:
    a = links("/MetaHumanCharacter/Face/" + name)
    b = links("/Game/MetaHumans/Common/Face/" + name)

    def named(graphs):
        return {(g, s, t) for g, edges in graphs.items() for s, t in edges}

    source = named(a)
    build = named(b)
    missing = sorted(source - build)
    extra = sorted(build - source)
    print(
        "C1CHECK",
        name,
        len(source),
        len(build),
        "missing",
        len(missing),
        missing[:4],
        "extra",
        len(extra),
        extra[:4],
    )
    report[name] = {"source": a, "build": b, "missing": missing, "extra": extra}
(out / "graphs.json").write_text(json.dumps(report, indent=2))


def routes(edges):
    # A pass-through reroute may be absent from the compiled copy.
    edges = set(edges)
    for pin in ("RerouteNode_1.Value", "RerouteNode_19_1.Value"):
        incoming = [e for e in edges if e[2] == pin and e[0] == "RigVMModel"]
        outgoing = [e for e in edges if e[1] == pin and e[0] == "RigVMModel"]
        if len(incoming) == 1 and len(outgoing) == 1:
            edges.remove(incoming[0])
            edges.remove(outgoing[0])
            edges.add(("RigVMModel", incoming[0][1], outgoing[0][2]))
    return edges


for name, item in report.items():
    expected = routes(named(item["source"]))
    observed = routes(named(item["build"]))
    item["same_routes"] = expected == observed
    print("C1CHECK routes", name, len(expected), len(observed), item["same_routes"])
(out / "graphs.json").write_text(json.dumps(report, indent=2))
assert all(r["same_routes"] for r in report.values())
print("C1CHECK done")
