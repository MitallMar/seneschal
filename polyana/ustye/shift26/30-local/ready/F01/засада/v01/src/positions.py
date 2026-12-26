from pathlib import Path
import bpy,sys,numpy as np
p=Path(sys.argv[-2])
d=Path(sys.argv[-1]);d.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=30
bpy.ops.import_scene.gltf(filepath=str(p))
rig=bpy.data.objects['F01_Rig']
ob=bpy.data.objects['F01_Surface']
rig.animation_data.action=bpy.data.actions['F01_Sweep']
for frame in [0,19,32]:
    s.frame_set(frame)
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.data;m.calc_loop_triangles()
    pts=np.array([ev.matrix_world@v.co for v in m.vertices],dtype='f4')
    uv=np.array([p.uv[:] for p in m.uv_layers.active.data],dtype='f4')
    uv[:,1]=1-uv[:,1]
    faces=np.array([t.vertices[:] for t in m.loop_triangles]);loops=np.array([t.loops[:] for t in m.loop_triangles])
    np.savez(d/f'f{frame}.npz',v=pts[faces],uv=uv[loops])
    print(frame,len(faces))
