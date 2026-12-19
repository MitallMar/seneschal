"""Reopen the delivered .blend. Audit base, two morph sweeps and the exported GLB."""
from pathlib import Path
import bpy, bmesh, sys, json, struct
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
import body

def need(valid,why):
    if not valid: raise RuntimeError(why)

obj=bpy.data.objects['T8 | Тягун']
m=obj.data
path=Path(bpy.data.filepath)
shape=body.build()
need(len(shape.v)==len(m.vertices),'source and model differ')
bm=bmesh.new()
bm.from_mesh(m)
bad_edges=sum(not e.is_contiguous for e in bm.edges)
bad_verts=sum(not v.is_manifold for v in bm.verts)
bm.free()
uv=m.uv_layers.active
uvs=np.empty(len(m.loops)*2,dtype='f')
uv.data.foreach_get('uv',uvs)
uvs=uvs.reshape(-1,2)
need(np.isfinite(uvs).all() and uvs.min()>-.001 and uvs.max()<1.001, 'invalid UV')
m.calc_loop_triangles()
faces=np.array([t.vertices[:] for t in m.loop_triangles])
loops=np.array([t.loops[:] for t in m.loop_triangles])
a,b,c=uvs[loops].transpose(1,0,2)
uvarea=np.abs((b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0])*.5
keys=m.shape_keys.key_blocks
print('BASIS',len(m.vertices),len(faces),'triangles',len(shape.pieces),'parts','edges',bad_edges,'verts',bad_verts,
      'UV',round(float(uvarea.sum()),4),'collapsed',int((uvarea<=1e-14).sum()))
def positions(block):
    points=np.empty(len(m.vertices)*3,dtype='f')
    block.data.foreach_get('co',points)
    return points.reshape(-1,3)
base=positions(keys[0])
need(np.allclose(base,shape.v,atol=2e-6),'base changed')
print("BASIS KEYS",[(k.name,k.value) for k in keys])
need(len(keys)==3 and all(k.value==0 for k in list(keys)[1:]),'default morph')
def contacts(verts):
    # Every closed part should intersect another shell in the main assembly.
    groups=[]; trees=[]; bounds=[]
    for group,offset,n,j,count in shape.pieces:
        points=verts[offset:offset+n]
        fs=[[i-offset for i in m.polygons[k].vertices] for k in range(j,j+count)]
        groups.append(group)
        trees.append(BVHTree.FromPolygons(points.tolist(),fs))
        bounds.append((points.min(0),points.max(0)))
    adj=[set() for _ in trees]
    for i,(lo,hi) in enumerate(bounds):
        for j,(lo2,hi2) in enumerate(bounds[:i]):
            if np.all(lo<=hi2) and np.all(lo2<=hi) and trees[i].overlap(trees[j]):
                adj[i].add(j);adj[j].add(i)
    reached=set()
    todo=[0]
    while todo:
        i=todo.pop()
        if i not in reached:
            reached.add(i)
            todo.extend(adj[i]-reached)
    return ['%s:%d'%(name,i) for i,name in enumerate(groups) if i not in reached]

def check_pose(points,title,full):
    tris=points[faces].astype('d')
    normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
    area=np.linalg.norm(normals,axis=1)*.5
    support=[float(points[shape.groups[part],2].min()) for part in ('Fore.L','Fore.R','Hind.L','Hind.R')]
    need(max(abs(z) for z in support)<1e-5 and points[:,2].min()>=-1e-5,'floor '+title)
    # Check apertures against the loop + mount. The torso itself sits behind them.
    gaps=[]
    for side in ('L','R'):
        ids=shape.groups['Loops.'+side]
        center=Vector(points[ids].mean(0))
        keep=ids+shape.groups['Plastron.Anchor.'+side]
        idx=set(keep)
        subset=[tuple(f.vertices) for f in m.polygons if f.vertices[0] in idx]
        bvh=BVHTree.FromPolygons(points.tolist(),subset)
        open_count=0;closed_count=0
        for dy in (-.032,0,.032):
            for dz in (-.032,0,.032):
                org=center+Vector((-.38,dy,dz))
                if bvh.ray_cast(org,(1,0,0),.78)[0] is None: open_count+=1
        for dy in (-.12,.12):
            if bvh.ray_cast(center+Vector((-.38,dy,0)),(1,0,0),.78)[0] is not None: closed_count+=1
        gaps.append([open_count,closed_count])
    loose=contacts(points) if full else []
    report=dict(pose=title,dimensions_m=np.ptp(points,axis=0).round(5).tolist(),flat=int((area<1e-12).sum()),
                support=support,holes=gaps,loose=loose)
    print('POSE',title, report['flat'],gaps,len(loose),','.join(loose[:18]))
    return report

results=[check_pose(base,"VIII",True)]
for i in [1,2]:
    for t in [.25,.5,.75,1.]:
        pts=base+(positions(keys[i])-base)*t
        results.append(check_pose(pts,("VII" if i==1 else "XIV")+str(t),t in (.5,1.)))
with path.with_suffix('.glb').open('rb') as f:
    magic,ver,size,n,ty=struct.unpack('<4sIII4s',f.read(20))
    need(magic==b'glTF' and ver==2 and size==path.with_suffix('.glb').stat().st_size and ty==b'JSON','format')
    data=json.loads(f.read(n))
need(len(data['meshes'])==1 and not data.get('cameras'),'unexpected scene content')
mesh=data['meshes'][0]
need(mesh['extras']['targetNames']==[k.name for k in list(keys)[1:]],'morph names')
total=0
for prim in mesh['primitives']:
    need(prim.get('mode',4)==4 and len(prim['targets'])==2,'targets')
    need(all(k in prim['attributes'] for k in ['POSITION','COLOR_0','TEXCOORD_0','NORMAL']),'attributes')
    total+=data['accessors'][prim['indices']]['count']//3
need(total==len(faces),'triangle count')
print('GLB',total,len(mesh['primitives']),mesh['extras']['targetNames'])
ok=not (bad_edges or bad_verts) and all(not r['flat'] and not r['loose'] and r['holes']==[[9,2],[9,2]] for r in results)
if '--' in sys.argv:
    target=Path(sys.argv[sys.argv.index('--')+1])
    target.write_text(json.dumps(dict(ok=ok,vertices=len(base),triangles=len(faces),islands=len(shape.pieces),
        edges_bad=bad_edges,verts_bad=bad_verts,uv_area=float(uvarea.sum()),glb_triangles=total,results=results),
        indent=2,ensure_ascii=False),encoding='utf-8')
need(ok,'see pose diagnostics')
print('PASS')
