"""Roundtrip portable geometry and test a mounted part against its declared target."""
import bpy,sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
def tree(obj,delta=0):
    m=obj.data
    v=np.array([p.co[:] for p in m.vertices])*1000
    f=np.array([p.vertices[:] for p in m.polygons])
    assert len(v) and len(f) and f.shape[1]==3
    return BVHTree.FromPolygons((v+delta).tolist(),f.tolist(),all_triangles=True)
def run(d):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    data=json.loads((d/'layers.json').read_text('utf8'))
    bpy.ops.import_scene.gltf(filepath=str(d/'gear.glb'),merge_vertices=False)
    assert len(bpy.data.objects)==sum(map(len,data['groups']))
    objects=[]
    for i,parts in enumerate(data['groups']):
        group=[]
        for j,r in enumerate(parts):
            obj=bpy.data.objects[f'G{i:02}_{j:03}']
            assert obj['piece']==r['name'] and obj['source']==r['geo']
            assert len(obj.data.polygons)==r['faces']
            group.append(obj)
        objects.append(group)
    contacts=[]
    for i,p in enumerate(data['placements']):
        if 'on' not in p:continue
        parent=next(o for o in objects[0] if o['piece']==p['on'])
        t=tree(parent)
        tested=objects[i+1]
        hits=sum(len(t.overlap(tree(o))) for o in tested)
        misses=sum(len(t.overlap(tree(o,np.array([3000.,3000.,3000.])))) for o in tested)
        assert hits>0 and misses==0,(d,p['on'],hits,misses)
        contacts.append(dict(target=p['on'],part=p['part'],hits=hits,displaced=misses))
    return contacts
root=Path(sys.argv[-1])
report={}
for case in sorted(root.glob('*/recipe.json')):
    for l in ['detail','lod']:
        d=case.parent/l
        report[case.parent.name+'/'+l]=run(d)
        print(case.parent.name,l,len(report[case.parent.name+'/'+l]),flush=True)
(root/'measure.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print('GEAR_OK')
