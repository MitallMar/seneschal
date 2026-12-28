"""Broad-phase boxes and exact triangle checks using Blender BVH. No scene writes."""
from pathlib import Path
import sys
import json,itertools
import numpy as np
from mathutils.bvhtree import BVHTree as BVH

def test(root,stride):
    meta=json.loads((root/'collision.json').read_text())
    packets=np.load(root/'solids.npz')
    mesh={}
    for i in range(1,34):
        mesh[i]=(packets['v'+str(i)],packets['f'+str(i)].tolist())
    parent=meta['parent']
    names=meta['names']
    report={}
    for role in meta['clips']:
        poses=packets['m'+role]
        touching={}
        free={}
        tips={}
        for tick in sorted(set(range(0,len(poses),stride))|{len(poses)-1}):
            pos=poses[tick]
            low=np.full((34,3),1.e4)
            high=-low.copy()
            shapes={}
            for i,(v,f) in mesh.items():
                points=v@pos[i,:3,:3].T+pos[i,:3,3]
                low[i],high[i]=points.min(0),points.max(0)
                shapes[i]=BVH.FromPolygons(points.tolist(),f,all_triangles=True)
            test=(low[:,None]<=high[None]).all(2)
            for i,j in itertools.combinations(mesh,2):
                direct=(parent[j]==i)
                if not direct and not (test[i,j] and test[j,i]):continue
                pairs=shapes[i].overlap(shapes[j])
                if direct and pairs:
                    if names[j].startswith('finger.'):
                        # Track how far from the hinge adjacent volumes make contact.
                        joints=packets['heads']
                        hand=joints[j]@pos[j,:3,:3].T+pos[j,:3,3]
                        v,tri=mesh[j]
                        q=v[np.asarray([tri[x[1]] for x in pairs])]
                        p=q@pos[j,:3,:3].T+pos[j,:3,3]
                        radius=np.linalg.norm(p.mean(1)-hand,axis=-1).max()
                        if radius>tips.get(names[j],[0])[0]:tips[names[j]]=[float(radius),tick]
                    continue
                if not direct and not pairs:continue
                dst=free if direct else touching
                label=names[i]+'/'+names[j]
                dst.setdefault(label,[]).append([tick,len(pairs)])
        report[role]=dict(checks=len(range(0,len(poses),stride))+int((len(poses)-1)%stride!=0),cross=touching,detached=free,hinge=tips)
    (root/('interference%d.json'%stride)).write_text(json.dumps(report,indent=1))
    print(root.name,'contact frames',sum(x['checks'] for x in report.values()),'issues',
          [(k,list(v['cross']),list(v['detached'])) for k,v in report.items() if v['cross'] or v['detached']],flush=True)

args=sys.argv[sys.argv.index('--')+1:]
for path in args[1:]:test(Path(path),int(args[0]))
