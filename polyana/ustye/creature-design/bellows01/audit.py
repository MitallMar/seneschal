"""Audit the re-opened animation, solver array and subdivided meshes separately."""
import sys,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from sac import *
from review import BVHTree,bvh_hits

def tree(ob,dg):return BVHTree.FromObject(ob,dg,deform=True,cage=False)
def raw_and_smooth(s,root,trial,frames,detail):
    ref=np.load(root/trial/'solution.npz')
    n,m=int(ref['n']),int(ref['m'])
    rest=surface(n,m)
    fs=face_list(n,m)
    tri=tris(fs)
    poses={'A':manual(n,m),'B':ref['xyz']}
    geom={ob['Panel']:ob for ob in s.objects if 'Panel' in ob and ob.data.shape_keys}
    fixed=[o for o in s.objects if o.get('Panel')=='A' and o!=geom['A']]
    for o in geom.values():o.modifiers[0].levels=0
    start=time.perf_counter()
    reports=[]
    for f in frames:
        i=int(f)
        s.frame_set(i+1,subframe=float(f-i))
        dg=bpy.context.evaluated_depsgraph_get()
        for key,o in geom.items():
            ob=o.evaluated_get(dg)
            xyz=verts(ob.data).astype(float)
            assert len(xyz)==len(rest)
            e=metrics(xyz,tri)
            e.update(frame=f,object=key,
                socket=float(np.linalg.norm(xyz[:n]-rest[:n],axis=1).max()),
                error=float(np.linalg.norm(xyz-((1-f+i)*poses[key][i]+(f-i)*poses[key][min(i+1,END)]),axis=1).max()),
                crossings=len(bvh_hits(xyz,fs)),behind=float((xyz[:-2]@D).min()))
            reports.append(e)
    print('raw',len(reports),'max mismatch',max(r['error'] for r in reports),'hits',sum(r['crossings'] for r in reports),flush=True)
    for o in geom.values():o.modifiers[0].levels=detail
    dg=bpy.context.evaluated_depsgraph_get()
    body=[(o.name.split(' |')[0],tree(o,dg)) for o in fixed]
    for j,f in enumerate(frames):
        s.frame_set(int(f)+1,subframe=float(f-int(f)))
        dg=bpy.context.evaluated_depsgraph_get()
        for k,(key,o) in enumerate(geom.items()):
            r=reports[2*j+k]
            assert (r['object'],r['frame'])==(key,f)
            t=tree(o,dg)
            r['intersect']={name:len(t.overlap(h)) for name,h in body}
            r['self']=len(t.overlap(t))
            if r['self']:
                polys=o.evaluated_get(dg).data.polygons
                r['self']=sum(1 for i,jj in t.overlap(t) if i<jj and
                    not set(polys[i].vertices[:]).intersection(polys[jj].vertices[:]))
            arr=verts(o.evaluated_get(dg).data)
            r['display_max']=float(np.max(arr@D))
        if j%40==0:print('at',f,'elapsed',round(time.perf_counter()-start,1),flush=True)
    return reports
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    root=Path(args[0]);trial=args[1];detail=int(args[2])
    s=bpy.context.scene
    dest=Path(bpy.data.filepath).parent
    sample=[0,38,120,145,153,158,162,165,168,173,184,199,230,270] if len(args)>3 else list(range(END+1))
    if 'half' in args:sample=[i+.5 for i in range(120,225)]
    results=raw_and_smooth(s,root,trial,sample,detail)
    for k in ('A','B'):
        z=[r for r in results if r['object']==k]
        print(k,'max', {name:max(d[name] for d in z) for name in ['socket','error','crossings','self']},
           'hits',{name:max(d['intersect'][name] for d in z)for name in z[0]['intersect']},
           'end points', [round(r['display_max'],4)for r in z if r['frame'] in [0,145,173,270]],flush=True)
    (dest/('audit%d-%d.json'%(detail,len(sample)))).write_text(json.dumps(results))
