"""Бендзин v17 · фаски мельницы. Один режим на процесс Blender."""
import types
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
# Служебные копии в памяти для v17. Исходные модули прежних версий остаются без изменений.
scene_file = Path(bpy.data.filepath)
assert scene_file.name == 'Bedzin mill v17.blend' and not scene_file.is_symlink()
work = scene_file.parent/'Mill-v17'
assert work.is_dir() and not work.is_symlink()
for name in ('mill_site','yard_export','gate_uv'):
    text = Path(__file__).with_name(name+'.py').read_text('utf8')
    if name != 'gate_uv':
        last = 'v11'
        token = f"'Bedzin mill {last}.blend')"
        assert text.count(token)==1
        text = text.replace(token, "'Bedzin mill v17.blend')")
    if name == 'mill_site':
        text = text.replace("out=path.parent/(", "out=path.parent/('Mill-v17' if path.stem.endswith('v17') else ")
    module = types.ModuleType(name)
    module.__file__ = str(Path(__file__).with_name(name+'.py'))
    sys.modules[name] = module
    exec(compile(text,module.__file__,'exec'),module.__dict__)
from mill_site import s,path,out,setup,camera,render
from gate_uv import read,mesh_report
from yard_export import local,export,audit
from mathutils.bvhtree import BVHTree


mode = sys.argv[-1]
source = path.with_name('Bedzin mill v16.blend')
ref = path.parent/'Mill-v16'/'bedzin_mill.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert not path.samefile(source)
assert sha(source)=='d46bfd420b1696ed0ee60d143c88bbd323c00040a8399a9dc1ca48cfdbd6031e'
assert sha(ref)==sha(out/ref.name)=='18b2b8c2a0c3723da1773912ffffc6ff48ef06a3c56b32a67a255a87bfa2dc2f'
if mode not in ('verify','final','fbx','motion','measure','afterqa','roofcost'):
    assert sha(path)==sha(source)

import runpy
import bmesh
from collections import Counter

s.frame_set(1)
obs = {o['pcg_id']:o for o in s.objects if 'pcg_id' in o}
targets = [s.objects['M01.'+k] for k in ('Gallery','Hoist','Wheel')]
graph = bpy.context.evaluated_depsgraph_get()
update = bpy.context.view_layer.update

views = {
    'river': ((11.45,-16,4.28),(1.4,2.3,3.46),38.5),
    'yard17': ((21,30,22),(-1,11,3),37),
    'walk': ((10,10.8,3.26),(6.45,6.6,3.42),35),
    'eaves': ((9.4,9.7,5.94),(7.5,8,4.67),54),
    'hoist': ((6.6,-5.7,5.3),(2.65,.85,6.12),43),
    'roof': ((5.2,-1.6,7.77),(3.8,1.12,6.95),55),
    'wheel': ((3.75,-6.8,2.54),(.0,0,2.02),32),
    'rim': ((2.63,-1.85,3.6),(1.6,-.54,3.02),53),
}
def pictures():
    setup()
    for group in s.collection.children:
        if not group.name.startswith(('M01','M03')):
            group.hide_render = True
    for name in ('valley_land','valley_roads','valley_brook'):
        s.collection.objects.link(s.objects[name])
    s.cycles.seed = 17
    s.cycles.adaptive_threshold = .025
    for name,params in views.items():
        camera('M01.'+name,*params)
        render(name,mode+'-',*((672,420,5) if mode=='preview' else (1536,960,40)))

if mode in ('preview','before','final'):
    for o in targets:
        print('PART',o.name,Counter(o.data.materials[p.material_index].name for p in o.data.polygons),
              [p.identifier for p in o.modifiers[0].bl_rna.properties if 'weight' in p.identifier],flush=True)
    pictures()
if mode in ('baseline','motion'):
    runpy.run_path(str(Path(__file__).with_name('check.py')))



