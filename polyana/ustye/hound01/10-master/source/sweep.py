"""Sample the unjoined motion rig, per blade and sagittal side at every stored frame."""
from pathlib import Path
import bpy,sys,json
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from collections import Counter
import numpy as np
sc=bpy.context.scene
rig,=[o for o in sc.objects if o.type=='ARMATURE']
skin=['Body','Fore.L','Fore.R','Hind.L','Hind.R','Jaw','Ear.L','Ear.R']
plates=['Plate.L','Plate.R']
labels=['HornGold','HornLight','HornDark']
parts=skin+plates+['Head','Ridge']
crest=[f'Ridge/{j}' for j in range(10)]
trace=[]
polys={}
for name in parts:
    me=sc.objects[name].data
    polys[name]=[tuple(p.vertices) for p in me.polygons]
    if name in plates:
        for part in labels:
            polys[name+'/'+part]=[tuple(p.vertices) for p in me.polygons if me.materials[p.material_index].name==part]
    if name=='Ridge':
        assert len(me.vertices)==1800
        for j,key in enumerate(crest):
            polys[key]=[p for p in polys[name] if p[0]//180==j]
    if name=='Head':
        polys['Saber']=[tuple(p.vertices) for p in me.polygons if me.materials[p.material_index].name=='Fang']
def sample():
    trees={}
    dep=bpy.context.evaluated_depsgraph_get()
    for name in parts:
        obj=sc.objects[name].evaluated_get(dep)
        verts=np.empty(3*len(obj.data.vertices),dtype='f')
        obj.data.vertices.foreach_get('co',verts)
        coords=verts.reshape((-1,3)).tolist()
        for key in (crest if name=='Ridge' else ['Saber'] if name=='Head' else [name] if name not in plates else [name+'/'+part for part in labels]):
            trees[key]=BVHTree.FromPolygons(coords,polys[key])
    contacts={}
    for name in plates:
        for part in labels:
            key=name+'/'+part
            contacts[key]=sum(len(trees[key].overlap(trees[other])) for other in ['Body','Fore.'+name[-1]])
    for name in skin[1:]:
        contacts[name]=len(trees['Body'].overlap(trees[name]))
    for key in crest:
        contacts[key]=len(trees[key].overlap(trees['Body']))
    far=[(i,j) for i in range(len(crest)) for j in range(i+2,len(crest)) if trees[crest[i]].overlap(trees[crest[j]])]
    neighbor=[i for i in range(len(crest)-1) if trees[crest[i]].overlap(trees[crest[i+1]])]
    trace.append([rig.animation_data.action.name,sc.frame_current,len(trees['Saber'].overlap(trees['Jaw'])),far,neighbor])
    return contacts
report={}
for a in bpy.data.actions:
    rig.animation_data.action=a;rig.animation_data.action_slot=a.slots[0]
    clips=[]
    for i in range(int(a.frame_range[1])+1):
        sc.frame_set(i)
        clips.append(sample())
    report[a.name]=clips
    print(a.name, len(clips), {k:min(f[k] for f in clips) for k in clips[0]},flush=True)
out=Path(bpy.data.filepath).parent
(out/'sweep.json').write_text(json.dumps(report))
(out/'articulation.json').write_text(json.dumps(trace))
print('saber contacts',sum(row[2]>0 for row in trace),'nonadjacent ridge',sum(bool(row[3]) for row in trace),'adjacent ridge range',min(len(row[4]) for row in trace),max(len(row[4]) for row in trace))
print('zero contacts',[(name,i,k) for name,clip in report.items() for i,f in enumerate(clip) for k,n in f.items() if not n][:20])


assert trace and all(not row[2] and not row[3] for row in trace), "Inspect articulation.json"
assert all(n>0 for clip in report.values() for frame in clip for n in frame.values()), "Inspect sweep.json"
