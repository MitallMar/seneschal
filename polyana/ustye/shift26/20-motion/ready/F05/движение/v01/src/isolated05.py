"""F05 accessory connectivity and paddle movement. Measure actual wet vertices at 30 mm water level."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree as BVH
sys.path.insert(0,str(Path(__file__).parent))
from fit05 import rig,objects,atlas,names,geom,scene,src
def parts(geometry,name):
    return {p['label']:BVH.FromPolygons(geometry['vs'],geometry['fs'][p['face']:p['face_end']]) for p in atlas[name]}
def inspect(geo,name):
    parts_by_label=parts(geo,name)
    first=next(iter(parts_by_label))
    found={first};stack=[first]
    while stack:
        key=stack.pop()
        for other in set(parts_by_label)-found:
            if parts_by_label[key].overlap(parts_by_label[other]):
                found.add(other);stack.append(other)
    return sorted(set(parts_by_label)-found)
def wetcheck():
    data={}
    for clip,count in [('Wait',48),('Turn',72),('Slap',48)]:
        rig.animation_data.action=bpy.data.actions['F05_'+clip]
        isolated={};wet=[];touch=[];bounds=[]
        for i in range(0,2*count+1):
            scene.frame_set(1+i//2,subframe=(i%2)*.5)
            if i in (0,count,count*2):
                bad={}
                for n in ('Surface','Bridge','Kit_R','Kit_L'):
                    loose=inspect(geom(n),n)
                    if loose:bad[n]=loose
                if bad:isolated[str(1+i/2)]=bad
                for n in names:
                    mesh=objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get()).data
                    bounds.extend(v.co.copy() for v in mesh.vertices)
            p=atlas['Surface'][-1]
            ob=objects['Surface'].evaluated_get(bpy.context.evaluated_depsgraph_get())
            verts=[v.co.copy() for v in ob.data.vertices]
            tail=verts[p['point']:p['point_end']]
            wet.append(dict(frame=1+i*.5,min_z=min(v.z for v in tail),tip=list(tail[-1]),wet=sum(v.z<.03 for v in tail)))
            rear=[p for p in atlas['Surface'] if '.R2' in p['label'] or '.L2' in p['label']]
            base=BVH.FromPolygons(verts,[f.vertices[:] for f in ob.data.polygons[p['face']:p['face_end']]])
            other=BVH.FromPolygons(verts,[f.vertices[:] for patch in rear for f in ob.data.polygons[patch['face']:patch['face_end']]])
            if base.overlap(other):touch.append(1+i*.5)
        limits=[tuple(fn(v[k] for v in bounds) for k in range(3)) for fn in (min,max)]
        print(clip,'detached',isolated,'tail/feet',len(touch),'bounds',limits)
        print('water',min(wet,key=lambda x:x['min_z']),max(wet,key=lambda x:x['min_z']))
        data[clip]=dict(isolated=isolated,tail_leg=touch,wet=wet,bounds=limits)
    (src.parent/'water.json').write_text(json.dumps(data,indent=2))
if __name__=='__main__':wetcheck()
