"""Height test over a 0.29 m interval. Include edge intersections at both cut planes."""
import bpy,numpy as np,json
from pathlib import Path
src=Path(bpy.data.filepath);out=src.parent
mesh=next(o for o in bpy.context.scene.objects if o.type=='MESH')
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
raw=mesh.data;raw.calc_loop_triangles()
tris=np.array([t.vertices[:] for t in raw.loop_triangles],dtype=np.int32)
a0,b0=np.vstack([tris[:,[0,1]],tris[:,[0,2]],tris[:,[1,2]]]).T
records=[]
for i in range(577):
    t=i/120
    if i<=144:
        clip='F02_Duck'
        local=t
        q=min(1,max(0,(t-.4)/.8))
        dz=.18*q*q*(3-2*q)
    elif i<=528:
        clip='F02_Crawl'
        k=(i-145)//96
        u=(i-144-96*k)/96
        local=.8*u
        dz=.18+.21*(k+u*u*(3-2*u))
    else:
        clip='F02_Duck'
        local=1.2+(i-528)/120
        dz=1.02
    rig.animation_data.action=bpy.data.actions[clip]
    fr=round(local*120)
    bpy.context.scene.frame_set(1+fr//4,subframe=fr%4/4)
    data=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v=np.empty((len(data.vertices),3),dtype=np.float32)
    data.vertices.foreach_get('co',v.ravel())
    z=-v[:,1]+dz;h=v[:,2]
    stats=dict(t=t,clip=clip,local=local,dz=dz,back=float(z.min()),front=float(z.max()),height=float(h.max()))
    height=[h[(z>=.42)&(z<=.71)]]
    for plane in [.42,.71]:
        ix=(z[a0]>=plane)!=(z[b0]>=plane)
        a,b=a0[ix],b0[ix]
        height.append(h[a]+(h[b]-h[a])*(plane-z[a])/(z[b]-z[a]))
    within=np.concatenate(height)
    if within.size:
        stats['slab_height']=float(within.max());stats['clearance']=.27-float(within.max())
    records.append(stats)
best=min((e for e in records if 'clearance' in e),key=lambda e:e['clearance'])
result={'slab_z':[.42,.71],'height_m':.27,'worst':best,'samples':records}
print('LOWEST_GAP',best)
assert best['clearance']>.005,best
(out/'passage.json').write_text(json.dumps(result,indent=2))
