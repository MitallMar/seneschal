"""Fixed orthographic inspection. One matrix per stored view."""

import math

import bpy
import numpy as np
from mathutils import Matrix as M
from mathutils import Vector as V

from .common import save


def studio(mode, base, detail=8):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.world = bpy.data.worlds.new("Studio")
    s.world.color = (0.082, 0.106, 0.114)
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.film_transparent = False
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.render.resolution_percentage = 100
    c = bpy.data.cameras.new("Studio")
    cam = bpy.data.objects.new("Studio", c)
    s.collection.objects.link(cam)
    s.camera = cam
    c.type = "ORTHO"
    if mode.startswith("clay") or mode == "parts":
        s.render.engine = "BLENDER_WORKBENCH"
        sh = s.display.shading
        sh.light = "STUDIO"
        sh.studio_light = "paint.sl"
        sh.color_type = "OBJECT" if mode == "parts" else "SINGLE"
        sh.single_color = (0.63, 0.61, 0.55)
        sh.show_specular_highlight = True
        sh.show_cavity = True
        sh.cavity_type = "BOTH"
        sh.show_shadows = False
        sh.show_object_outline = False
        sh.background_type = "WORLD"
        s.display.render_aa = "16"
    else:
        s.render.engine = "CYCLES"
        s.cycles.samples = detail
        s.cycles.max_bounces = 4
        s.cycles.use_denoising = True
        s.world.color = (0.30, 0.365, 0.41)
        s.render.film_transparent = True
        for i, (p, e, size, aspect, col) in enumerate(
            [
                ((-1.6, -1.7, 2.5), 122, 1.35, 1.0, (1.0, 0.876, 0.69)),
                ((1.28, -1.35, 0.42), 48, 1.15, 0.42, (0.66, 0.83, 1.0)),
                ((0.85, 0.94, 1.26), 114, 0.94, 0.33, (1.0, 0.79, 0.6)),
                ((-0.55, 0.92, -0.65), 48, 0.84, 0.42, (0.83, 0.90, 1.0)),
                ((-0.48, -0.5, -1.8), 25, 1.35, 0.35, (1.0, 0.78, 0.55)),
            ]
        ):
            l = bpy.data.lights.new("Softbox", "AREA")
            l.energy = e
            l.size = size
            l.shape = "RECTANGLE"
            l.size_y = size * aspect
            l.color = col
            o = bpy.data.objects.new("Light" + str(i), l)
            s.collection.objects.link(o)
            o.location = V(p) + V((0, 0, 0.142))
            o.rotation_euler = (-V(p)).to_track_quat("-Z", "Y").to_euler()
    return s


def view(s, out, a, el, scale, w, h, roll=0, center=(0, 0, 0.142)):
    x, y = map(math.radians, [a, el])
    d = V((math.sin(x) * math.cos(y), -math.cos(x) * math.cos(y), math.sin(y)))
    c = s.camera
    c.matrix_world = (
        M.Translation(V(center) + d * 4)
        @ (-d).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        @ M.Rotation(math.radians(roll), 4, "Z")
    )
    c.data.ortho_scale = scale
    s.render.resolution_x = w
    s.render.resolution_y = h
    bpy.context.view_layer.update()
    s.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    save(
        out.with_suffix(".json"),
        {
            "camera": np.array(c.matrix_world).tolist(),
            "projection": np.array(
                c.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=w, y=h)
            ).tolist(),
            "size": [w, h],
            "scale": scale,
            "angle": a,
            "pitch": el,
            "roll": roll,
            "target": list(center),
        },
    )


def icon(folder):
    s = studio("paint", folder, 16)
    bpy.ops.import_scene.gltf(filepath=str(folder / "steel.glb"))
    # Compute the framing before rendering; no crop or warp of the captured image.
    a, e = math.radians(17), math.radians(12)
    d = V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    m = (-d).to_track_quat("-Z", "Y").to_matrix() @ M.Rotation(math.radians(-29), 3, "Z")
    pts = [
        m.transposed() @ (o.matrix_world @ x.co)
        for o in s.objects
        if o.type == "MESH"
        for x in o.data.vertices
    ]
    lo = V([min(x[i] for x in pts) for i in range(3)])
    hi = V([max(x[i] for x in pts) for i in range(3)])
    target = m @ ((lo + hi) * 0.5)

    view(
        s,
        folder / "icon.png",
        17,
        12,
        max(hi.x - lo.x, hi.y - lo.y) * 1.13,
        1024,
        1024,
        -29,
        target,
    )
