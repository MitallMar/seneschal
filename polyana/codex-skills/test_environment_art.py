"""Run inside Blender with --factory-startup --disable-autoexec --python-exit-code 1."""
from pathlib import Path
from contextlib import redirect_stderr
import io
import tempfile
import json
import runpy
import sys
import bpy

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Run on a fresh factory scene in background mode")

scripts = Path(__file__).resolve().parent / "packages/environment-art-pipeline/scripts"
scene = bpy.context.scene
cube = scene.objects["Cube"]
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.01
cube.scale = (1, 2, 0.5)
bpy.context.view_layer.update()


def check(script, name, *args, error=None):
    target = tmp / name
    argv = sys.argv
    try:
        sys.argv = ["blender", "--", "--out", str(target), *args]
        runpy.run_path(str(scripts / (script + ".py")))
    except (RuntimeError, ValueError, FileExistsError, SystemExit) as exc:
        if not error or not isinstance(exc, error):
            raise
    else:
        assert not error, name
    finally:
        sys.argv = argv
    if target.is_file():
        return json.loads(target.read_text(encoding="utf-8"))


with tempfile.TemporaryDirectory() as temp:
    tmp = Path(temp)
    geo, mat = "geometry_qa", "material_qa"
    r = check(geo, "box", "--scene", "--closed", "--max-tris", "12")
    assert r["triangles"] == 12
    assert max(abs(x - y) for x, y in zip(r["dimensions_world_mm"], [20, 40, 10])) < 0.00001
    assert check(geo, "box", "--scene", error=FileExistsError) == r
    r = check(geo, "limit", "--scene", "--max-tris", "11", error=RuntimeError)
    assert r["issues"] == [["total", "over_budget"]]
    check(geo, "missing", "--collection", "absent", error=ValueError)
    material = cube.active_material.copy()
    cube.data.materials.clear()
    r = check(mat, "missing_slot", "--scene", error=RuntimeError)
    assert r["issues"] == [["Cube", "empty_used_slot", 0]]
    cube.data.materials.append(material)
    tree = material.node_tree
    tex = tree.nodes.new("ShaderNodeTexImage")
    tree.links.new(tex.outputs["Color"], tree.nodes.get("Principled BSDF").inputs["Base Color"])
    r = check(mat, "empty_image", "--scene", error=RuntimeError)
    assert r["issues"][0][1] == "unassigned_image"
    tex.image = bpy.data.images.new("Test", width=4, height=4)
    assert not check(mat, "ok", "--scene")["issues"]
    cube.data.uv_layers.remove(cube.data.uv_layers[0])
    cube.data.update()
    bpy.context.view_layer.update()
    r = check(mat, "uv", "--scene", error=RuntimeError)
    assert r["issues"][0][1] == "implicit_uv_unavailable"
    cloth = bpy.data.collections.new("Cloth")
    scene.collection.children.link(cloth)
    mesh = bpy.data.meshes.new("sheet")
    mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    cloth.objects.link(bpy.data.objects.new("Test", mesh))
    bpy.context.view_layer.update()
    scope = ["--collection", "Cloth"]
    r = check(geo, "fabric", *scope)
    assert r["meshes"] == 1 and r["objects"][0]["boundary_edges"] == 3
    r = check(geo, "open", *scope, "--closed", error=RuntimeError)
    assert r["issues"][0][1] == "closed_surface_check"
    mesh.vertices[2].co = mesh.vertices[1].co
    mesh.update()
    bpy.context.view_layer.update()
    r = check(geo, "collapsed", *scope, error=RuntimeError)
    assert r["objects"][0]["zero_area"] == 1
    # 32 spans, 9 coincident points per ring, just like the collapsed cord.
    mesh.clear_geometry()
    points = [(i, i * i, 0) for i in range(33) for _ in range(9)]
    quads = []
    for i in range(32):
        for j in range(9):
            a, b = 9 * i + j, 9 * i + (j + 1) % 9
            quads.append((a, b, b + 9, a + 9))
    mesh.from_pydata(points, [], quads)
    mesh.update()
    bpy.context.view_layer.update()
    r = check(geo, "collapsed_cord", *scope, error=RuntimeError)
    assert r["objects"][0]["zero_area"] == r["triangles"] == 576
    scene.render.resolution_x = scene.render.resolution_y = 64
    check("render_review", "review", "--camera", "Camera", "--samples", "1",
          "--target", "0", "0", "0")
    manifest = json.loads((tmp / "review/views.json").read_text(encoding="utf-8"))
    row = manifest["views"][0]
    assert abs(row["distance_m"] - scene.camera.location.length * 0.01) < 1e-6
    assert (tmp / "review" / row["file"]).read_bytes().startswith(b"\x89PNG")
    check("render_review", "review", "--camera", "Camera", error=FileExistsError)
    with redirect_stderr(io.StringIO()):
        check("render_review", "absent", "--camera", "absent", error=SystemExit)
    assert not (tmp / "absent").exists()
print("ENVIRONMENT_ART_TESTS_OK")
