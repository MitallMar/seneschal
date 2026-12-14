"""Смета геометрии v13. Без сохранения сцены, кадр 1, граф зависимостей viewport."""
from collections import Counter
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np

path = Path(bpy.data.filepath)
assert path.name == 'Bedzin mill v13.blend'
out = path.parent/'Mill-v13'
assert not out.is_symlink()
ref = out/'bedzin_mill.json'
assert hashlib.sha256(path.read_bytes()).hexdigest() == '90ad43c63bb037aae45d649ee5090bf919f7f350d7e0e3e7bf1f10b4509f0a87'
assert hashlib.sha256(ref.read_bytes()).hexdigest() == '18b2b8c2a0c3723da1773912ffffc6ff48ef06a3c56b32a67a255a87bfa2dc2f'
doc = json.loads(ref.read_text('utf8'))
scene = bpy.context.scene
scene.frame_set(1)
graph = bpy.context.evaluated_depsgraph_get()
objects = {o['pcg_id']:o for o in scene.objects if 'pcg_id' in o}
owners = {r['id']:r['owner'] for r in doc['parts']}
buildings = ['miller_home','mill','grain_store','flour_store','utility_shed','cart_shelter']


def measure(mesh):
    mesh.calc_loop_triangles()
    ids = np.empty(len(mesh.loop_triangles),'i')
    mesh.loop_triangles.foreach_get('material_index',ids)
    counts = Counter()
    for i,n in enumerate(np.bincount(ids)):
        if n:
            counts[mesh.materials[i].name] += int(n)
    assert sum(counts.values())==sum(p.loop_total-2 for p in mesh.polygons)
    return dict(vertices=len(mesh.vertices),faces=len(mesh.polygons),tri=len(ids),materials=counts)


def trial(mesh,tri,labels,repair):
    # Изолированные копии камней. Меряем до поверхности именно того же камня.
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    def coords(m):
        p = np.empty(3*len(m.vertices),'f')
        m.vertices.foreach_get('co',p)
        return p.reshape(-1,3)
    def groups(ids):
        order = np.argsort(ids)
        return {int(ids[g[0]]):g for g in np.split(order,np.flatnonzero(np.diff(ids[order]))+1)}
    xyz = coords(mesh)
    used,inv = np.unique(tri.ravel(),return_inverse=True)
    tag = labels[tri[:,0]]
    src = groups(tag)
    positions = xyz[used].copy()
    if repair:
        # В boulder два крайних ряда параметрической сетки образуют полюса.
        remap = np.arange(len(used))
        for group in groups(labels[used]).values():
            assert np.all(np.diff(group)==1)
            width = {234:18,126:14}[len(group)]
            for pole in (group[:width],group[-width:]):
                positions[pole[0]] = positions[pole].mean(axis=0)
                remap[pole] = pole[0]
        faces = remap[inv.reshape(-1,3)]
        valid = (np.diff(np.sort(faces,axis=1),axis=1)>0).all(axis=1)
        tag = tag[valid]
        select,inv = np.unique(faces[valid].ravel(),return_inverse=True)
        positions = positions[select]
    work = bpy.data.meshes.new('Audit only')
    work.from_pydata(positions.tolist(),[],inv.reshape(-1,3).tolist())
    work.attributes.new('block','INT','FACE').data.foreach_set('value',tag.copy())
    tmp = bpy.data.objects.new('Trial',work)
    scene.collection.objects.link(tmp)
    mod = tmp.modifiers.new('Simplify','DECIMATE')
    mod.use_collapse_triangulate = True
    stats = []
    for ratio in ((.35,.20,.10) if repair else (.20,)):
        mod.ratio = ratio
        bpy.context.view_layer.update()
        reduced = tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        pos = coords(reduced)
        faces = np.empty(len(reduced.polygons)*3,'i')
        reduced.loops.foreach_get('vertex_index',faces)
        faces = faces.reshape(-1,3)
        ids = np.empty(len(faces),'i')
        reduced.attributes['block'].data.foreach_get('value',ids)
        edges = np.sort(np.vstack([faces[:,[i,(i+1)%3]] for i in range(3)]),axis=1)
        _,multiplicity = np.unique(edges,axis=0,return_counts=True)
        a,b,c = pos[faces].astype(float).transpose(1,0,2)
        tiny = np.linalg.norm(np.cross(b-a,c-a),axis=1)<=2e-12
        dist = []
        dest = groups(ids)
        for key,g in dest.items():
            idx,local = np.unique(faces[g].ravel(),return_inverse=True)
            tree = BVHTree.FromPolygons(pos[idx].tolist(),local.reshape(-1,3).tolist(),all_triangles=True)
            dist.extend(tree.find_nearest(Vector(p))[3]*1000 for p in xyz[np.unique(tri[src[key]])])
        row = dict(ratio=ratio,tri=len(faces),stones=len(dest),samples=len(dist),
                   mm=np.percentile(dist,[50,95,100]).tolist(),tiny=int(tiny.sum()),
                   edge_errors=int((multiplicity!=2).sum()))
        print('TRIAL',row,flush=True)
        stats.append(row)
    bpy.data.objects.remove(tmp,do_unlink=True)
    bpy.data.meshes.remove(work)
    return stats


