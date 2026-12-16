"""Blender 5.2, Fit01/Scene/Fit.blend as input. No atlas edits or repacking."""

from pathlib import Path
import bpy as b
import sys
import json

cfg = json.loads(Path(__file__).with_name("fabric.json").read_text())
dest = Path(sys.argv[-1]).resolve()
assert dest.suffix == ".blend" and not dest.exists()
assert (dest.parent.parent / "input/anna8k.blend").is_file()
size = cfg["size"]
cx, cy = cfg["center"]
rx, ry = cfg["radii"]
dx, dy = cfg["offset"]
pants = b.data.objects["T Trousers"]
mat = pants.data.materials[0].copy()
pants.data.materials[0] = mat
mat.name = "Travel weave"
tree = mat.node_tree
nodes = tree.nodes
link = tree.links.new
uv = nodes["UV_Head_node"].outputs["UV"]
samples = [n for n in nodes if n.type == "TEX_IMAGE"]
assert len(samples) == 4
for n in nodes:
    if n.type not in ("TEX_IMAGE", "UVMAP"):
        n.location.x += 660
uv.node.location = (-2640, 340)


def calc(name, op, x, y, a, other, scalar=False):
    n = nodes.new("ShaderNodeMath" if scalar else "ShaderNodeVectorMath")
    n.name = n.label = name
    n.operation = op
    n.location = (x, y)
    link(a, n.inputs[0])
    if isinstance(other, b.types.NodeSocket):
        link(other, n.inputs[1])
    else:
        n.inputs[1].default_value = other
    return n.outputs["Value" if scalar or op == "DOT_PRODUCT" else "Vector"]


center = calc("Thigh", "SUBTRACT", -2420, 670, uv, (cx / size, 1 - cy / size, 0))
rel = calc("Size", "MULTIPLY", -2210, 670, center, (size / rx, size / ry, 0))
sq = calc("Squared", "MULTIPLY", -1990, 670, rel, rel)
d = calc("Rounded corners", "DOT_PRODUCT", -1770, 670, sq, sq)
mask = calc("Weave strength", "MULTIPLY_ADD", -1550, 670, d, -cfg["fade"], True)
mask.node.inputs[2].default_value = cfg["fade"]
mask.node.use_clamp = True
donor = calc("Neighbouring weave", "ADD", -2070, 130, uv, (dx / size, -dy / size, 0))

for i, old in enumerate(samples):
    assert old.inputs[0].links[0].from_socket == uv
    (target,) = [l.to_socket for l in old.outputs["Color"].links]
    y = 260 - 640 * i
    old.location = (-1190, y)
    new = nodes.new("ShaderNodeTexImage")
    new.location = (-810, y)
    new.image = old.image
    new.interpolation = old.interpolation
    new.extension = old.extension
    link(donor, new.inputs[0])
    mix = nodes.new("ShaderNodeMixRGB")
    mix.location = (-440, y)
    mix.label = "Weave " + str(i + 1)
    link(mask, mix.inputs[0])
    link(old.outputs["Color"], mix.inputs[1])
    link(new.outputs["Color"], mix.inputs[2])
    link(mix.outputs[0], target)

b.ops.wm.save_as_mainfile(filepath=str(dest), relative_remap=False, compress=True)
b.ops.wm.open_mainfile(filepath=str(dest), load_ui=False)
pants = b.data.objects["T Trousers"]
tree = pants.data.materials[0].node_tree
assert len(tree.nodes["Weave strength"].outputs[0].links) == 4
assert len([n for n in tree.nodes if n.type == "TEX_IMAGE"]) == 8
assert len(b.context.scene.objects) == 11
assert len([i for i in b.data.images if i.packed_file]) == 4
assert all(Path(b.path.abspath(lib.filepath)).exists() for lib in b.data.libraries)
print("WEAVE REOPEN OK", dest)
