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
    pattern="^(get_playback_start|get_playback_end|get_display_rate|get_water_material_instance|get_water_material|get_used_textures|get_texture_parameter_names|set_vector_parameter_value|get_vector_parameter_value|set_scalar_parameter_value|set_texture_parameter_value|override_texture|override_texture_parameter|get_material_default_scalar_parameter_value|get_scalar_parameter_value|get_scalar_parameter_names|load_asset|get_base_material|quit_editor)$",
    match="NAME",
    max_results=250,
)
names = [
    x["qualified_name"]
    for x in r["symbols"]
    if x["qualified_name"].split(".")[0]
    in (
        "MaterialInstanceDynamic",
        "WaterBodyComponent",
        "Texture2D",
        "MaterialEditingLibrary",
        "MaterialInstance",
        "MaterialInterface",
        "MeshComponent",
        "EditorAssetLibrary",
        "SystemLibrary",
    )
]
data = {k: read("get_symbol", name=k) for k in names}
Path("symbols.json").write_text(json.dumps(data))
print(names)
