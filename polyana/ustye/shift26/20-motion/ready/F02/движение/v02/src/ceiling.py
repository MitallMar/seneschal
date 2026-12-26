"""F02 profile at a fixed 0.27 m ceiling, including intersections of triangle edges."""
import bpy,numpy as np,json
from pathlib import Path
src=Path(bpy.data.filepath);out=src.parent
mesh=next(o for o in bpy.context.scene.objects if o.type=='MESH')
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
raw=mesh.data;raw.calc_loop_triangles()
tris=np.array([t.vertices[:] for t in raw.loop_triangles],dtype=np.int32)
a0,b0=np.vstack([tris[:,[0,1]],tris[:,[0,2]],tris[:,[1,2]]]).T
rig.animation_data.action=bpy.data.actions['F02_Duck']
events=[]
for i in range(193):
    t=i/120
    bpy.context.scene.frame_set(1+i//4,subframe=i%4/4)
    data=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v=np.empty((len(data.vertices),3),dtype=np.float32)
    data.vertices.foreach_get('co',v.ravel())
    u=min(1,max(0,(t-.4)/.8))
    dz=.18*u*u*(3-2*u)
    z=-v[:,1];h=v[:,2]
    stats=dict(t=t,dz=dz,back=float(z.min()),front=float(z.max()),height=float(h.max()))
    if h.max()>=.27:
        ix=(h[a0]>=.27)!=(h[b0]>=.27)
        a,b=a0[ix],b0[ix]
        cut=z[a]+(z[b]-z[a])*(.27-h[a])/(h[b]-h[a])
        top=np.concatenate((cut,z[h>=.27]))
        stats.update(top_front=float(top.max())+dz,top_back=float(top.min())+dz)
    events.append(stats)
print('0.4-1.2',min(e['back'] for e in events[48:145]),max(e['front'] for e in events[48:145]))
print('frontmost when high',max((e['top_front'],e['t']) for e in events if 'top_front' in e))
for e in events[::24]:print(e)
(out/'ceiling.json').write_text(json.dumps(events,indent=2))
