"""F01 adult silhouette, projection tests independent of illumination. Godot +Z corresponds to Blender -Y."""
from pathlib import Path
import bpy,sys,json
from math import *
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree as BVH
out=Path(bpy.data.filepath).parent
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
rig.animation_data.action=bpy.data.actions['K01_Ambush']
ob=next(o for o in bpy.context.scene.objects if o.type=='MESH')
pats=json.loads((out/'atlas.json').read_text())
names=[p['label'] for p in pats for row in range(p['face'],p['face_end'])]
faces=[tuple(f.vertices) for f in ob.data.polygons]
report={}
for fr in (1,22,43,58):
    bpy.context.scene.frame_set(fr)
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    verts=[p.co*1.5 for p in ev.data.vertices]
    t=BVH.FromPolygons(verts,faces)
    teeth=[i for i,n in enumerate(names) if n.startswith('tooth.')]
    tip=next(p for p in pats if p['label']=='palm.R')['point_end']-1
    view={}
    for angle in (0,90,180,270):
        for height,pitch in [(78,49),(35,54)]:
            v=V((sin(radians(angle))*cos(radians(pitch)),-cos(radians(angle))*cos(radians(pitch)),sin(radians(pitch))))
            right=V((cos(radians(angle)),sin(radians(angle)),0))
            up=v.cross(right).normalized()
            ratio=height/1.75
            coords=[(p.dot(right)*ratio,p.dot(up)*ratio) for p in verts]
            def size(seq):return round(max(seq)-min(seq),3)
            shown=0
            area=0
            for i in teeth:
                points=[verts[k] for k in faces[i]]
                center=sum(points,V((0,0,0)))/len(points)
                if t.ray_cast(center+v*5,-v,6)[2]!=i:continue
                shown+=1
                for a,b in zip(points[1:-1],points[2:]):
                    area+=.5*abs((a-points[0]).cross(b-points[0]).dot(v))*ratio**2
            view[f'{angle}_{height}']=dict(visible_tooth_faces=shown,total_tooth_faces=len(teeth),tooth_area_px2=round(area,3),tip_px=coords[tip],bounds_px=[size(list(c)) for c in zip(*coords)])
    report[str(fr)]=view
for k in report['1']:
    a=report['1'][k];b=report['22'][k];c=report['43'][k]
    print(k,'teeth area',a['tooth_area_px2'],b['tooth_area_px2'],'tip flight',round(dist(a['tip_px'],b['tip_px']),2),round(dist(b['tip_px'],c['tip_px']),2))
(out/'outline.json').write_text(json.dumps(report,indent=2))