def plan(o):
    """Только целые заготовки. Два раздельных набора рёбер исходного Bevel."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    bm.edges.index_update()
    mod = o.modifiers[0]
    parts = np.zeros(len(bm.faces),'i')
    bm.faces.index_update()
    masks = np.zeros((2,len(bm.edges)), 'f')
    count = Counter()
    for start in bm.verts:
        if start.tag:
            continue
        verts = {start}
        todo = [start]
        while todo:
            v = todo.pop()
            v.tag = True
            for edge in v.link_edges:
                w = edge.other_vert(v)
                if w not in verts:
                    todo.append(w)
                    verts.add(w)
        edges = {e for v in verts for e in v.link_edges}
        faces = {f for v in verts for f in v.link_faces}
        mats = Counter(o.data.materials[f.material_index].name for f in faces)
        small = False
        if len(verts)==8 and len(faces)==6 and len(edges)==12:
            if o.name=='M01.Wheel':
                # Поперечины у ступицы, задние держатели и внутренние доски лопаток.
                y = [v.co.y for v in verts]
                length = max(e.calc_length() for e in edges)
                brace = .29<length<.32 and 'M01.srub_wood' in mats
                back = .52<length<.54 and min(y)>0 and 'M01.srub_door' in mats
                paddle = max(y)-min(y)>1 and 'M01.srub_wood' in mats
                small = max(y)<.8 and (brace or back or paddle)
            else:
                small = mats['M01.srub_roof']==4 and min(e.calc_length() for e in edges)>.016
        count[small] += 1
        for face in faces:
            parts[face.index] = sum(count.values()) * (1 if small else -1)
        for e in edges:
            if e.is_manifold and e.calc_face_angle()>mod.angle_limit:
                masks[int(small),e.index] = 1
    bm.free()
    print('MASK',o.name,count,masks.sum(1),flush=True)
    return masks,parts


def change(o):
    assert len(o.modifiers)==1 and o.data.users==1 and not o.library and not o.data.library
    main = o.modifiers[0]
    assert main.type=='BEVEL' and main.segments==2 and main.limit_method=='ANGLE'
    masks,_ = plan(o)
    fine = o.modifiers.new('Мелкие фаски · один сегмент','BEVEL')
    for i,mod in enumerate((main,fine)):
        name = ('edge17_main','edge17_light')[i]
        assert name not in o.data.attributes
        o.data.attributes.new(name,'FLOAT','EDGE').data.foreach_set('value',masks[i])
        mod.limit_method = 'WEIGHT'
        mod.edge_weight = name
    fine.segments = 1
    fine.width = main.width*.60
    fine.harden_normals = main.harden_normals
    fine.use_clamp_overlap = main.use_clamp_overlap
    o.data.update()
    update()

def summary(o):
    row = mesh_report(o.evaluated_get(graph))
    print(o.name,{k:row[k] for k in ('vertices','triangles','tiny','winding','boundary','bad_normals','reversed_corners')},
          [x['collapsed'] for x in row['uv'].values()],flush=True)
    return row

if mode=='trial':
    for ob in targets:
        summary(ob)
        change(ob)
        summary(ob)


if mode=='detail':
    for ob in targets:
        change(ob)
    pictures()



def tagged(o):
    # Временные номера заготовок добавляются только в процессе проверки.
    _,tags = plan(o)
    m = o.data
    m.attributes.new('qa_piece','INT','FACE').data.foreach_set('value',tags)
    m.update()
    update()
    m = o.evaluated_get(graph).data
    xyz = read(m.vertices,'co',3)
    tri = read(m.loop_triangles,'vertices',3,'i')
    loops = read(m.loop_triangles,'loops',3,'i')
    pid = read(m.loop_triangles,'polygon_index',1,'i').ravel()
    ids = read(m.attributes['qa_piece'].data,'value',1,'i').ravel()[pid]
    assert set(ids)==set(tags)
    uv = np.hstack([read(u.uv,'vector',2) for u in m.uv_layers])
    normals = read(m.corner_normals,'vector',3)
    mats = read(m.loop_triangles,'material_index',1,'i')
    return dict(xyz=xyz,tri=tri,ids=ids,uv=uv[loops],normal=normals[loops],material=mats)


def piece_trees(data):
    ids = data['ids']
    order = np.argsort(ids)
    keys,starts = np.unique(ids[order],return_index=True)
    result = {}
    for key,idx in zip(keys,np.split(order,starts[1:])):
        tri = data['tri'][idx]
        v,indices = np.unique(tri.ravel(),return_inverse=True)
        pts = data['xyz'][v]
        result[int(key)] = (BVHTree.FromPolygons(pts.tolist(),indices.reshape(-1,3).tolist(),
                                                all_triangles=True),pts)
    return result


def compare(o):
    new = tagged(o)
    with np.load(out/(o.name+'.npz')) as file:
        old = dict(file)
    for data in (old,new):
        data['points'] = data['xyz'][data['tri']]
    # Сортируем углы по геометрии, т.к. порядок элементов после Bevel меняется.
    def corners(d):
        idx = d['ids']<0
        a = np.column_stack([d[k][idx].reshape(-1,w) for k,w in
                             [('points',3),('uv',4),('normal',3)]]+
                            [d['material'][idx].repeat(3),d['ids'][idx].repeat(3)])
        return a[np.lexsort(a[:,[11,0,1,2,10,7,8,9,3,4,5,6]].T[::-1])]
    a,b = corners(old),corners(new)
    print('FIXED corners',o.name,len(a),len(b),np.max(abs(a-b),axis=0),flush=True)
    assert np.max(abs(a-b))<=1e-5
    ta,tb = piece_trees(old),piece_trees(new)
    for src,dst in ((ta,tb),(tb,ta)):
        mm = [dst[k][0].find_nearest(p)[-1]*1000 for k,(_,vs) in src.items() if k>0 for p in vs]
        print('DIST',len(mm),np.percentile(mm,[50,95,100]),flush=True)
    def contacts(trees):
        return {(i,j) for i,(tree,_) in trees.items() if i>0
                for j,(other,_) in trees.items() if j<i and tree.overlap(other)}
    prev,now = contacts(ta),contacts(tb)
    assert prev==now
    print('CONTACT',len(prev),len(now),'lost',len(prev-now),'added',len(now-prev),flush=True)


if mode=='test':
    for ob in targets:
        change(ob)
if mode in ('reference','measure','test'):
    for ob in targets:
        if mode=='reference':
            np.savez(out/(ob.name+'.npz'),**tagged(ob))
        else:
            compare(ob)



owners = {r['id']:r['owner'] for r in json.loads(ref.read_text('utf8'))['parts']}
def root(k):
    while k in owners:
        k = owners[k]
    return k


mill = [o for k,o in obs.items() if o.type=='MESH' and root(k)=='mill']
assert len(mill)==35
if mode in ('beforeqa','afterqa'):
    skill = Path(sys.argv[-2])
    assert skill.name=='environment-art-pipeline'
    col = bpy.data.collections.new('QA17')
    s.collection.children.link(col)
    for ob in mill:
        col.objects.link(ob)
    update()
    args = sys.argv
    errors = []
    try:
        for kind in ('geometry','material'):
            script = skill/'scripts'/(kind+'_qa.py')
            sys.argv = [str(script),'--','--collection',col.name,'--out',str(out/(mode+kind+'.json'))]
            try:
                runpy.run_path(str(script),run_name='__main__')
            except RuntimeError as err:
                errors.append(str(err))
    finally:
        sys.argv = args
    assert not errors,errors





def lift():
    # Только свободный вертикальный ход к уровню чердачного настила.
    def geometry(name):
        ob = obs['mill.'+name].evaluated_get(graph)
        mat = np.array(local@ob.matrix_world)
        points = read(ob.data.vertices,'co',3)@mat[:3,:3].T + mat[:3,3]
        return points,read(ob.data.loop_triangles,'vertices',3,'i').tolist()
    def tree(v,f):
        return BVHTree.FromPolygons(v.tolist(),f,all_triangles=True)
    sack,faces = geometry('load')
    pulley,_ = geometry('pulley')
    rope,_ = geometry('rope')
    def origin(k):
        return np.array((local@obs['mill.'+k].matrix_world).translation)
    anchor = origin('lift')
    assert np.linalg.norm(anchor-origin('load'))<.0002
    assert np.linalg.norm(origin('rope')-origin('pulley'))<.0002
    end = rope[rope[:,2]<rope[:,2].min()+.01].mean(axis=0)
    assert np.linalg.norm(end-anchor)<.006
    # Вращающееся колесо проверяем дополнительно по вылету мешка за радиус.
    wheel,_ = geometry('wheel')
    r = np.linalg.norm((wheel-origin('wheel'))[:,[0,2]],axis=1).max()
    clearance = sack[:,0].min()-origin('wheel')[0]-r
    assert clearance>.1
    fixed = {k:tree(*geometry(k)) for k in ('hoist','gallery','house','loft_a','loft_b','pulley','bents')}
    strokes = np.linspace(0,2.4,121)
    for dz in strokes:
        moving = tree(sack+[0,0,dz],faces)
        for k,bvh in fixed.items():
            assert not bvh.overlap(moving),(dz,k)
    headroom = pulley[:,2].min()-sack[:,2].max()-strokes[-1]
    assert headroom>0
    print('LIFT',len(strokes),'wheel margin',clearance,'pulley margin',headroom,'end',end-anchor,flush=True)


def state():
    objects = [*obs.values(),s.objects['M03.Следы и вытоптанная земля · проба'],
               s.objects['M10.Крошка и сухие травинки']]
    digest = hashlib.sha256()
    n = 0
    for ob in sorted(objects,key=lambda ob:ob.name):
        digest.update(ob.name.encode())
        digest.update(np.asarray(ob.matrix_world,'f').tobytes())
        if ob.type!='MESH':
            continue
        n += 1
        m = ob.data
        for data in (read(m.vertices,'co',3),read(m.edges,'vertices',2,'i'),
                     read(m.loops,'vertex_index',1,'i'),read(m.polygons,'loop_start',1,'i'),
                     read(m.polygons,'material_index',1,'i'),read(m.corner_normals,'vector',3)):
            digest.update(data.tobytes())
        for layer in m.uv_layers:
            digest.update(layer.name.encode())
            digest.update(read(layer.uv,'vector',2).tobytes())
        digest.update(str([a.name for a in m.materials]).encode())
        for field in ('press','tone','rut','ridge','edge_m','tone12','cut12','use12'):
            if field in m.attributes:
                attr = m.attributes[field]
                prop,width = ('value',1) if attr.data_type=='FLOAT' else ('vector',3)
                digest.update(read(attr.data,prop,width).tobytes())
    sun = s.objects['M01.sun']
    light = [sun.data.energy,sun.data.angle,list(sun.data.color),list(map(list,sun.matrix_world)),
             s.world.node_tree.nodes['Background'].inputs['Strength'].default_value,
             s.view_settings.exposure,s.view_settings.look,s.view_settings.view_transform]
    print('FIXED',n,digest.hexdigest(),flush=True)
    return dict(count=n,meshes=digest.hexdigest(),light=light,libs=sorted(i.filepath for i in bpy.data.libraries))


def report():
    rows = {}
    for ob in sorted(mill,key=lambda ob:ob.name):
        obj = ob.evaluated_get(graph)
        row = dict(base=len(ob.data.loop_triangles),evaluated=len(obj.data.loop_triangles))
        row['modifiers'] = [[m.type,m.segments,m.width,m.limit_method,m.edge_weight] for m in ob.modifiers]
        if ob in targets:
            row['check'] = summary(ob)
        elif ob.modifiers:
            row['check'] = mesh_report(obj)
        rows[ob.name] = row
    print('COST',sum(len(r['modifiers']) for r in rows.values()),
          sum(r['base'] for r in rows.values()),sum(r['evaluated'] for r in rows.values()),flush=True)
    return dict(fixed=state(),rows=rows)


if mode in ('initial','check','save','verify'):
    if mode in ('check','save'):
        for ob in targets:
            change(ob)
    data = report()
    arrays = {o.name+'/'+u.name:read(u.uv,'vector',2) for o in mill if o.modifiers
              for u in o.evaluated_get(graph).data.uv_layers}
    np.savez(out/(mode+'.npz'),**arrays)
    # Как в stage3, UV после двух независимых пересчётов Bevel сравниваем с допуском.
    def stable(row):
        return {k:v for k,v in row.items() if k!='uv'}
    def compare_rows(left,right,objects,file):
        with np.load(out/(file+'.npz')) as archive:
            diff = []
            for o in objects:
                a,b = left[o.name].copy(),right[o.name].copy()
                x,y = a.pop('check',{}),b.pop('check',{})
                assert a==b and stable(x)==stable(y),o.name
                assert x.get('uv',{}).keys()==y.get('uv',{}).keys()
                for layer in x.get('uv',{}):
                    k = o.name+'/'+layer
                    diff.append(np.abs(arrays[k]-archive[k]).ravel())
            delta = np.concatenate(diff)
            print('UV',file,len(delta),np.percentile(delta,[50,95,100]),flush=True)
            assert delta.max()<=1e-5
    payload = json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)
    (out/(mode+'.json')).write_text(payload,'utf8')
    if mode!='initial':
        old = json.loads((out/'initial.json').read_text('utf8'))
        assert data['fixed']==old['fixed']
        compare_rows(old['rows'],data['rows'],[o for o in mill if o not in targets],'initial')
        for ob in mill:
            a,b = old['rows'][ob.name],data['rows'][ob.name]
            if ob not in targets:
                continue
            assert a['base']==b['base'] and a['evaluated']>b['evaluated']
            a,b = a['check'],b['check']
            for k in ('slots','boundary','multi','winding','tiny','bad_normals','reversed_corners'):
                assert a[k]==b[k],(k,ob.name)
            assert set(a['materials'])==set(b['materials'])
            assert not b['invalid_material'] and not b['tiny']
            for k in ('srubUV','projUV'):
                assert not b['uv'][k]['invalid'] and b['uv'][k]['collapsed']<=a['uv'][k]['collapsed']
    if mode in ('save','verify'):
        compare_rows(json.loads((out/'check.json').read_text('utf8'))['rows'],data['rows'],mill,'check')
    if mode=='save':
        s.render.filepath = '//Mill-v17/'
        assert bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False)=={'FINISHED'}
    else:
        record,items = export()
        doc = json.loads(ref.read_text('utf8'))
        if record!=doc:
            print('DIFF',[(i,j) for k in ('parts','modules') for i,j in zip(record[k],doc[k]) if i!=j])
        assert record==doc
        audit(record,items)
        lift()

def roundtrip():
    # Только вычисленные статические снимки в собственных XYZ на кадре 1.
    copies = [(o.name.split('.')[1],bpy.data.meshes.new_from_object(
        o.evaluated_get(graph),preserve_all_data_layers=True,depsgraph=graph)) for o in targets]
    scene = bpy.data.scenes.new('Test17')
    bpy.context.window.scene = scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    for name,m in copies:
        obj = bpy.data.objects.new('Test17_'+name,m)
        scene.collection.objects.link(obj)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        update()
        filename = str(out/(name+'17.fbx'))
        assert bpy.ops.export_scene.fbx(filepath=filename,use_selection=True,object_types={'MESH'},
            use_mesh_modifiers=False,mesh_smooth_type='FACE',use_tspace=False,bake_anim=False,
            axis_forward='-Y',axis_up='Z',path_mode='STRIP',embed_textures=False)=={'FINISHED'}
        scene.collection.objects.unlink(obj)
        assert bpy.ops.import_scene.fbx(filepath=filename,use_custom_normals=True,
                                       use_image_search=False)=={'FINISHED'}
        update()
        incoming, = list(scene.objects)
        assert np.allclose(np.array(incoming.matrix_world),np.eye(4),atol=1e-6,rtol=0)
        n = incoming.data
        def fields(mesh,prefix):
            xyz = read(mesh.vertices,'co',3)
            np.save(out/(prefix+name+'.npy'),xyz)
            return dict(xyz=xyz,loops=read(mesh.loops,'vertex_index',1,'i'),
                        starts=read(mesh.polygons,'loop_start',1,'i'),
                        slot=read(mesh.polygons,'material_index',1,'i'),
                        normals=read(mesh.corner_normals,'vector',3),
                        **{u.name:read(u.uv,'vector',2) for u in mesh.uv_layers})
        a,b = fields(m,'out'),fields(n,'in')
        print('FBX',name,len(m.vertices),len(n.vertices),len(m.polygons),len(n.polygons),
              list(a),list(b),flush=True)
        assert set(a)==set(b)
        for k,x in a.items():
            delta = abs(x-b[k]).max()
            print('DELTA',k,delta,flush=True)
            assert delta<=dict(normals=.001,xyz=1e-5,srubUV=1e-6,projUV=1e-6).get(k,0)
        scene.collection.objects.unlink(incoming)


if mode=='fbx':
    roundtrip()

if mode=='roofcost':
    # Дранка основного сруба, подшивка и конёк (board из srub_lib).
    house = obs['mill.house'].data
    tri = read(house.loop_triangles,'vertices',3,'i')
    slot = house.materials.find('M01.srub_roof')
    assert slot>=0
    tri = tri[read(house.loop_triangles,'material_index',1,'i').ravel()==slot]
    labels = np.arange(len(house.vertices))
    while True:
        orig = labels.copy()
        np.minimum.at(labels,tri,labels[tri].min(axis=1)[:,None])
        labels = labels[labels]
        if np.array_equal(labels,orig):
            break
    ids,counts = np.unique(labels[tri[:,0]],return_counts=True)
    z = read(house.vertices,'co',3)[tri[:,0],2]
    print('HOUSE roof',len(tri),Counter(counts.tolist()),z.min(),z.max())
    for ob in targets[:2]:
        data = tagged(ob)
        _,parts = plan(ob)
        slots = read(ob.data.polygons,'material_index',1,'i').ravel()
        roof = ob.data.materials.find('M01.srub_roof')
        selected = [k for k,n in Counter(parts[slots==roof]).items() if n==4 and (parts==k).sum()==6]
        print('ROOF',ob.name,len(selected),int(np.isin(data['ids'],selected).sum()),flush=True)
