"""Бендзин v18 · подгонка кровель. Один режим на процесс Blender."""
import types
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
# Служебные копии в памяти для v18. Исходные модули прежних версий остаются без изменений.
scene_file = Path(bpy.data.filepath)
assert scene_file.name == 'Bedzin mill v18.blend' and not scene_file.is_symlink()
work = scene_file.parent/'Mill-v18'
assert work.is_dir() and not work.is_symlink()
for name in ('mill_site','yard_export','gate_uv'):
    text = Path(__file__).with_name(name+'.py').read_text('utf8')
    if name != 'gate_uv':
        last = 'v11'
        token = f"'Bedzin mill {last}.blend')"
        assert text.count(token)==1
        text = text.replace(token, "'Bedzin mill v18.blend')")
    if name == 'mill_site':
        text = text.replace("out=path.parent/(", "out=path.parent/('Mill-v18' if path.stem.endswith('v18') else ")
    module = types.ModuleType(name)
    module.__file__ = str(Path(__file__).with_name(name+'.py'))
    sys.modules[name] = module
    exec(compile(text,module.__file__,'exec'),module.__dict__)
from mill_site import s,path,out,setup,camera,render
from gate_uv import read
from yard_export import local,export,audit
from mathutils.bvhtree import BVHTree


mode = sys.argv[-1]
source = path.with_name('Bedzin mill v17.blend')
ref = path.parent/'Mill-v17'/'bedzin_mill.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert not path.samefile(source)
assert sha(source)=='4e147b8cc0c27971c169c3b6e6b23b6a70579b2779fdeb8764a7f485d2cf7454'
assert sha(ref)==sha(out/ref.name)=='18b2b8c2a0c3723da1773912ffffc6ff48ef06a3c56b32a67a255a87bfa2dc2f'

import runpy
from mathutils import Vector as V
sys.path.insert(0,str(Path(__file__).parent))
import roof_audit17 as survey

if mode not in ('verify','afterqa','final','motion','extract'):
    assert sha(path)==sha(source)
s.frame_set(1)
obs = {o['pcg_id']:o for o in s.objects if 'pcg_id' in o}
graph = bpy.context.evaluated_depsgraph_get()
update = bpy.context.view_layer.update
affected = ('mill.house','mill.gallery','mill.hoist','miller_home.cross_roof',
            'miller_home.long_roof','miller_home.porch','grain_store.loft',
            'flour_store.canopy','utility_shed','cart_shelter')


def pictures():
    setup()
    for group in s.collection.children:
        if not group.name.startswith(('M01','M03')):
            group.hide_render = True
    for name in ('valley_land','valley_roads','valley_brook'):
        s.collection.objects.link(s.objects[name])
    s.cycles.seed = 18
    s.cycles.adaptive_threshold = .028
    def shot(name,root,eye,aim,lens):
        mat = local@obs[root].matrix_world
        camera('M01.r18'+name,mat@V(eye),mat@V(aim),lens)
        render('r18'+name,mode+'-',*((672,420,5) if mode=='preview' else (1440,900,32)))
    shot('home','miller_home',(-16,1.1,10.8),(-3.12,-.2,3.98),42)
    shot('front','miller_home',(-8.1,-3.9,7),(-4.65,-4.04,4.78),53)
    shot('long','miller_home',(6.7,-6,9.4),(5,.1,4.43),44)
    shot('mill','mill',(-6.9,4.18,5.75),(-3.95,3.1,3.2),56)
    shot('grain','grain_store',(6.8,-1.7,7.86),(2.06,-2.36,4.35),51)
    shot('flour','flour_store',(2.98,-6.8,6.52),(2.37,-1.35,3.61),52)
    shot('porch','miller_home',(3.7,-5,4.8),(2,-2.74,2.52),50)
    shot('gallery','mill',(8.82,-5.7,5.52),(4.83,-3.9,2.63),49)
    shot('hoist','mill',(5.6,-7.7,7.69),(1.4,-4.48,4.84),45)
    shot('shed','utility_shed',(2.88,-5.27,5.9),(0,-.28,2.67),34)
    shot('cart','cart_shelter',(4.73,-7.2,6.98),(0,0,2.91),33)
    shot('water','mill',(10.1,-22.35,1.86),(.05,-4.05,1.04),38.5)

