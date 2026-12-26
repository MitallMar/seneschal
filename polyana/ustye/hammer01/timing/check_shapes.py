"""Compare actual generated shapes in both directions. Do not equate part counts with equality."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here.parent/'finish'))
import finish
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=False)
    obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    parts={}
    for o in obs:
        m=o.data;m.calc_loop_triangles()
        xyz=np.array([(o.matrix_world@v.co)[:] for v in m.vertices])
        parts[o.name]=xyz[np.array([t.vertices[:] for t in m.loop_triangles])]
    return parts
def delta(a,b):
    bvh=BVHTree.FromPolygons(b.reshape(-1,3).tolist(),np.arange(b.size//3).reshape(-1,3).tolist(),all_triangles=True)
    sample=np.unique(np.vstack((a.reshape((-1,3)),a.mean(axis=1))),axis=0)
    return [1e3*bvh.find_nearest(t)[-1] for t in sample]
def compare(a,b):
    assert set(a)==set(b)
    result={};sample=[]
    for k in a:
        assert len(a[k])==len(b[k])
        ds=delta(a[k],b[k])+delta(b[k],a[k])
        sample+=ds;result[k]=max(ds)
    return dict(samples=len(sample),parts=len(a),maximum_mm=max(sample),p95_mm=float(np.percentile(sample,95)),worst_part=max(result,key=result.get))
args=sys.argv[sys.argv.index('--')+1:];raw,full=map(Path,args[:2])
report={}
for key in ('brus','svod2'):
    for suff in ('','_lod'):
        s=key+suff
        sc=load(raw/'warm-server'/(s+'.glb'))
        bl=load(raw/'warm-bl'/(s+'.glb'))
        r=compare(sc,bl)
        d=compare(sc,load(raw/'cold-bl'/(s+'.glb')))
        assert abs(r['maximum_mm']-d['maximum_mm'])<.0001
        print('SHAPE',s,r)
        report[s]=r
        for tag in ('steel','special'):
            for mode in ('sc','bl'):
                m=finish.world_triangles(full/(key+'-'+mode)/'ready'/(tag+suff+'.glb'))
                assert len(m)==sum(len(t) for t in sc.values())
(raw/'shapes.json').write_text(json.dumps(report,indent=2))
rawfile=raw/'warm-bl'/'brus.glb'
original=load(rawfile)
changed=original.copy()
changed['Wood_haft']=changed['Wood_haft']+np.array((.01,0,0))
assert compare(original,changed)['maximum_mm']>8.5
print('CONTROL_OK')
