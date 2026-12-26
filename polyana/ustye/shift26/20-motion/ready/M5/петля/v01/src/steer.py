"""One-factor sweep: strong inward turn of the head, trial against posed tube surfaces."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from contact import *
rig.animation_data.action=bpy.data.actions['M5_Loop']
for f in [62,75,82,89,96,103,109,114,120,125,133,141,148,155,162,171]:
    scene.frame_set(f+1)
    mesh=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v=[p.co.copy() for p in mesh.vertices]
    wide,k,nod,gape=state('Loop',f/192)
    pts,angles,_=path(wide,k,nod)
    center=pts[-1]
    body,_=tree(v,['body'])
    limits=[]
    for degree in range(0,81,10):
        rot=around(center,Q(Z,-radians(degree)))
        verts=v[:]
        for j in ('horn.R','horn.L'):
            start=labels[j]['point'];end=labels[j]['point_end']
            for i in range(start,end):verts[i]=rot@v[i]
        jaws,_=tree(verts,['horn.R','horn.L'])
        hits=body.overlap(jaws)
        if not hits or min(int(a/26) for a,b in hits)>=173:limits.append(degree)
    print(f,round(k,3),round(gape,3),max(limits,default=0))