if mode in ('before','preview','final'):
    pictures()


# В локальных осях модуля, высота от пола. Сверено с homestead.pitchroof.
gable = {
    'miller_home.cross_roof': (0,-3.12,3.58,2.4,2.84,46,(800,10552)),
    'miller_home.long_roof': (1,1.30,2.96,2.775,2.54,26,(448,9352)),
    'grain_store.loft': (0,0.,3.19,3.25,2.93,62,()),
    'flour_store.canopy': (1,0.,2.81,2.18,1.84,42,(736,6008)),
}


def connected(m):
    edges = read(m.edges,'vertices',2,'i')
    ids = np.arange(len(m.vertices))
    while True:
        prev = ids.copy()
        np.minimum.at(ids,edges,ids[edges].min(axis=1)[:,None])
        ids = ids[ids]
        if np.array_equal(ids,prev):
            break
    order = np.argsort(ids,kind='stable')
    keys,starts = np.unique(ids[order],return_index=True)
    return dict(zip(keys,np.split(order,starts[1:])))


def trim_gable(key,v,pieces):
    axis,c,h,half,rise,num,beams = gable[key]
    # Сдвиг вдоль волокон с сохранением нижнего торца и прогиба пласти.
    for j in range(num):
        start = 16*j + (32 if num!=26 and 2*j>=num else 0)
        idx = pieces[start]
        assert len(idx)==16,(key,start)
        q = v[idx].reshape(4,4,3)
        assert np.all(q[3,:,2]>q[0,:,2]) and np.ptp(q[:,:,axis])<.25
        top = h+rise*(1-np.abs(q[3,:,axis]-c)/half)+.008
        z = q[:,:,2]
        t = (z-z[0])/(z[3]-z[0])
        z += t*(top-z[3])
        v[idx] = q.reshape(-1,3)
    for i in beams:
        # Только наружное верхнее ребро карнизного бруса.
        idx = pieces[i]
        q = v[idx]
        assert len(idx)==8
        q[:,2] = np.minimum(q[:,2],h+rise*(1-np.abs(q[:,axis]-c)/half)+.012)
        v[idx] = q


def trim_house(v,pieces):
    slope = np.tan(np.deg2rad(42))
    for k in (23254,25621,50175,52782):
        # Один закон деформации и для ствола, и для двух отделённых торцов.
        end = k+len(pieces[k])
        assert len(pieces[end])==len(pieces[end+49])==49
        idx = np.r_[pieces[k],pieces[end],pieces[end+49]]
        q = v[idx]
        for sign in (-1,1):
            x = sign*q[:,0]
            reach = x.max()
            falloff = np.clip((x-3.23)/(reach-.075-3.23),0,1)
            q[:,0] -= sign*falloff*np.maximum(0,(q[:,2]+slope*reach-6.586)/slope)
        v[idx] = q
    # Убираем высокие места подшивки под тонкой дранкой. Парные вершины
    # одной доски опускаются вместе, с неизменной толщиной.
    for start in (115818,134642):
        for j in range(25):
            idx = pieces[start+j*16]
            assert len(idx)==16
            q = v[idx].reshape(-1,2,3)
            assert np.ptp(q[:,:,0])>4
            delta = np.maximum(0,np.max(q[:,:,2]+slope*abs(q[:,:,0]),axis=1)-6.641)
            q[:,:,2] -= delta[:,None]
            v[idx] = q.reshape(-1,3)


    # Ряды над продольным бревном. Только внутренняя кромка,
    # где продольные щели случайно выстроились в линию.
    for k in (117754,117766,118438,118450):
        idx = pieces[k]
        assert len(idx)==12
        near = idx[np.abs(v[idx,1]-2.066)<.015]
        assert len(near)==6
        v[near,1] += .007 if k in (117766,118450) else -.007


    for k in (117346,117358,118042,118054):
        idx = pieces[k]
        near = idx[np.abs(v[idx,1]+.96)<.03]
        assert len(near)==6
        v[near,1] += .009 if k in (117358,118054) else -.009


    # У выхода тали к скату оставляем теневой шов без сквозного просвета.
    for left,right in ((125686,125698),(126358,126370),(127030,127042),
                       (127702,127714),(128374,128386),(129046,129058)):
        for k,sign in ((left,-1),(right,1)):
            idx = pieces[k]
            assert len(idx)==12
            edge = idx[(v[idx,1]-v[idx,1].mean())*sign>0]
            assert len(edge)==6
            v[edge,1] += .009*sign


