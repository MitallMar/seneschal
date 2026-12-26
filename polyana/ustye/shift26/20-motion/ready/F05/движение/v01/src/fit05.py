"""F05 independent control. Reopen evaluated copies, query rays in the carrier frame."""
import bpy,sys,json,statistics,math
from pathlib import Path
from mathutils import Vector as V,Matrix as M
from mathutils.bvhtree import BVHTree as BVH
from collections import Counter
import numpy as np
src=Path(bpy.data.filepath);out=Path(sys.argv[sys.argv.index('--')+1])
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
objects={o.name.replace('F05_','').replace('_Surface',''):o for o in scene.objects if o.type=='MESH'}
names=['Surface','Ridge_R','Ridge_L','Bridge','Kit_R','Kit_L']
assert set(objects)==set(names),tuple(objects)
atlas={name:json.loads((src.parent/('atlas.json' if name=='Surface' else 'atlas_'+name+'.json')).read_text()) for name in names}
def geom(name):
    obj=objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
    b=rig.pose.bones['body']
    back=b.bone.matrix_local@b.matrix.inverted()@obj.matrix_world
    vs=[back@v.co for v in obj.data.vertices]
    faces=[p.vertices[:] for p in obj.data.polygons]
    patches=[p['label'] for p in atlas[name] for i in range(p['face'],p['face_end'])]
    assert len(patches)==len(faces)
    return dict(vs=vs,fs=faces,tree=BVH.FromPolygons(vs,faces),patches=patches)
def summary(values):
    if not values:return dict(n=0)
    return dict(n=len(values),**{k:round(float(v)*1e3,4) for k,v in zip(['min','p05','p50','p95','max'],np.percentile(values,[0,5,50,95,100]))})
def ray(mesh,x,y,top=True):
    point,normal,index,distance=mesh['tree'].ray_cast(V((x,y,1 if top else -.1)),V((0,0,-1 if top else 1)),1.5)
    return (point.z,mesh['patches'][index]) if index is not None else (None,None)
def intersect(mesh,other):
    hits=Counter((mesh['patches'][i].split('.')[0],other['patches'][j].split('.')[0]) for i,j in mesh['tree'].overlap(other['tree']))
    return {'/'.join(parts):n for parts,n in sorted(hits.items())}
def check():
    report={}
    for clip,fr in [('Wait',1),('Turn',37),('Turn',73),('Slap',23),('Slap',31)]:
        rig.animation_data.action=bpy.data.actions['F05_'+clip]
        scene.frame_set(fr)
        render={name:geom(name) for name in names}
        adult=render['Surface'];deck=render['Bridge']
        gaps=[];low=[];moss=[];slices={}
        for xi in range(-32,33):
            x=.005*xi
            for yi in range(-46,47):
                y=.08+.005*yi
                high,bodypatch=ray(adult,x,y)
                bottom,deckpatch=ray(deck,x,y,False)
                if high is not None and bottom is not None:
                    d=bottom-high
                    gaps.append(d)
                    if d<-.00001:low.append((d,x,y,deckpatch,bodypatch))
                    if deckpatch.startswith('moss'):moss.append(d)
                    if yi in (-38,0,38):slices.setdefault(str(yi),[]).append([x,y,d])
        pairs=[('Bridge','Surface'),('Bridge','Ridge_R'),('Bridge','Ridge_L'),('Kit_R','Kit_L')]
        contacts={}
        for kit in ['Kit_R','Kit_L']:
            pairs+= [(kit,'Surface'),(kit,'Bridge'),(kit,'Ridge_R'),(kit,'Ridge_L')]
            minima={}
            highs=[]
            for patch in atlas[kit]:
                name=patch['label']
                if name.startswith(('kit_coat','kit_paw','kit_paddle','kit_ear')):
                    vs=render[kit]['vs'][patch['point']:patch['point_end']]
                    if name.startswith('kit_ear'):highs.append(max(p.z for p in vs))
                    else:
                        samples=[]
                        for p in vs:
                            z,_=ray(deck,p.x,p.y)
                            if z is not None:samples.append(p.z-z)
                        if samples:minima[name]=round(min(samples)*1000,3)
            contacts[kit]=dict(nearest_to_deck_mm=minima,ear_highs=highs)
        hits={a+'_'+b:intersect(render[a],render[b]) for a,b in pairs}
        # Verify that hiding all three detachable units leaves the adult surface unchanged.
        for n in ('Bridge','Kit_R','Kit_L'):
            objects[n].hide_viewport=True
        bpy.context.view_layer.update()
        stripped=geom('Surface')
        mismatch=max((v-w).length for v,w in zip(adult['vs'],stripped['vs']))
        for n in ('Bridge','Kit_R','Kit_L'):
            objects[n].hide_viewport=False
        bpy.context.view_layer.update()
        assert len(gaps)>3000 and mismatch<1e-6
        data=dict(clearance_mm=summary(gaps),penetration_count=len(low),worst=sorted(low)[:3],
                  moss=summary(moss),hits=hits,contacts=contacts,bare_displacement=mismatch,sections=slices)
        if clip=='Wait':
            shifted=BVH.FromPolygons([p-V((0,0,.020)) for p in deck['vs']],deck['fs'])
            negative=[]
            for xi in range(-28,29,3):
                x=.005*xi
                for yi in range(-40,41,3):
                    y=.08+.005*yi
                    cur,_=ray(deck,x,y,False)
                    hit=shifted.ray_cast(V((x,y,-.1)),V((0,0,1)),2)[0]
                    if cur is not None and hit is not None:negative.append(cur-hit.z)
            data['positive_control_20mm']=summary(negative)
            assert abs(statistics.median(negative)-.020)<1e-5
            print('QA',json.dumps({k:v for k,v in data.items() if k!='sections'}))
        print(clip,fr,summary(gaps),'below',len(low),'bare',mismatch)
        report[f'{clip}_{fr}']=data
    (out/'fit.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':check()
