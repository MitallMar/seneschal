"""Transcode a local Tripo GLB for Godot and verify its counts. No fitting or mesh changes."""
from pathlib import Path
import bpy,sys,json,struct
inp,dest=[Path(t).resolve() for t in sys.argv[sys.argv.index('--')+1:][:2]]
assert dest!=inp
dest.parent.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def header(p):
    with p.open('rb') as f:
        assert f.read(4)==b'glTF'
        f.seek(12)
        length,kind=struct.unpack('<II',f.read(8))
        return json.loads(f.read(length))
def counts(h):
    return sum(h['accessors'][prim['indices']]['count']//3 for m in h['meshes'] for prim in m['primitives'])
assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(inp))
print('nodes',len(bpy.context.scene.objects),'images',[(im.name,tuple(im.size)) for im in bpy.data.images])
assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_animations=False,export_cameras=False,export_materials='EXPORT',export_yup=True,export_image_format='AUTO')
a,b=header(inp),header(dest)
assert counts(a)==counts(b)
assert not set(b.get('extensionsRequired',[])).intersection({'EXT_meshopt_compression','KHR_mesh_quantization'})
print('PLAIN_OK',inp.name,counts(b),len(a.get('images',[])),len(b.get('images',[])),len(b['meshes']))
