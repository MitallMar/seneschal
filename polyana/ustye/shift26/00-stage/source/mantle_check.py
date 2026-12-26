import bpy,json,sys
from pathlib import Path
from mathutils import Vector
sc=bpy.context.scene
rig=bpy.data.objects['M4_Rig'];body=bpy.data.objects['M4_Foil']
test={}
for clip,last in [('M4_Wait',61),('M4_Cover',97)]:
    rig.animation_data.action=bpy.data.actions[clip]
    rows=[]
    for i in range(2,last*2+1):
        sc.frame_set(i//2,subframe=(i%2)*.5)
        mesh=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        points=[v.co.copy() for v in mesh.vertices]
        xs,ys,zs=zip(*points)
        rows.append([i/2,min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)])
    test[clip]=rows
    print('QA',clip,'low',min(rows,key=lambda a:a[5]),'max',max(rows,key=lambda a:a[6]),'span',max(a[2]-a[1] for a in rows))
Path(sys.argv[-1]).write_text(json.dumps(test))
