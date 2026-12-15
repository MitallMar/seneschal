"""Package the two existing Vesper displays as independent Blender collection assets."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

D = bpy.data
S = bpy.context.scene
MODE, PART, FOLDER = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(FOLDER).resolve()
CAT = "Реквизит/Рыцарское снаряжение"
UID, = [line.split(":")[0] for line in (OUT / "blender_assets.cats.txt").read_text(
    encoding="utf-8-sig").splitlines() if line.split(":")[1:2] == [CAT]]
ITEMS = {
    "armor": ("Knight's Armor", "Vesper_1390_Satin.blend", 203, 0,
              ["доспех", "доспехи", "рыцарь", "латы", "armor", "armour", "satin"]),
    "rack": ("Knight's Equipment Rack", "Vesper_Hall.blend", 82, 6,
             ["стойка", "инструменты", "стойка с инструментами", "снаряжение",
              "рыцарская стойка", "rack", "equipment", "tools", "display"]),
}
COMMON = ["Vesper", "1390", "XIV век", "рыцарский", "knight", "medieval"]


def path(part):
    return OUT / f"seneshal_vesper_{part}.blend"


def bounds(meshes):
    points = [obj.matrix_world @ Vector(p) for obj in meshes for p in obj.bound_box]
    low = Vector([min(axis) for axis in zip(*points)])
    high = Vector([max(axis) for axis in zip(*points)])
    return low, high


def build(part):
    name, source, count, empties, tags = ITEMS[part]
    assert Path(D.filepath).name == source and not path(part).exists()
    preview = OUT / f"vesper_{part}.png"
    assert not preview.exists()
    if part == "armor":
        root = D.collections.new(name)
        for child in S.collection.children:
            if child.name != "Studio":
                root.children.link(child)
    else:
        root = D.collections["Vesper | Display"]
        root.name = name
    meshes = [obj for obj in root.all_objects if obj.type == "MESH"]
    assert len(meshes) == count and len(root.all_objects) == count + empties
    for obj in meshes:
        if obj.data.library_weak_reference:
            obj.data = obj.data.copy()
    bpy.context.view_layer.update()
    low, high = bounds(meshes)
    size = high - low
    center = (low + high) / 2
    root.instance_offset = (center.x, center.y, low.z)
    root.asset_mark()
    meta = root.asset_data
    meta.catalog_id = UID
    meta.author = "Сенешаль"
    meta.description = (f"Vesper 1390 · {name}. {size.x:.2f} × {size.y:.2f} × {size.z:.2f} m. "
                        "Ground center, facing -Y. Static display.")
    for tag in COMMON + tags:
        meta.tags.new(tag)
    for obj in S.objects:
        if obj.type == "MESH" and obj.name not in root.all_objects and obj.name != "Sweep":
            obj.hide_render = True
    cam = D.objects["Vesper" if part == "armor" else "Display"]
    S.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(size) * (1.14 if part == "armor" else 1.18)
    cam.data.shift_x = cam.data.shift_y = 0
    cam.location = center + Vector((1.45, -5, .45) if part == "armor" else (.8, -5, .95))
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    S.render.resolution_x = S.render.resolution_y = 512
    S.render.resolution_percentage = 100
    S.render.use_border = S.render.use_compositing = S.render.use_sequencer = False
    S.render.image_settings.file_format = "PNG"
    S.render.filepath = str(preview)
    S.render.engine = "CYCLES"
    S.cycles.samples = 12
    S.cycles.use_denoising = True
    S.cycles.device = "CPU"
    assert "FINISHED" in bpy.ops.render.render(write_still=True)
    with bpy.context.temp_override(id=root):
        assert "FINISHED" in bpy.ops.ed.lib_id_load_custom_preview(filepath=str(preview))
    assert min(root.preview.image_size) > 0
    D.libraries.write(str(path(part)), {root}, fake_user=True, compress=True)
    print("BUILT", name, tuple(root.instance_offset), meta.description)


def verify(part, root):
    name, _, count, empties, tags = ITEMS[part]
    assert root.name == name and root.asset_data.catalog_id == UID
    assert {t.name for t in root.asset_data.tags} == set(COMMON + tags)
    meshes = [obj for obj in root.all_objects if obj.type == "MESH"]
    assert len(meshes) == count and len(root.all_objects) == count + empties
    assert all(o.type in {"MESH", "EMPTY"} for o in root.all_objects)
    assert not any(o.data.library_weak_reference for o in meshes)
    print("VERIFIED", name, count, sum(len(o.data.loop_triangles) for o in meshes))


if MODE == "build":
    build(PART)
elif MODE == "inspect":
    assert Path(D.filepath).samefile(path(PART)) and not D.libraries
    name, _, count, empties, _ = ITEMS[PART]
    assert len(D.objects) == count + empties and not D.lights and not D.cameras
    root = D.collections[name]
    verify(PART, root)
    assert min(root.preview.image_size) > 0
    assert all(im.packed_file for im in D.images)
    print("PREVIEW", tuple(root.preview.image_size), [im.name for im in D.images])
elif MODE == "link":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for index, (part, (name, _, count, _, _)) in enumerate(ITEMS.items()):
        with D.libraries.load(str(path(part)), assets_only=True, link=True) as (src, dst):
            assert src.collections == [name]
            dst.collections = [name]
        root, = dst.collections
        verify(part, root)
        assert root.library
        instance = D.objects.new(name, None)
        instance.instance_type = "COLLECTION"
        instance.instance_collection = root
        instance.location.x = 2 * index
        bpy.context.scene.collection.objects.link(instance)
        bpy.context.view_layer.update()
        points = []
        for obj in bpy.context.evaluated_depsgraph_get().object_instances:
            if obj.is_instance and obj.parent.original == instance and obj.object.type == "MESH":
                points.extend(obj.matrix_world @ Vector(p) for p in obj.object.bound_box)
        print("LINK", name, len(points)//8, [(min(q), max(q)) for q in zip(*points)])
        assert len(points) == 8 * count and abs(min(p.z for p in points)) < .002
    assert len(D.libraries) == 2
    print("LINK_OK")
else:
    raise ValueError(MODE)