def small_roof(key,v,pieces,slots):
    if key=='utility_shed':
        # Высокая кромка настила у заднего свеса.
        idx = pieces[35356]
        assert len(idx)==192 and np.ptp(v[idx,0])>5
        v[idx,2] -= .004
    mill = key.startswith('mill.')
    count = 0
    for start,idx in pieces.items():
        p = v[idx]
        lo,hi = p.min(axis=0),p.max(axis=0)
        mid = (lo+hi)*.5
        if start in slots and len(idx)==(8 if mill else 12) and hi[2]>1.9:
            count += 1
            if mill:
                # На торцевых рядах сохраняем вылет. Расширение в сторону
                # соседа компенсирует прорезь между фасками.
                low,high = ((-4.93,2.24) if key=='mill.gallery' else (-5.76,-2.93))
                side = np.sign(p[:,1]-mid[1])
                p[:,1] = np.clip(p[:,1]+side*.0031,low-.0002,high+.0002)
            else:
                # Дранка сарая и навеса. Боковины слегка расширены снизу,
                # верх сохраняет узкую тень между соседними дощечками.
                side = np.sign(p[:,0]-mid[0])
                outer = 2.734 if key=='utility_shed' else 3.60
                extra = np.tile([.0055,.0055,.0010,.0010],3)
                p[:,0] = np.clip(p[:,0]+side*extra,-outer,outer)
            v[idx] = p
        elif key=='mill.gallery' and len(idx)==8 and np.linalg.norm(mid-[3.99,-1.355,2.75])<.005:
            v[idx,2] -= .015
        elif key=='mill.hoist' and len(idx)==8:
            if abs(mid[1]+5.72)<.001 and mid[2]>4.6:
                v[idx,2] -= .014
            if abs(mid[1]+3.06)<.001 and mid[2]>4.6:
                v[idx,2] -= .022
                if mid[0]>2:
                    v[idx[p[:,0]>3],0] -= .074
    print('SHINGLES',key,count,flush=True)
    assert count==dict(zip(('mill.gallery','mill.hoist','utility_shed','cart_shelter'),
                           (564,446,570,730)))[key]


def change(key):
    o = obs[key]
    m = o.data
    assert not o.library and not m.library and m.users==1 and not m.has_custom_normals
    mat = np.array(obs[key.split('.')[0]].matrix_world.inverted()@o.matrix_world)
    orig = read(m.vertices,'co',3)
    v = orig@mat[:3,:3].T+mat[:3,3]
    before = v.copy()
    pieces = connected(m)
    if key in gable:
        trim_gable(key,v,pieces)
        if key=='miller_home.long_roof':
            # Заглубить торец конька в соседний скат, не сдвигая свободный конец.
            idx = np.r_[pieces[18256],pieces[18781]]
            v[idx,0] -= .024*np.clip((-v[idx,0]-1.85)/.55,0,1)
    elif key=='mill.house':
        trim_house(v,pieces)
    elif key=='miller_home.porch':
        for k in (40,56):
            idx = pieces[k]
            if abs(v[idx,2].max()-2.57)<.001:
                v[idx,2] = np.minimum(v[idx,2],2.721+.2285*(v[idx,1]+1.565)+.018)
    else:
        tris = read(m.loop_triangles,'vertices',3,'i')
        slot = read(m.loop_triangles,'material_index',1,'i').ravel()
        mask = set(tris[slot==2].ravel())
        small_roof(key,v,pieces,{k for k,idx in pieces.items() if mask.intersection(idx)})
    delta = (v-before)@np.linalg.inv(mat[:3,:3]).T
    dist = np.linalg.norm(delta,axis=1)
    print('MOVE',key,int((dist>1e-6).sum()),dist.max(),flush=True)
    assert 0<dist.max()<.35
    m.vertices.foreach_set('co',(orig+delta).astype('f').ravel())
    m.update()


