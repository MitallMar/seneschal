from pathlib import Path

w = Path(__file__).parent
import bpy as b, bmesh, json

data = {}
for path in sorted((w / "other").glob("*/*.fbx")):
    b.ops.wm.read_factory_settings(use_empty=True)
    b.ops.import_scene.fbx(filepath=str(path), use_anim=False, use_image_search=False)
    row = []
    for obj in b.context.scene.objects:
        if obj.type != "MESH":
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        todo = set(bm.verts)
        groups = []
        while todo:
            s = [todo.pop()]
            for v in s:
                for e in v.link_edges:
                    x = e.other_vert(v)
                    if x in todo:
                        s.append(x)
                        todo.remove(x)
            groups.append(len(s))
        row.append(
            [
                len(bm.verts),
                len(obj.data.uv_layers),
                len(obj.data.materials),
                len(groups),
                sorted(groups, reverse=True)[:6],
            ]
        )
        bm.free()
    data[path.name] = row
    print(path.name, row[:7])
(w / "sources.json").write_text(json.dumps(data))