rows = {}
for r in doc['modules'] + doc['parts']:
    key = root = r['id']
    ob = objects[key]
    while root in owners:
        root = owners[root]
    if ob.type!='MESH':
        print('SKIP',key,ob.type)
        continue
    mods = [[m.name,m.type,m.show_viewport,m.show_render] for m in ob.modifiers]
    rows[key] = dict(root=root,modifiers=mods,base=measure(ob.data),
                     evaluated=measure(ob.evaluated_get(graph).data))
assert len(rows)==75
for name in buildings+['other','all']:
    parts = {k:v for k,v in rows.items() if name=='all' or v['root']==name
             or (name=='other' and v['root'] not in buildings)}
    print('TOTAL',name,len(parts),*[sum(r[t]['tri'] for r in parts.values())
                                  for t in ('base','evaluated')])
    if name in buildings:
        print('PARTS',sorted([(r['evaluated']['tri'],k) for k,r in parts.items()],reverse=True)[:6])
        print('SLOTS',sum((r['evaluated']['materials'] for r in parts.values()),Counter()).most_common(18))
print('MODS',Counter(tuple(m[1:]) for r in rows.values() for m in r['modifiers']))
# Отдельные камни по связности треугольников одного материала.
for key in ('mill.house','miller_home','flour_store'):
    mesh = objects[key].data
    mesh.calc_loop_triangles()
    slot = mesh.materials.find('M01.srub_boulder')
    assert slot>=0
    idx = np.empty(len(mesh.loop_triangles),'i')
    mesh.loop_triangles.foreach_get('material_index',idx)
    tri = np.empty(len(idx)*3,'i')
    mesh.loop_triangles.foreach_get('vertices',tri)
    tri = tri.reshape(-1,3)[idx==slot]
    labels = np.arange(len(mesh.vertices),dtype='i')
    while True:
        prev = labels.copy()
        lowest = labels[tri].min(axis=1)
        np.minimum.at(labels,tri,lowest[:,None])
        labels = labels[labels]
        if np.array_equal(prev,labels):
            break
    assert (labels[tri]==labels[tri[:,0],None]).all()
    counts = np.unique(labels[tri[:,0]],return_counts=True)[1]
    hist = Counter(counts.tolist())
    assert sum(k*n for k,n in hist.items())==rows[key]['evaluated']['materials']['M01.srub_boulder']
    rows[key]['stone_triangles_histogram'] = hist
    print('STONES',key,len(counts),hist)
    if key=='miller_home':
        rows[key]['control'] = trial(mesh,tri,labels,False)
        rows[key]['trial'] = trial(mesh,tri,labels,True)
(out/'buildings13.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
