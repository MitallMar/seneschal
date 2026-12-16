"""Run via Fit01 mcp.py on a fresh laboratory copy after place.py. No saves."""

import json

cfg = json.loads((w / "cloth02/fabric.json").read_text())
size = cfg["size"]
prefix = "/Game/Wardrobe"
dest = prefix + "/M_TravelWeave"
guard(
    Path("C:/Polyana/00/03_Codex/Anna_C1/UE59_Chin01B/AnnaC1.uproject"),
    w / "Copy/AnnaC1.uproject",
    "5.9",
    prefix,
    [dest],
)
(suit,) = [a for a in tools.get_all_level_actors() if a.get_actor_label() == "Travel"]
part = suit.get_component_by_class(u.SkeletalMeshComponent)
assert part.get_material(0) == u.load_asset(prefix + "/M_TravelPBR")
assert not u.EditorAssetLibrary.does_asset_exist(dest)
mat = u.AssetToolsHelpers.get_asset_tools().create_asset(
    dest.split("/")[-1], prefix, u.Material, u.MaterialFactoryNew()
)
assert mat.get_path_name().split(".")[0] == dest
mat.set_editor_property("two_sided", True)
lib = u.MaterialEditingLibrary
for usage in ("SKELETAL_MESH", "MORPH_TARGETS"):
    lib.set_material_usage(mat, getattr(u.MaterialUsage, "MATUSAGE_" + usage))


def node(kind, x, y, **props):
    obj = lib.create_material_expression(
        mat, getattr(u, "MaterialExpression" + kind), x, y
    )
    for k, val in props.items():
        obj.set_editor_property(k, val)
    return obj


def wire(source, target, key="", channel=""):
    assert lib.connect_material_expressions(source, channel, target, key), (target, key)
    return target


def binary(kind, x, y, a, b):
    res = node(kind, x, y)
    wire(a, res, "A")
    return wire(b, res, "B")


def pair(x, y, a, b):
    return node("Constant2Vector", x, y, r=a, g=b)


uv = node("TextureCoordinate", -2560, 0)
cx, cy = cfg["center"]
rx, ry = cfg["radii"]
dx, dy = cfg["offset"]
shift = pair(-2490, 220, dx / size, dy / size)
donor = binary("Add", -2200, 240, uv, shift)
center = pair(-2520, -580, cx / size, cy / size)
scale = pair(-2210, -700, size / rx, size / ry)
rel = binary("Subtract", -2230, -450, uv, center)
r = binary("Multiply", -1940, -450, rel, scale)
sq = binary("Multiply", -1680, -450, r, r)
d = binary("DotProduct", -1440, -450, sq, sq)
inv = wire(d, node("OneMinus", -1210, -450))
amount = binary(
    "Multiply", -970, -450, inv, node("Constant", -1170, -220, r=cfg["fade"])
)
weight = wire(amount, node("Saturate", -730, -450))

for i, (suffix, dst, kind) in enumerate(
    [
        ("", "BASE_COLOR", "COLOR"),
        ("_normal", "NORMAL", "NORMAL"),
        ("_roughness", "ROUGHNESS", "MASKS"),
        ("_metallic", "METALLIC", "MASKS"),
    ]
):
    tex = u.load_asset(prefix + "/T_Travel" + suffix)
    assert tex
    y = i * 570
    mix = node("LinearInterpolate", -460, y)
    for j, coord in enumerate((uv, donor)):
        sampler = node(
            "TextureSample",
            -1570 + 500 * j,
            y,
            texture=tex,
            sampler_type=getattr(u.MaterialSamplerType, "SAMPLERTYPE_" + kind),
        )
        wire(coord, sampler, "UVs")
        wire(sampler, mix, "AB"[j], "R" if kind == "MASKS" else "RGB")
    wire(weight, mix, "Alpha")
    assert lib.connect_material_property(
        mix, "", getattr(u.MaterialProperty, "MP_" + dst)
    )
lib.recompile_material(mat)
part.set_material(0, mat)
assert part.get_material(0) == mat
print("WEAVE OK", mat, cfg)
