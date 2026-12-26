"""Taran contact and visibility tests in actual evaluated Blender geometry."""
import sys,json,time
from pathlib import Path
from math import *
from mathutils.bvhtree import BVHTree as BVH
from mathutils import Vector as V
sys.path.insert(0,str(Path(__file__).parent))
from check import rig,ob,scene,patches,folder,polys,animal,bpy
def iso(pts,h,p,height):
    theta,phi=radians(h),radians(p)
    u=V((cos(theta),sin(theta),0))
    v=V((-sin(phi)*sin(theta),sin(phi)*cos(theta),cos(phi)))
    uv=[V((u.dot(w),v.dot(w)))*(height/1.75) for w in pts]
    return uv
parts={q['label']:q for q in patches}
face_names=[q['label'] for q in patches for _ in range(q['face'],q['face_end'])]
def group(vs,name):
    q=parts[name]
    return vs[q['point']:q['point_end']]
def graph(vs):
    trees={}
    for name,q in parts.items():
        localfaces=[[v-q['point'] for v in f] for f in polys[q['face']:q['face_end']]]
        trees[name]=BVH.FromPolygons(group(vs,name),localfaces)
    missing=set(trees)-{'hide'};stack=['hide']
    while stack:
        key=stack.pop()
        for other in list(missing):
            if trees[key].overlap(trees[other]):
                missing.remove(other);stack.append(other)
    return sorted(missing)
def moving(vs):
    def combined(names):
        fs=[polys[i] for k in names for i in range(parts[k]['face'],parts[k]['face_end'])]
        return BVH.FromPolygons(vs,fs)
    fore=combined([n for n in parts if any('.'+k in n for k in ['L1','R1']) and n.startswith(('palm','carpus','lower','toe','pad'))])
    rear=combined([n for n in parts if any('.'+k in n for k in ['L2','R2'])])
    chisel=combined(['chisel','jaw','mouth'])
    return len(fore.overlap(rear)),len(fore.overlap(chisel))
def measure():
    report={}
    for clip,count in animal.clips.items():
        rig.animation_data.action=bpy.data.actions[clip]
        rows=[];missing={};cross={};slip=0;contact={}
        for i in range(2*count+1):
            scene.frame_set(1+i//2,subframe=.5*(i%2))
            vs=[v.co.copy() for v in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
            if i%4==0:
                a,b=moving(vs)
                if a or b:cross[str(1+i/2)]=[a,b]
            if i%16==0 or i in [0,count,count*2]:
                loose=graph(vs)
                if loose:missing[str(1+i/2)]=loose
            head=group(vs,'chisel')
            marker=head[0]
            jaw=group(vs,'jaw')
            stance=animal.pose(clip,i/(count*2))[1]
            root=animal.translation(clip,i/(count*2))
            for k in animal.limbs:
                if k not in stance:contact.pop(k,None);continue
                foot=min(group(vs,'palm.'+k),key=lambda p:p.z)+root
                if k not in contact:contact[k]=foot
                else:slip=max(slip,(foot-contact[k]).length)
            rows.append(dict(t=i/120,tip=[marker.x,marker.z,-marker.y],floor=min(p.z for p in vs),
                chisel=min(p.z for p in head),jaw=min(p.z for p in jaw),stance=len(stance),root_z=-root.y))
        report[clip]=dict(rows=rows,loose=missing,crossings=cross,stance_drift_m=slip)
        print(clip,'floor',round(min(r['floor'] for r in rows),5),'chisel',round(min(r['chisel'] for r in rows),5),'mouth',round(min(r['jaw'] for r in rows),5),'first',rows[0]['tip'],'last',rows[-1]['tip'],'slip',slip,'breaks',len(missing),'hits',len(cross))
    (folder/'contact.json').write_text(json.dumps(report,indent=2))
    results={}
    for label,clip,fr in [('idle','Stand',1),('load','Brace',61),('sprint','Ram',78)]:
        rig.animation_data.action=bpy.data.actions['M3_'+clip]
        scene.frame_set(fr)
        vs=[v.co.copy() for v in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
        view={}
        shape=BVH.FromPolygons(vs,polys)
        for heading in [43,133,223,313]:
            for height,pitch in [(78,49),(35,54)]:
                uv=iso(vs,heading,pitch,height)
                extent=[max(p[k] for p in uv)-min(p[k] for p in uv) for k in (0,1)]
                theta,phi=radians(heading),radians(pitch)
                eye=V((sin(theta)*cos(phi),-cos(theta)*cos(phi),sin(phi)))
                area=0
                for i,f in enumerate(polys):
                    if face_names[i]!='chisel':continue
                    center=sum((vs[k] for k in f),V((0,0,0)))/len(f)
                    if shape.ray_cast(center+eye*6,-eye,10)[2]!=i:continue
                    a=uv[f[0]]
                    for j in range(1,len(f)-1):
                        area+=abs((uv[f[j]]-a).cross(uv[f[j+1]]-a))*.5
                view[f'{heading}_{height}']=dict(visible_plate_px2=round(area,1),box_px=[round(v,1) for v in extent],tip_px=list(uv[parts['chisel']['point']]))
        results[label]=view
    (folder/'projection.json').write_text(json.dumps(results,indent=2))
    for k,data in results['idle'].items():
        print('CAM',k,data['box_px'],data['visible_plate_px2'],'->',results['load'][k]['visible_plate_px2'],'tip',round(dist(data['tip_px'],results['load'][k]['tip_px']),2))
measure()
