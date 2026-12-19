"""Read the .blend and round-trip the exported glTF into a clean runtime scene."""
import bpy, sys, json
from pathlib import Path
from mathutils.kdtree import KDTree

file=Path(bpy.data.filepath)
mesh=bpy.data.objects['T8 | Тягун'].data
reference={key.name:[p.co.copy() for p in key.data] for key in mesh.shape_keys.key_blocks}
n=len(mesh.vertices)
triangles=sum(len(f.vertices)-2 for f in mesh.polygons)
tree=KDTree(n)
for i,p in enumerate(reference['Basis']):tree.insert(p,i)
tree.balance()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(file.with_suffix('.glb')))
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len(objects)==1
obj=objects[0]
mesh=obj.data
names=[k.name for k in mesh.shape_keys.key_blocks]
assert list(reference)[1:]==names[1:] and len(names)==3
assert len(mesh.uv_layers)==1 and len(mesh.color_attributes)>=1
assert len(mesh.polygons)==triangles
report=dict(vertices_glb=len(mesh.vertices),triangles=triangles,materials=len(mesh.materials),keys=names,targets=[])
# Multiple normals/UV islands may split a vertex. Resolve ties by the closest target.
ids=[set() for _ in names]
tol=3e-6
base=mesh.shape_keys.key_blocks[0]
errors=[0.0]*len(names)
for i,p in enumerate(base.data):
    q=obj.matrix_world @ p.co
    matches=tree.find_range(q,tol)
    assert matches, ('Missing position',i)
    actual=[obj.matrix_world @ k.data[i].co for k in mesh.shape_keys.key_blocks]
    best=None
    for _,index,dist in matches:
        err=[(ref[index]-x).length for ref,x in zip(reference.values(),actual)]
        if best is None or max(err)<max(best):best=err
    for j,e in enumerate(best):
        assert e<tol,(i,j,e)
        errors[j]=max(errors[j],e)
        for _,k,_ in matches:ids[j].add(k)
assert all(len(s)==n for s in ids)
report.update(max_error_m=errors,source_vertices=n)
print('ROUNDTRIP',report)
if '--' in sys.argv:
    Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(report,indent=2),encoding='utf-8')
