"""Build or smoke-test the standalone mill cart file in the Seneschal asset library."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

D = bpy.data
NAME = "Miller's Cart"
CATEGORY = "Реквизит/Хозяйство"
TAGS = ("телега", "повозка", "мельница", "зерно", "транспорт", "Бендзин", "XIV век",
        "cart", "mill", "grain", "wagon", "medieval", "lib_millcart")
mode, directory, catalog = sys.argv[sys.argv.index("--") + 1:]
out = Path(directory).resolve()
target = out / "seneshal_millcart.blend"
preview = out / "lib_millcart.png"
lines = Path(catalog).read_text(encoding="utf-8-sig").splitlines()
uid, = [line.split(":")[0] for line in lines if line.split(":")[1:2] == [CATEGORY]]


def verify(root):
    assert root.name == NAME and root.asset_data.catalog_id == uid
    assert {t.name for t in root.asset_data.tags} == set(TAGS)
    assert len(root.all_objects) == 41
    assert sum(len(o.data.loop_triangles) for o in root.all_objects) == 172396
    assert not any(o.data.library_weak_reference for o in root.all_objects)
    assert len(D.images) >= 3
    assert len([im for im in D.images if im.packed_file]) == 3
    assert not any(m.library_weak_reference for m in D.materials if m.users)
    print("CART_OK", root.name, root.asset_data.description, uid)


def thumbnail():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(preview)
    scene.world.color = (.55, .55, .55)
    aim = Vector((0, -.62, .77))
    def place(data, pos):
        ob = D.objects.new(data.name, data)
        scene.collection.objects.link(ob)
        ob.location = pos
        ob.rotation_euler = (aim - ob.location).to_track_quat("-Z", "Y").to_euler()
        return ob
    cam = D.cameras.new("Preview")
    cam.type = "ORTHO"
    cam.ortho_scale = 4.45
    scene.camera = place(cam, (4.4, 3.8, 3.5))
    for pos, power in [((2, 1, 5), 500), ((-3, -2, 3), 280)]:
        light = D.lights.new("Softbox", "AREA")
        light.size = 3
        light.energy = power
        place(light, pos)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -.003))
    mat = D.materials.new("Preview floor")
    mat.diffuse_color = (.18, .16, .14, 1)
    bpy.context.object.data.materials.append(mat)
    assert "FINISHED" in bpy.ops.render.render(write_still=True)


if mode == "build":
    assert Path(D.filepath).name == "MillCart.blend"
    assert not target.exists() and not preview.exists()
    root = D.collections["MillCart | Complete"]
    root.name = NAME
    # Fresh datablocks remove weak provenance paths to intermediate blends.
    meshes, mats = {}, {}
    for ob in root.all_objects:
        if ob.data not in meshes:
            meshes[ob.data] = ob.data.copy()
        ob.data = meshes[ob.data]
    for me in meshes.values():
        for j, mat in enumerate(me.materials):
            if mat not in mats:
                mats[mat] = mat.copy()
                mats[mat].name = "lib_millcart_" + mat.name
            me.materials[j] = mats[mat]
    info = root.asset_data
    info.catalog_id = uid
    info.description = "Two-wheeled mill cart with four sacks and a grain basket. 1.82 × 3.92 × 1.68 m. Ground origin below axle. Shafts point toward −Y."
    info.author = "Сенешаль"
    for tag in TAGS:
        info.tags.new(tag)
    thumbnail()
    with bpy.context.temp_override(id=root):
        assert "FINISHED" in bpy.ops.ed.lib_id_load_custom_preview(filepath=str(preview))
    assert min(root.preview.image_size) > 0
    D.libraries.write(str(target), {root}, fake_user=True, compress=True)
elif mode == "link":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with D.libraries.load(str(target), link=True, assets_only=True) as (src, dst):
        assert src.collections == [NAME]
        dst.collections = [NAME]
    root, = dst.collections
    verify(root)
    assert root.library and len(D.libraries) == 1
    instance = D.objects.new("Mill cart link", None)
    instance.instance_type = "COLLECTION"
    instance.instance_collection = root
    bpy.context.scene.collection.objects.link(instance)
    bpy.context.view_layer.update()
    assert sum(i.is_instance for i in bpy.context.evaluated_depsgraph_get().object_instances) == 41
    print("LINK_OK")
elif mode == "inspect":
    assert Path(D.filepath).samefile(target)
    root = D.collections[NAME]
    verify(root)
    assert not D.libraries and len(D.objects) == 41
    assert min(root.preview.image_size) > 0
    print("PREVIEW_OK", tuple(root.preview.image_size))
else:
    raise ValueError(mode)
