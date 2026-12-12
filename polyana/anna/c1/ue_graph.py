"""Read-only comparison of Control Rig links in the plugin and the generated copies."""

import json
from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name != "UE59"
    or root.parent.name != "Anna_C1"
    or not (root / "AnnaC1.uproject").is_file()
):
    raise RuntimeError("Expected C1 staging project")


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
(root / "graphs.json").write_text(json.dumps(report, indent=2))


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
(root / "graphs.json").write_text(json.dumps(report, indent=2))
