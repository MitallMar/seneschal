"""Одинаковые контрольные ракурсы. Временный рендер в цвете без света."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

C = Path(sys.argv[-1])
cache = C / "cache"
out = C / "results"
src = np.load(cache / "b1.npz")
V = np.load(cache / "positions_mm.npy") * 0.001
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.unit_settings.system = "METRIC"
s.unit_settings.scale_length = 1
s.render.engine = "CYCLES"
s.cycles.samples = 3
s.cycles.use_denoising = False
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGBA"
s.view_settings.view_transform = "Standard"
s.render.film_transparent = True


def obj(name, mask):
    F = src["F"][mask]
    A, local = np.unique(F, return_inverse=True)
    me = bpy.data.meshes.new(name)
    me.from_pydata(V[A].tolist(), [], local.reshape(-1, 3).tolist())
    me.uv_layers.new(name="DiffuseUV").data.foreach_set("uv", src["uv"][mask].ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(F), dtype=bool))
    me.update()
    assert not me.validate()
    o = bpy.data.objects.new(name, me)
    s.collection.objects.link(o)
    return o


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nd = m.node_tree.nodes
    nd.clear()

    def node(t, x, y):
        n = nd.new("ShaderNode" + t)
        n.location = (x, y)
        return n

    return m, node, m.node_tree.links.new, node("OutputMaterial", 480, 200)


def link(name, d):
    o = bpy.data.objects.new(name, d)
    s.collection.objects.link(o)
    return o


def camera(name, d, scale, center=(0.005, 0, 0.24)):
    a = bpy.data.cameras.new(name)
    a.type = "ORTHO"
    a.ortho_scale = scale
    a.clip_start = 0.001
    o = link(name, a)
    target = Vector(center)
    o.location = target + Vector(d).normalized()
    o.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
    return o


def render(cam, path, w=1080, h=1080):
    s.camera = cam
    s.render.filepath = str(path)
    s.render.resolution_x = w
    s.render.resolution_y = h
    bpy.ops.render.render(write_still=True)


body = obj("Анна • B1 / DiffuseUV", src["skin"])
m, node, L, output = material("Диагностика • цвет")
tex = node("TexImage", -450, 200)
em = node("Emission", 0, 200)
L(tex.outputs[0], em.inputs[0])
L(em.outputs[0], output.inputs[0])
body.data.materials.append(m)
# Глазные яблоки из того же LOD0. Отдельная временная проекция для просмотра.
eyes = obj("Глаза • проекция для просмотра", np.isin(src["mat"], [3, 4]))
ef = src["F"][np.isin(src["mat"], [3, 4])]
X, Y, Z = (V[ef.ravel()] * 1000).T
uv = np.c_[X / 360 + 0.5, (np.clip(Z, 248.9, 259) - 240) / 360 + 0.5].astype("f")
eyes.data.uv_layers.active.data.foreach_set("uv", uv.ravel())
eye_m, make, connect, dest = material("Глаза • фронтальный референс")
eye_tex = make("TexImage", -450, 200)
eye_tex.image = bpy.data.images.load(
    str(C.parents[2] / "Blender/_ref/anna/head_views/max/layers_v2/B_front_R4096.png")
)
eye_em = make("Emission", 0, 200)
connect(eye_tex.outputs[0], eye_em.inputs[0])
connect(eye_em.outputs[0], dest.inputs[0])
eyes.data.materials.append(eye_m)
original = (
    C.parents[1]
    / "02_Наша_версия/05_MetaHuman/B1_bake/anna_skin_on_mh_uv_4096_fill.png"
)
cams = [
    camera("Анфас", (0, -1, 0), 0.36, (0, 0, 0.24)),
    camera("Три четверти", (0.73, -1, 0.1), 0.333),
    camera("Профиль", (-1, -0.28, 0), 0.347),
]
if "review" in sys.argv:
    for label, file in [
        ("A", original),
        ("B", out / "B_direct.png"),
        ("C", out / "C_detail.png"),
        ("D", out / "D_anchor.png"),
    ]:
        tex.image = bpy.data.images.load(str(file))
        for i, cam in enumerate(cams):
            render(cam, out / f"{label}_{i}.png")


if "portrait" in sys.argv:
    # Три варианта в одном файле, исходную карту не перепаковываем.
    for image_name in ("B_direct", "C_detail", "D_anchor"):
        im = bpy.data.images.load(str(out / (image_name + ".png")))
        im.use_fake_user = True
    tex.image = bpy.data.images["D_anchor.png"]

    def coat(n, L, im, output, rough, amount):
        shader = n("BsdfPrincipled", 0, 200)
        L(im.outputs[0], shader.inputs["Base Color"])
        shader.inputs["Roughness"].default_value = rough
        shader.inputs["Subsurface Weight"].default_value = amount
        shader.inputs["Subsurface Scale"].default_value = 0.00135
        shader.inputs["Specular IOR Level"].default_value = 0.25
        L(shader.outputs[0], output.inputs[0])

    coat(node, L, tex, output, 0.53, 0.105)
    coat(make, connect, eye_tex, dest, 0.26, 0)
    m.node_tree.nodes.remove(em)
    eye_m.node_tree.nodes.remove(eye_em)
    m.name = "Анна D • цвет отметин из анфаса"
    for title, png in [
        ("Анна B • проекция 4 видов", "B_direct.png"),
        ("Анна C • с крупными планами", "C_detail.png"),
    ]:
        alt = m.copy()
        alt.name = title
        next(
            n for n in alt.node_tree.nodes if n.type == "TEX_IMAGE"
        ).image = bpy.data.images[png]
        alt.use_fake_user = True

    def light(name, pos, power, size, rgb):
        d = bpy.data.lights.new(name, "AREA")
        d.energy = power
        d.shape = "DISK"
        d.size = size
        d.color = rgb
        o = link(name, d)
        o.location = pos
        o.rotation_euler = (
            (Vector((0, -0.045, 0.24)) - o.location).to_track_quat("-Z", "Y").to_euler()
        )

    light("Основной", (-0.32, -0.46, 0.63), 6.5, 0.44, (1, 0.91, 0.85))
    light("Заполнение", (0.47, -0.28, 0.34), 3.7, 0.54, (0.74, 0.85, 1))
    light("Контровой", (0.18, 0.28, 0.52), 7, 0.27, (1, 0.88, 0.76))
    s.world = bpy.data.worlds.new("Студия")
    s.world.color = (0.075, 0.085, 0.115)
    s.render.film_transparent = False
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.cycles.samples = 12
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 4
    hero = camera("Портрет", (0.44, -1, 0.064), 0.395, (0.001, -0.027, 0.248))
    hero.data.type = "PERSP"
    hero.data.lens = 92
    s.render.resolution_x = 1024
    s.render.resolution_y = 1184
    s.camera = hero
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.region_3d.view_perspective = "CAMERA"
                view.overlay.show_overlays = False
                view.shading.type = "SOLID"
                view.shading.color_type = "TEXTURE"
    s.render.filepath = "//portrait.png"
    bpy.ops.file.pack_all()
    assert all(im.packed_file for im in bpy.data.images if im.source == "FILE")
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Anna_C1.blend"), compress=True)
    render(hero, out / "portrait.png", 1024, 1184)
