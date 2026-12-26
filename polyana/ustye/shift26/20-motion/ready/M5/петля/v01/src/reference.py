"""Read the package blend and save a higher density control copy. No external files required."""
import bpy,json,sys
from pathlib import Path
src=Path(bpy.data.filepath)
folder=src.parent
assert not (folder/'READY.md').exists()
mesh=next(o for o in bpy.context.scene.objects if o.type=='MESH' and o.name==src.stem+'_Surface')
data=mesh.data
snapshot={'verts':[list(v.co) for v in data.vertices],'faces':[list(p.vertices) for p in data.polygons]}
(folder/'silhouette.json').write_text(json.dumps(snapshot))
sub=mesh.modifiers.new('Control detail','SUBSURF')
sub.subdivision_type='CATMULL_CLARK'
sub.levels=1;sub.render_levels=1
sub.show_only_control_edges=False
mesh.modifiers.move(len(mesh.modifiers)-1,0)
dg=bpy.context.evaluated_depsgraph_get()
dg.update()
m=mesh.evaluated_get(dg).data
print('CONTROL_MESH',len(m.vertices),len(m.polygons),sum(len(f.vertices)-2 for f in m.polygons))
bpy.ops.wm.save_as_mainfile(filepath=str(folder/(src.stem+'_dense.blend')),compress=True)
