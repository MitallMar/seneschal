import forest59_mcp as f, json
from pathlib import Path

ins, call = f.connect()
assert int(ins["processId"]) == int(Path("pid").read_text()) and ins[
    "engineVersion"
].startswith("5.9.0-61469031")
print(ins["processId"], ins["engineVersion"], ins["projectFile"])
schemas = json.loads(
    call(
        "describe_tools",
        tool_names=[
            f.TOOLS + "." + k
            for k in ("execute_python", "read_me", "search_symbols", "get_symbol")
        ],
    )
)
assert "content" in str(schemas["tools"][f.TOOLS + ".execute_python"]["inputSchema"])


def read(k, **args):
    return json.loads(
        call("call_tool", toolset_name=f.TOOLS, tool_name=k, arguments=args)
    )["returnValue"]


Path("schema.json").write_text(json.dumps(schemas))
Path("readme.txt").write_text(read("read_me"), encoding="utf8")
r = read(
    "search_symbols",
    pattern="^(get_(bounding_box|bounds|height_at_location|height_at_world_location|instance_transform|instance_id_for_index|forward_vector)|add_instances|remove_instances|clear_instances|line_trace_single|transform_location|transform_position)$",
    match="NAME",
    max_results=250,
)
names = [
    x["qualified_name"]
    for x in r["symbols"]
    if x["qualified_name"].split(".")[0]
    in (
        "Landscape",
        "LandscapeProxy",
        "InstancedSkinnedMeshComponent",
        "MathLibrary",
        "KismetMathLibrary",
        "SystemLibrary",
        "SkinnedAsset",
        "SkinnedMeshComponent",
        "SkeletalMesh",
        "SceneComponent",
        "Transform",
        "Actor",
    )
]
print(names)
data = {k: read("get_symbol", name=k) for k in names}
Path("symbols.json").write_text(json.dumps(data))
for k, v in data.items():
    print(str(v).splitlines()[0][:180])
