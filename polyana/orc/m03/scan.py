"""Capture the unchanged Smart 1 surface and source UV order in Blender."""

import bpy
import numpy as np

o = next(i for i in bpy.context.scene.objects if i.type == "MESH")
m = o.data


def array(seq, attr, n, typ=np.float32):
    a = np.empty(len(seq) * n, typ)
    seq.foreach_get(attr, a)
    return a.reshape(-1, n)


def capture():
    m.calc_loop_triangles()
    assert len(m.uv_layers) == 1 and len(m.vertices) == 26756
    return dict(
        co=array(m.vertices, "co", 3),
        loops=array(m.loops, "vertex_index", 1, np.int32),
        start=array(m.polygons, "loop_start", 1, np.int32),
        uv=array(m.uv_layers.active.data, "uv", 2),
        tri=array(m.loop_triangles, "vertices", 3, np.int32),
        edges=array(m.edges, "vertices", 2, np.int32),
        matrix=np.array(o.matrix_world),
    )


if __name__ == "__main__":
    a = capture()
    np.savez("base.npz", **a)
    print(m.uv_layers.active.name)
    mat = m.materials[0]
    for n in mat.node_tree.nodes:
        for i in n.inputs:
            if i.is_linked:
                print(n.name, i.name, i.links[0].from_node.name)
        if n.type == "TEX_IMAGE":
            print(n.name, n.image.name, n.image.colorspace_settings.name)
    print("bounds", (a["co"] * 300).min(0), (a["co"] * 300).max(0))
