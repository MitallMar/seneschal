"""UE 5.9 Python commandlet. Create or reopen one test graph in SeneschalLab."""
import os
from pathlib import Path
import re
import unreal as ue

project = Path(ue.Paths.get_project_file_path()).resolve()
expected = Path(__file__).resolve().parent / "lab" / "SeneschalLab.uproject"
if not project.samefile(expected) or not ue.SystemLibrary.get_engine_version().startswith("5.9."):
    raise RuntimeError("Wrong project or Unreal version")
token = os.environ["SENESCHAL_LAB_RUN"]
mode = os.environ["SENESCHAL_LAB_MODE"]
if not re.fullmatch(r"[a-zA-Z0-9_]{1,48}", token) or mode not in ("create", "reopen"):
    raise ValueError("Invalid run or mode")
folder = "/Game/SeneschalLab"
name = "PCG_Test_" + token
asset = folder + "/" + name
library = ue.EditorAssetLibrary
source = "PCGCreatePointsSettings"
first = "PCGExWriteIndexSettings"
second = "PCGExReversePointOrderSettings"
attr = "LabIndex"
if mode == "create":
    if library.does_asset_exist(asset) or (project.parent / "Content/SeneschalLab" / (name+".uasset")).exists():
        raise FileExistsError(asset)
    graph = ue.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, ue.PCGGraph, ue.PCGGraphFactory())
    points, _ = graph.add_node_of_type(getattr(ue, source))
    a, settings = graph.add_node_of_type(getattr(ue, first))
    settings.set_editor_property("output_attribute_name", attr)
    b, _ = graph.add_node_of_type(getattr(ue, second))
    for src, out_label, dst, in_label in [
        (points, "Out", a, "In"),
        (a, "Out", b, "In"),
        (b, "Out", graph.get_output_node(), "Out"),
    ]:
        if graph.add_edge(src, out_label, dst, in_label) is None:
            raise RuntimeError("Could not link " + str(src) + " to " + str(dst))
else:
    graph = library.load_asset(asset)

if graph.get_path_name() != asset + "." + name:
    raise RuntimeError("Unexpected graph path")
nodes = {n.get_settings().get_class().get_name(): n for n in graph.get_editor_property("nodes")}
if set(nodes) != {source, first, second}:
    raise RuntimeError("Unexpected PCG nodes " + str(nodes))
if str(nodes[first].get_settings().get_editor_property("output_attribute_name")) != attr:
    raise RuntimeError("Lost index attribute")


def edges(node, side):
    return [edge.get_path_name() for pin in node.get_editor_property(side + "_pins")
            for edge in pin.get_editor_property("edges")]


chain = [nodes[source], nodes[first], nodes[second], graph.get_output_node()]
for left, right in zip(chain, chain[1:]):
    outgoing = edges(left, "output")
    if len(outgoing) != 1 or outgoing != edges(right, "input"):
        raise RuntimeError("Broken PCG connection: " + str(outgoing))
if mode == "create" and not library.save_loaded_asset(graph, only_if_is_dirty=False):
    raise RuntimeError("Could not save lab graph")
ue.log("PCGEX_CHECK_OK " + mode + " " + asset + " nodes=3 links=3 attribute=" + attr)
