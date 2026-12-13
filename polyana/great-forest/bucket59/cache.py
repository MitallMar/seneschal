"""Blender 5.2, фоновый экспорт, без открытия пользовательской сцены."""
import bpy
import sys
import numpy as np
from pathlib import Path
out=Path(sys.argv[-1])
data=np.load(out/'mesh.npz')
verts=data['v'].copy()
# Alembic Y-up. Пишем (X, -Y, Z) в Blender в сантиметрах.
verts[:,:,1]*=-1
faces=data['f'][:,::-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=int(data['fps'])
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=.01
sc.frame_start=0
sc.frame_end=len(verts)-1
mesh=bpy.data.meshes.new('Bucket')
mesh.from_pydata(verts[0].tolist(),[],faces.tolist())
mesh.update()
mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
obj=bpy.data.objects.new('Water',mesh)
sc.collection.objects.link(obj)
def frame(sc,*_):
    mesh.vertices.foreach_set('co',verts[max(0,min(sc.frame_current,sc.frame_end))].ravel())
    mesh.update()
bpy.app.handlers.frame_change_pre.append(frame)
# Обеспечить выборку вершин и на неизменной топологии.
obj.modifiers.new('Samples','TRIANGULATE')
file=str(out/'GC_BucketImpact.abc')
bpy.ops.wm.alembic_export(filepath=file,start=0,end=sc.frame_end,uvs=False,normals=True,flatten=True,as_background_job=False)
bpy.app.handlers.frame_change_pre.remove(frame)
bpy.data.objects.remove(obj,do_unlink=True)
bpy.ops.wm.alembic_import(filepath=file,as_background_job=False,set_frame_range=False)
for f in [0,36,39,44,55,94,179]:
    sc.frame_set(f)
    deps=bpy.context.evaluated_depsgraph_get()
    copy=list(sc.objects)[0].evaluated_get(deps)
    v=np.empty_like(verts[f])
    copy.data.vertices.foreach_get('co',v.ravel())
    diff=np.linalg.norm(v-verts[f],axis=1)*10
    print('roundtrip',f,np.percentile(diff,[50,95,100]),v[:,2].max())
    assert diff.max()<.01
print('ALEMBIC_OK')
