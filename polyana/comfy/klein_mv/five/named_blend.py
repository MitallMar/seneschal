"""Blender background. Save an editable, packed file per asset, then verify it."""
from pathlib import Path
import bpy,sys,json,struct
import numpy as np

def face_counts(path):
    buf=path.read_bytes()
    size=struct.unpack_from("<I",buf,12)[0]
    doc=json.loads(buf[20:20+size])
    primitive,=doc["meshes"][0]["primitives"]
    a=doc["accessors"][primitive["indices"]]
    v=doc["bufferViews"][a["bufferView"]]
    start=28+size+v.get("byteOffset",0)+a.get("byteOffset",0)
    faces=np.frombuffer(buf,dtype={5123:"<u2",5125:"<u4"}[a["componentType"]],
                        count=a["count"],offset=start).reshape(-1,3)
    return len(faces),len(np.unique(np.sort(faces,axis=1),axis=0))
root=Path(sys.argv[-1]).resolve()
for directory in sorted(p.parent for p in root.rglob("asset.json")):
    asset=json.loads((directory/"asset.json").read_text(encoding="utf-8"))
    key=asset['asset_id']
    assert key==directory.name or (directory.name=="two_views" and key==directory.parent.name+"_pair")
    dest=directory/(key+".blend")
    if not dest.exists():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        assert bpy.ops.import_scene.gltf(filepath=str(directory/(key+".glb")))=={"FINISHED"}
        mesh,=[x for x in bpy.context.scene.objects if x.type=="MESH"]
        mesh.name=mesh.data.name=key
        mesh['asset_id']=key
        mesh['item_name']=asset['name']
        mesh['status']='draft'
        mesh['review']=asset['review']
        mesh['source_id']=asset['source_id']
        for i,m in enumerate(mesh.data.materials):
            m.name=key+"_PBR_"+str(i)
        bpy.context.scene.name=key
        text=bpy.data.texts.new("README")
        text.write(asset["name"]+"\n"+asset["review"]+"\n\n"+asset["prompt"]+"\n\n"+"\n".join(asset["criteria"]))
        bpy.context.view_layer.update()
        from mathutils import Vector
        center=sum((mesh.matrix_world@Vector(v) for v in mesh.bound_box),Vector())/8
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=="VIEW_3D":
                    v=area.spaces.active
                    v.overlay.show_overlays=False
                    v.shading.type='SOLID'
                    v.shading.light='STUDIO'
                    v.shading.color_type='TEXTURE'
                    v.shading.studio_light='paint.sl'
                    v.region_3d.view_distance=max(mesh.dimensions)*1.95
                    v.region_3d.view_location=center
                    v.region_3d.view_rotation=Vector((-.38,1,-.22)).to_track_quat("-Z","Y")
                    v.region_3d.view_perspective="ORTHO"
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(dest))
    bpy.ops.wm.open_mainfile(filepath=str(dest))
    mesh,=[x for x in bpy.context.scene.objects if x.type=="MESH"]
    assert mesh.name==mesh['asset_id']==key and mesh.data.uv_layers and mesh.data.materials
    original,unique=face_counts(directory/(key+".glb"))
    assert original==asset["mesh"]["triangles"] and len(mesh.data.polygons)==unique
    print("INDEX_DUPLICATES", key, original-unique)
    maps=[n.image for m in mesh.data.materials for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
    assert len(set(maps))>=3 and all(i.packed_file and min(i.size)>0 for i in maps)
    print("READY",key,len(mesh.data.polygons),len(set(maps)))
