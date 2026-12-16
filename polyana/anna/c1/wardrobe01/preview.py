from pathlib import Path
import bpy as b, math
from mathutils import Vector

w = Path(__file__).parent


def cam(sc, tag, x, z, size, width, height, angle=0, tex=True):
    ca = b.data.cameras.new(tag)
    ob = b.data.objects.new(tag, ca)
    sc.collection.objects.link(ob)
    ca.type = "ORTHO"
    ca.ortho_scale = size
    ca.clip_end = 5000
    ca.clip_start = 0.001
    ob.location = (
        Vector((x, 0, z)) + Vector((math.sin(angle), -math.cos(angle), 0)) * size * 3
    )
    ob.rotation_euler = (math.pi / 2, 0, angle)
    sc.camera = ob
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "TEXTURE" if tex else "MATERIAL"
    sc.display.shading.show_cavity = True
    sc.display.shading.cavity_type = "BOTH"
    sc.display.render_aa = "8"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = True
    sc.render.filepath = str(w / (tag + ".png"))
    b.ops.render.render(write_still=True)


if __name__ == "__main__" and "justcam" not in globals():
    b.ops.wm.open_mainfile(filepath=str(w / "anna8k.blend"), load_ui=False)
    sc = b.context.scene
    o = b.data.objects["Anna8K_Body"]
    for a in sc.objects:
        a.hide_render = a != o
    for m in o.data.materials:
        m.node_tree.nodes.active = next(
            x for x in m.node_tree.nodes if x.type == "TEX_IMAGE"
        )
    print(o.data.uv_layers.active.name)
    cam(sc, "source", 0, 0.81, 1.72, 640, 1300)
    cam(sc, "profile", 0, 0.81, 1.72, 480, 1300, math.pi / 2)
