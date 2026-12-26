"""M5 loop tests: anchorage, cranial collision, full tubular surface self-overlap, access to the centre."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree as BVH
sys.path.insert(0,str(Path(__file__).parent))
from coil import *
from check import rig,ob,scene,patches,folder,polys,animal
from collections import Counter
import numpy as np
labels={p['label']:p for p in patches}
def sub(v,n):
    p=labels[n]
    return v[p['point']:p['point_end']]
def tree(v,keys):
    f=[polys[i] for k in keys for i in range(labels[k]['face'],labels[k]['face_end'])]
    return BVH.FromPolygons(v,f),f
def cylinder(r=.19,h=.475,n=36):
    vv=[V((r*cos(tau*i/n),r*sin(tau*i/n),z)) for z in [0,h] for i in range(n)]
    faces=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    return BVH.FromPolygons(vv,faces)
control_foot=cylinder()
def evaluate(clip,count):
    rig.animation_data.action=bpy.data.actions[clip]
    rows=[]
    for i in range(count+1):
        scene.frame_set(1+i)
        mesh=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        vs=[p.co.copy() for p in mesh.vertices]
        u=i/count
        pts,angles,mats=path(*state(clip,u)[:3])
        tipr,tipl=(sub(vs,'horn.'+side)[-1] for side in ['R','L'])
        gap=(tipr-tipl).length
        links=[(a-b).length for a,b in zip(pts,pts[1:])]
        body=sub(vs,'body')
        hold=min(sub(vs,'holdfast'),key=lambda p:p.z)
        r=dict(t=i/60,anchor_mm=(hold-T).length*1000,tip_gap=gap,head=list(pts[-1]),tip_R=list(tipr),tip_L=list(tipl),
             link_error_mm=max(abs(v-STEP) for v in links)*1000,body_floor=min(p.z for p in body),
             bore_m=2*min(math.hypot(p.x,p.y) for p in body if p.z<.47),
             max_z=max(p.z for p in vs))
        if i>=0:
            bodytree,bf=tree(vs,['body'])
            htree,hf=tree(vs,['horn.R','horn.L'])
            tr,_=tree(vs,['horn.R'])
            tl,_=tree(vs,['horn.L'])
            intersections=bodytree.overlap(htree)
            r['body_horn']=len([(a,b) for a,b in intersections if int(a/26)<173])
            r['seated_horn']=len(intersections)-r['body_horn']
            r['horn_horn']=len(tr.overlap(tl))
            r['self']=len([(a,b) for a,b in bodytree.overlap(bodytree) if a<b and not set(bf[a]).intersection(bf[b])])
            if r['body_horn']:
                r['horn_rows']=sorted(set(int(b/26) for b,h in bodytree.overlap(htree)))
            r['head_join']=len(bodytree.overlap(tree(vs,['hood'])[0]))
            r['control_foot_body']=len(bodytree.overlap(control_foot))
            r['control_foot_horn']=len(htree.overlap(control_foot))
            r['full_bounds']=[[round(fn(p[ix] for p in vs),6) for ix in range(3)] for fn in (min,max)]
        rows.append(r)
    print(clip,'floor',min(r['body_floor'] for r in rows),'anchor_mm',max(r['anchor_mm'] for r in rows),'min/max aperture',min(r['bore_m'] for r in rows),max(r['bore_m'] for r in rows))
    for k in ('self','body_horn','horn_horn','head_join'):
        vals=[r for r in rows if k in r and bool(r[k])!=(k=='head_join')]
        if vals:
            q=max(vals,key=lambda r:r[k])
            print(k,len(vals),vals[0]['t'],vals[-1]['t'],'worst',q['t'],q[k],'location',q.get('horn_rows',[]))
    print('control radius 0.19',max(r['control_foot_body'] for r in rows),max(r['control_foot_horn'] for r in rows))
    return rows
if __name__=='__main__':
    data={clip:evaluate(clip,count) for clip,count in animal.clips.items()}
    (folder/'contact.json').write_text(json.dumps(data,indent=2))
