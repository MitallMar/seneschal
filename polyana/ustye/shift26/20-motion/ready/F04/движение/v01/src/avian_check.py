"""F04 animated wing graph, projected coordinates, talon support, stone collisions."""
import bpy,sys,json,time,hashlib
from pathlib import Path
from mathutils import Vector as V,Matrix as M
from mathutils.bvhtree import BVHTree as BVH
sys.path.insert(0,str(Path(__file__).parent))
from check import rig,ob,scene,patches,folder,polys,animal
rockfile=Path(sys.argv[sys.argv.index('--')+1])
before=set(scene.objects)
bpy.ops.import_scene.gltf(filepath=str(rockfile),import_pack_images=False)
rocks=[o for o in scene.objects if o not in before and o.type=='MESH']
placement=V((0,-1.66,1.422))
cliff={}
for rock in rocks:
    cliff[rock.name]=BVH.FromPolygons([rock.matrix_world@p.co-placement for p in rock.data.vertices],[tuple(f.vertices) for f in rock.data.polygons])
print('stone',list(cliff))
def graph(verts,idx):
    cells={name:BVH.FromPolygons(verts,[polys[i] for i in groups[name]]) for name in idx}
    connected={'breast'}
    unseen=set(cells)-connected;stack=['breast']
    while stack:
        start=stack.pop()
        for name in tuple(unseen):
            if cells[start].overlap(cells[name]):
                unseen.remove(name);stack.append(name);connected.add(name)
    return unseen
groups={p['label']:list(range(p['face'],p['face_end'])) for p in patches}
def combined(verts,names):
    return BVH.FromPolygons(verts,[polys[k] for name in names for k in groups[name]])
wings={s:[name for name in groups if name.startswith(('wing','primary_','secondary_','covert.')) and name.endswith('.'+s)] for s in ['L','R']}
result=dict(rock_hash=hashlib.sha256(rockfile.read_bytes()).hexdigest(),placement=list(placement),clips={})
talons=[p for p in patches if p['label'].startswith('talon.')]
assert len(talons)==8
for clip,count in animal.clips.items():
    rig.animation_data.action=bpy.data.actions[clip]
    outcomes={'contacts':{},'detached':{},'tail_hits':[],'head_hits':[],'roof_min':1,'talon_level':[10,-10],'glide_min':10}
    outcomes['unattached_parts']={}
    for i in range(2*count+1):
        scene.frame_set(1+i//2,subframe=(i%2)*.5)
        offset=animal.translation(clip,i/(2*count))
        ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        verts=[p.co+offset for p in ev.data.vertices]
        shape=BVH.FromPolygons(verts,polys)
        outcomes['roof_min']=min(outcomes['roof_min'],.738-max(p.z for p in verts))
        if clip.endswith('Launch'):outcomes['glide_min']=min(outcomes['glide_min'],min(p.z for p in verts))
        for name,bvh in cliff.items():
            hits=shape.overlap(bvh)
            if hits:
                names=sorted({p['label'] for p in patches if any(p['face']<=face<p['face_end'] for face,q in hits)})
                d=outcomes['contacts'].setdefault(name,{'frames':[],'parts':[]})
                d['frames'].append(1+i*.5)
                d['parts']=sorted(set(d['parts'])|set(names))
        if not clip.endswith('Launch') or i<=12:
            for patch in talons:
                p=verts[patch['point_end']-1]
                allhits=[tree.ray_cast(V((p.x,p.y,.1)),V((0,0,-1)),.25)[0] for tree in cliff.values()]
                surface=max(hit.z for hit in allhits if hit is not None)
                gap=p.z-surface
                if i==0 and clip.endswith('Perch'):print('seating',patch['label'],round(surface,7))
                outcomes['talon_level']=[min(outcomes['talon_level'][0],gap),max(outcomes['talon_level'][1],gap)]
        if i in (0,count,2*count):
            misses=graph(verts,list(groups))
            if misses:
                outcomes['unattached_parts'][str(1+i//2)]=sorted(misses)
                print('isolated',clip,i,sorted(misses))
        if i%2==0:
            # The wing bases are mirrored. Record one full graph and both opposing contacts.
            missing=graph(verts,['breast']+wings['L'])
            if missing:
                outcomes['detached'][str(1+i//2)]=sorted(missing)
            flight=combined(verts,wings['L']+wings['R'])
            if flight.overlap(combined(verts,[k for k in groups if k.startswith('tail.')])):outcomes['tail_hits'].append(1+i//2)
            if flight.overlap(combined(verts,['crown','disc.R','disc.L'])):
                outcomes['head_hits'].append(1+i//2)
                if i==2*count:
                    print('colliding parts',[k for k in wings['L'] if combined(verts,[k]).overlap(combined(verts,['crown','disc.L']))])
        if clip.endswith('Open') and i==2*count:
            proj={'verts':[(v.x,v.y) for v in verts],'faces':[polys[k] for w in wings['L'] for k in groups[w]]}
            (folder/'wing.json').write_text(json.dumps(proj))
    print(clip,'detached',len(outcomes['detached']),'worst',max([len(ar) for ar in outcomes['detached'].values()]+[0]),'contacts',[(k,v['parts']) for k,v in outcomes['contacts'].items()],'talons',outcomes['talon_level'],'head',outcomes['head_hits'],'tail',outcomes['tail_hits'],'roof',outcomes['roof_min'])
    result['clips'][clip]=outcomes
(folder/'avian_check.json').write_text(json.dumps(result,indent=2))
