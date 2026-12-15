"""Inspect assigned material slots and surface inputs. No shader edits."""
from pathlib import Path
import runpy

api = runpy.run_path(str(Path(__file__).with_name("_review.py")))
opt = api["args"](api["cli"](__doc__))
report, objects = api["objects"](opt)
issues, rows, materials = [], [], {}


def inspect(mat):
    row = dict(material=mat.name, linked_library=bool(mat.library),
               principled=[], textures=[], groups=[], notes=[])
    tree = mat.node_tree
    if not tree:
        row["notes"].append("no_node_tree_in_use")
        return row
    seen = set()
    todo = []
    for node in tree.nodes:
        if node.type == "OUTPUT_MATERIAL" and node.is_active_output:
            for socket in ("Surface", "Volume"):
                if socket in node.inputs:
                    todo.extend(link.from_node for link in node.inputs[socket].links)
    if not todo:
        issues.append([mat.name, "no_active_surface_or_volume"])
    while todo:
        node = todo.pop()
        if node in seen:
            continue
        seen.add(node)
        if node.type == "BSDF_PRINCIPLED":
            def value(key):
                socket = node.inputs[key]
                return "linked" if socket.is_linked else round(socket.default_value, 4)
            row["principled"].append(dict(roughness=value("Roughness"), metallic=value("Metallic"),
                                          normal_linked=node.inputs["Normal"].is_linked))
        elif node.type == "TEX_IMAGE":
            image = node.image
            if image is None:
                issues.append([mat.name, "unassigned_image", node.name])
            else:
                row["textures"].append(dict(image=image.name, packed=bool(image.packed_file),
                                            source=image.source, color_space=image.colorspace_settings.name,
                                            automatic_uv=not node.inputs["Vector"].is_linked))
        elif node.type == "GROUP":
            if node.node_tree is None:
                issues.append([mat.name, "missing_group", node.name])
            else:
                row["groups"].append(node.node_tree.name)
        todo.extend(link.from_node for socket in node.inputs for link in socket.links)
    return row


for obj in objects:
    me = obj.data
    used = sorted({face.material_index for face in me.polygons})
    row = dict(object=obj.name, slots=len(obj.material_slots), assigned=[],
               uv_layers=[uv.name for uv in me.uv_layers])
    rows.append(row)
    for index in used:
        slot = obj.material_slots[index] if index < len(obj.material_slots) else None
        if slot is None or slot.material is None:
            issues.append([obj.name, "empty_used_slot", index])
            continue
        mat = slot.material
        key = mat.as_pointer()
        if key not in materials:
            materials[key] = inspect(mat)
        row["assigned"].append([index, mat.name])
        if not me.uv_layers and any(t["automatic_uv"] for t in materials[key]["textures"]):
            issues.append([obj.name, "implicit_uv_unavailable", mat.name])
report.update(objects=rows, used_materials=len(materials), materials=list(materials.values()), issues=issues)
api["save"](opt.out, report)
print("MATERIALS", len(materials), "issues", len(issues))
if issues:
    raise RuntimeError(f"Material review needed: {issues[:5]}")