if mode in ('trial','check','save'):
    for key in affected:
        change(key)
    update()
if mode in ('trial','extract'):
    survey.extract(out/'roofs')
if mode in ('beforeqa','afterqa'):
    skill = Path(sys.argv[-2])
    assert skill.name=='environment-art-pipeline'
    col = bpy.data.collections.new('QA18')
    s.collection.children.link(col)
    for ob in [obs[k] for k in affected]:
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
        for data in (read(m.vertices,'co',3) if ob.get('pcg_id') not in affected else np.array([len(m.vertices)]),read(m.edges,'vertices',2,'i'),
                     read(m.loops,'vertex_index',1,'i'),read(m.polygons,'loop_start',1,'i'),
                     read(m.polygons,'material_index',1,'i'),read(m.corner_normals,'vector',3) if ob.get('pcg_id') not in affected else np.array([len(m.corner_normals)])):
            digest.update(data.tobytes())
        for layer in m.uv_layers:
            digest.update(layer.name.encode())
            digest.update(read(layer.uv,'vector',2).tobytes())
        digest.update(str([a.name for a in m.materials]).encode())
        for field in ('press','tone','rut','ridge','edge_m','tone12','cut12','use12','edge17_light','edge17_main'):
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


def verify():
    fixed = state()
    old = json.loads((out/'initial.json').read_text('utf8')) if mode!='initial' else None
    if old:
        assert old['fixed']==fixed
    geo = {}
    for key in affected:
        o = obs[key]
        ev = o.evaluated_get(graph).data
        xyz = read(ev.vertices,'co',3)
        f = read(ev.loop_triangles,'vertices',3,'i')
        slots = read(ev.loop_triangles,'material_index',1,'i')
        normals = read(ev.corner_normals,'vector',3)
        assert np.isfinite(xyz).all() and np.isfinite(normals).all()
        def cross(v):
            a,b,c = v[f].astype(float).transpose(1,0,2)
            return np.cross(b-a,c-a)
        if old:
            with np.load(out/('ref-'+key+'.npz')) as orig:
                assert np.array_equal(f,orig['f']) and np.array_equal(slots,orig['slots'])
                assert (np.einsum('ij,ij->i',cross(xyz),cross(orig['xyz']))>0).all(),key
                for uv in ev.uv_layers:
                    diff = abs(read(uv.uv,'vector',2)-orig[uv.name])
                    print('UV',key,uv.name,diff.max(),flush=True)
                    assert np.isfinite(diff).all()
                if key=='mill.house':
                    assert np.array_equal(xyz[153550:],orig['xyz'][153550:])
        else:
            np.savez(out/('ref-'+key+'.npz'),xyz=xyz,f=f,slots=slots,
                     **{u.name:read(u.uv,'vector',2) for u in ev.uv_layers})
        geo[key] = [len(f),hashlib.sha256(xyz.tobytes()+normals.tobytes()).hexdigest()]
    payload = json.dumps(dict(fixed=fixed,geo=geo),indent=2,ensure_ascii=False)
    (out/(mode+'.json')).write_text(payload,'utf8')
    if mode in ('save','verify'):
        assert payload==(out/'check.json').read_text('utf8')
    if mode=='save':
        s.render.filepath = '//Mill-v18/'
        assert bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False)=={'FINISHED'}
    else:
        record,items = export()
        doc = json.loads(ref.read_text('utf8'))
        if record!=doc:
            print('DIFF',[(i,j) for k in ('parts','modules') for i,j in zip(record[k],doc[k]) if i!=j])
        assert record==doc
        audit(record,items)
        lift()


if mode in ('initial','check','save','verify'):
    verify()
if mode=='motion':
    runpy.run_path(str(Path(__file__).with_name('check.py')))
