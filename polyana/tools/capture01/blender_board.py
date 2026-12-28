"""Background Blender only. Start with --factory-startup --disable-autoexec."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_capture as adapter
import frame


def main(folder):
    frame.check(
        bpy.app.background and not bpy.data.filepath,
        "Only an unsaved background instance",
    )
    folder.mkdir(exist_ok=False)
    spec = json.loads(Path(__file__).with_name("board.json").read_bytes())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.frame_set(0)
    s.render.engine = "CYCLES"
    s.cycles.samples = 6
    s.cycles.use_denoising = False
    s.cycles.seed = 13
    s.view_settings.view_transform = "Standard"
    s.render.use_compositing = False
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.resolution_x, s.render.resolution_y = spec["size"]
    s.render.resolution_percentage = 100
    cam = bpy.data.objects.new("Control", bpy.data.cameras.new("Control"))
    s.collection.objects.link(cam)
    s.camera = cam
    angle = -math.radians(spec["yaw"])
    rotation = Matrix.Rotation(angle, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    mat = bpy.data.materials.new("White")
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    light = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(
        light.outputs[0], tree.nodes.new("ShaderNodeOutputMaterial").inputs[0]
    )
    ids = []
    for i, point in enumerate(spec["markers_m"]):
        name = "Marker" + str(i)
        ids.append(name)
        mesh = bpy.data.meshes.new(name)
        edge = spec["edge_m"] / 2
        mesh.from_pydata(
            [(x * edge, y * edge, 0) for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]],
            [],
            [(0, 1, 2, 3)],
        )
        ob = bpy.data.objects.new(name, mesh)
        s.collection.objects.link(ob)
        ob.matrix_world = Matrix.Translation(Vector(point)) @ rotation
        mesh.materials.append(mat)
    for kind in ["perspective", "orthographic"]:
        cam.matrix_world = Matrix.Translation(Vector(spec["camera_m"])) @ rotation
        cam.data.type = "PERSP" if kind == "perspective" else "ORTHO"
        cam.data.sensor_fit = "HORIZONTAL"
        cam.data.lens = (
            cam.data.sensor_width / 2 / math.tan(math.radians(spec["hfov"] / 2))
        )
        cam.data.ortho_scale = spec["ortho_width_m"]
        for variant in ["", "_repeat", "_offset", "_restored"]:
            if variant == "_offset":
                cam.location.x += 0.22
                cam.data.shift_y = 0.034
            if variant == "_restored":
                adapter.restore(s, folder / (kind + ".png"))
            bpy.context.view_layer.update()
            png = folder / (kind + variant + ".png")
            meta = adapter.snapshot(
                s,
                scene_id=spec["name"],
                take=folder.name + "-" + png.stem,
                seconds=0.0,
                conditions={
                    "light": "emission",
                    "exposure": s.view_settings.exposure,
                    "post": s.view_settings.view_transform,
                    "warmup": 0,
                    "lod": None,
                },
                objects=ids,
            )
            s.render.filepath = str(png)
            bpy.ops.render.render(write_still=True)
            frame.save(png, meta)
    print("CAPTURE_OK", folder.name)


main(Path(sys.argv[sys.argv.index("--") + 1]))
