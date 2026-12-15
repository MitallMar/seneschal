"""Бендзин v16 · проба бута склада муки. Один режим на процесс Blender."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
# Служебные копии для v16. Исходные модули прежних версий остаются без изменений.
scene_file = Path(bpy.data.filepath)
assert scene_file.name == 'Bedzin mill v16.blend' and not scene_file.is_symlink()
work = scene_file.parent/'Mill-v16'
assert work.is_dir() and not work.is_symlink()
helpers = work/'checks16'
helpers.mkdir(exist_ok=True)
assert not helpers.is_symlink() and helpers.resolve().parent == work.resolve()
for name in ('mill_site','yard_export','gate_uv'):
    text = Path(__file__).with_name(name+'.py').read_text('utf8')
    if name != 'gate_uv':
        last = 'v11'
        token = f"'Bedzin mill {last}.blend')"
        assert text.count(token)==1
        text = text.replace(token, "'Bedzin mill v16.blend')")
    if name == 'mill_site':
        text = text.replace("out=path.parent/(", "out=path.parent/('Mill-v16' if path.stem.endswith('v16') else ")
    dest = helpers/(name+'.py')
    if dest.exists():
        assert dest.read_text('utf8') == text
    else:
        with dest.open('x',encoding='utf8') as f:
            f.write(text)
sys.path.insert(0,str(helpers))
from mill_site import s,path,out,setup,camera,render
from gate_uv import read,mesh_report
from yard_export import local,export,audit
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V

mode = sys.argv[-1]
source = path.with_name('Bedzin mill v15.blend')
ref = path.parent/'Mill-v15'/'bedzin_mill.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert not path.samefile(source)
assert sha(source)=='13f93beccaf4c36c8472cc8c40ab50b0bb3ace761cd7d427d430bcd45f2339bb'
assert sha(ref)==sha(out/ref.name)=='18b2b8c2a0c3723da1773912ffffc6ff48ef06a3c56b32a67a255a87bfa2dc2f'
if mode not in ('verify','final','fbx','qa','scope','cost'):
    assert sha(path)==sha(source)
s.frame_set(1)
obs = {o['pcg_id']:o for o in s.objects if 'pcg_id' in o}
home = obs['flour_store']
assert not home.library and not home.data.library and not home.modifiers and home.data.users==1
base = local@home.matrix_world
update = bpy.context.view_layer.update


def isolate():
    for group in s.collection.children:
        if not group.name.startswith(('M01','M03')):
            group.hide_render = True
    for name in ('valley_land','valley_roads','valley_brook'):
        s.collection.objects.link(s.objects[name])


def pictures(prefix,preview=False):
    setup()
    isolate()
    s.cycles.adaptive_threshold = .031
    def shot(name,eye,target,lens):
        name = 'plinth_'+name
        camera('M01.'+name,base@V(eye),base@V(target),lens)
        render(name,prefix+'-',*( (672,420,6) if preview else (1536,960,36) ))
    shot('corner',(4.01,-3.61,.14),(2.72,-2.16,-.26),43)
    shot('wall',(4.48,-1.98,.12),(2.86,-1.32,-.24),48)
    shot('door',(3.88,3.54,.02),(2.62,2.1,-.28),46)
    shot('side',(-5.4,-3.5,.51),(-2.76,-.77,-.18),40)
    shot('walk',(6.28,-5.43,1.23),(2.31,-1.46,.32),36)
    shot('store',(6.21,-11.28,3.55),(0,-.8,1.89),38)


if mode=='preview':
    pictures('preview',True)


# Исходная кладка идёт первой, после сборки — последней.
START = 584
NTRI = 900
STONE = 50126
FIRST = 92064

def groups(ids):
    order = np.argsort(ids,kind='stable')
    return np.split(order,np.flatnonzero(np.diff(ids[order]))+1)


def collect():
    m = home.data
    m.calc_loop_triangles()
    xyz = read(m.vertices,'co',3)
    tri = read(m.loop_triangles,'vertices',3,'i')
    mats = read(m.loop_triangles,'material_index',1,'i').ravel()
    assert np.array_equal(np.isin(mats,[11,12]),np.arange(len(mats))<FIRST)
    assert tri[:FIRST].max()<STONE and tri[FIRST:].min()==STONE
    xyz,tri,mats = xyz[:STONE],tri[:FIRST],mats[:FIRST]
    a,b,c = xyz[tri].astype(float).transpose(1,0,2)
    zero = (np.cross(b-a,c-a)==0).all(1)
    print('ZERO',np.unique(mats[zero],return_counts=True))
    labels = np.arange(len(xyz),dtype='i')
    while True:
        prev = labels.copy()
        np.minimum.at(labels,tri,labels[tri].min(axis=1)[:,None])
        labels = labels[labels]
        if np.array_equal(prev,labels):
            break
    _,blocks = np.unique(labels,return_inverse=True)
    print('BOUNDS',xyz.min(0),xyz.max(0),base,'ATTR',[(a.name,a.domain) for a in m.attributes])
    print('MATS',[(i,x.name,int((mats==i).sum())) for i,x in enumerate(m.materials) if i in mats])
    for mat in np.unique(mats):
        print('NODES',mat,[(n.type,n.attribute_name if n.type=='ATTRIBUTE' else '') for n in m.materials[mat].node_tree.nodes])
    print('SIZE',np.unique(np.bincount(blocks),return_counts=True),flush=True)
    np.savez(out/'original.npz',xyz=xyz,tri=tri,mats=mats,blocks=blocks,
             tone=read(m.attributes['lograndom'].data,'value',1).ravel()[:STONE])


if mode in ('before','extract'):
    collect()
if mode=='before':
    pictures('before')


def prefix(m):
    slots = read(m.polygons,'material_index',1,'i').ravel()
    stop = int(np.flatnonzero(np.isin(slots,[11,12]))[0])
    assert np.isin(slots[stop:],[11,12]).all() and len(m.materials)==17
    end = m.polygons[stop].loop_start
    ids = read(m.loops,'vertex_index',1,'i').ravel()
    assert ids[:end].max()<START and ids[end:].min()==START
    return stop,end


def compose(hi,low=None):
    # Собрать прежний верх по исходным полигонам без повторной триангуляции.
    stop = next(i for i,t in enumerate(hi.polygons) if t.material_index not in (11,12))
    end = hi.polygons[stop].loop_start
    v = read(hi.vertices,'co',3)[STONE:]
    f = read(hi.loops,'vertex_index',1,'i').ravel()[end:]-STONE
    counts = read(hi.polygons,'loop_total',1,'i').ravel()[stop:]
    smooth = read(hi.polygons,'use_smooth',1,bool).ravel()[stop:]
    slots = read(hi.polygons,'material_index',1,'i').ravel()[stop:]
    assert len(v)==START and min(f)==0 and not np.isin(slots,[11,12]).any()
    if low:
        v = np.concatenate((v,read(low.vertices,'co',3)))
        f = np.concatenate((f,read(low.loops,'vertex_index',1,'i').ravel()+START))
        counts = np.concatenate((counts,np.full(len(low.polygons),3,'i')))
        smooth = np.concatenate((smooth,np.zeros(len(low.polygons),bool)))
        slots = np.concatenate((slots,read(low.polygons,'material_index',1,'i').ravel()+11))
    m = bpy.data.meshes.new('M16.Mill' if low else 'Upper')
    m.vertices.add(len(v))
    m.vertices.foreach_set('co',v.ravel())
    m.loops.add(len(f))
    m.loops.foreach_set('vertex_index',f)
    m.polygons.add(len(counts))
    m.polygons.foreach_set('loop_start',np.cumsum(counts,dtype='i')-counts)
    for i,mat in enumerate(hi.materials):
        m.materials.append(low.materials[i-11] if low and i in (11,12) else mat)
    m.polygons.foreach_set('material_index',slots)
    m.polygons.foreach_set('use_smooth',smooth)
    m.update(calc_edges=True)
    for layer in hi.uv_layers:
        uv = read(layer.uv,'vector',2)[end:]
        if low:
            uv = np.concatenate((uv,read(low.uv_layers[0].uv,'vector',2)))
        m.uv_layers.new(name=layer.name).uv.foreach_set('vector',uv.ravel())
    m.uv_layers.active_index = hi.uv_layers.active_index
    for layer in hi.uv_layers:
        if layer.active_render:
            m.uv_layers[layer.name].active_render = True
    for field in ('lograndom','hgt'):
        x = read(hi.attributes[field].data,'value',1).ravel()[STONE:]
        if low:
            x = np.concatenate((x,read(low.attributes[field].data,'value',1).ravel()))
        m.attributes.new(field,'FLOAT','POINT').data.foreach_set('value',x)
    m.update()
    return m


def surround(hi):
    upper = home.copy()
    upper.data = compose(hi)
    home.users_collection[0].objects.link(upper)
    update()


def build():
    hi = home.data
    model = np.load(out/'model.npz',allow_pickle=False)
    ids,faces,uv = (model[k] for k in ('ids','faces','uv'))
    src = np.load(out/'original.npz',allow_pickle=False)
    assert np.array_equal(read(hi.vertices,'co',3)[:STONE],src['xyz'])
    m = bpy.data.meshes.new('M16.Бут склада муки')
    p = src['xyz'][ids]
    # При совпадении полярных направлений вернуть точные габариты блока.
    for a,b in zip(groups(src['blocks']),groups(src['blocks'][ids])):
        x = src['xyz'][a]
        y = p[b]
        if not (np.array_equal(x.min(0),y.min(0)) and np.array_equal(x.max(0),y.max(0))):
            p[b] = x.min(0)+(y-y.min(0))/np.ptp(y,axis=0)*np.ptp(x,axis=0)
    m.from_pydata(p.tolist(),[],faces.tolist())
    for i in (11,12):
        m.materials.append(hi.materials[i])
    sizes = np.bincount(src['blocks'])
    slots = (sizes[model['block']]==8).astype('i')
    m.polygons.foreach_set('material_index',slots)
    m.uv_layers.new(name='srubUV').uv.foreach_set('vector',uv.ravel())
    # Забутовка использует старую проекцию. Её 48 треугольника сохранены.
    orig = read(hi.uv_layers['projUV'].uv,'vector',2)
    loops = read(hi.loop_triangles,'loops',3,'i')
    proj = uv.copy()
    proj[slots==1] = orig[loops[:FIRST][src['mats']==12]]
    m.uv_layers.new(name='projUV').uv.foreach_set('vector',proj.ravel())
    m.uv_layers.active_index = 0
    m.uv_layers[0].active_render = True
    for attr in ('lograndom','hgt'):
        values = read(hi.attributes[attr].data,'value',1).ravel()
        m.attributes.new(attr,'FLOAT','POINT').data.foreach_set('value',values[ids])
    m.update()
    if mode in ('plain','bake','try'):
        surround(hi)
    home.data = m
    update()


def shape():
    hi = np.load(out/'original.npz',allow_pickle=False)
    model = np.load(out/'model.npz',allow_pickle=False)
    mesh = home.data
    v = read(mesh.vertices,'co',3)
    f = read(mesh.loops,'vertex_index',1,'i').reshape(-1,3)
    drift = abs(v-hi['xyz'][model['ids']]).max()
    print('MAX ADJUSTMENT',drift,flush=True)
    assert drift<.0021 and np.array_equal(f,model['faces'])
    assert np.array_equal(read(mesh.uv_layers['srubUV'].uv,'vector',2).reshape(-1,3,2),model['uv'])
    def tree(p,t):
        i,j = np.unique(t.ravel(),return_inverse=True)
        return BVHTree.FromPolygons(p[i].tolist(),j.reshape(-1,3).tolist(),all_triangles=True)
    before,after = [],[]
    p,tri = hi['xyz'],hi['tri']
    blocks = hi['blocks']
    groups_hi = groups(blocks[tri[:,0]])
    groups_lo = groups(model['block'])
    assert len(groups_hi)==len(groups_lo)==243
    worst = []
    for k,(g,h) in enumerate(zip(groups_hi,groups_lo)):
        t,q = tri[g],f[h]
        i,j = np.unique(t),np.unique(q)
        if len(i)==8:
            continue
        a,b = p[i],v[j]
        assert np.allclose(a.min(0),b.min(0),atol=.000001,rtol=0)
        assert np.allclose(a.max(0),b.max(0),atol=.000001,rtol=0)
        target = tree(v,q)
        d = [target.find_nearest(V(x))[3]*1000 for x in a]
        before.extend(d)
        source_tree = tree(p,t)
        e = [source_tree.find_nearest(V(x))[3]*1000 for x in v[q].mean(1)]
        after.extend(e)
        worst.append((max(d),k,int(np.argmax(d)),max(e),a.mean(0).round(2).tolist()))
    print('WORST',sorted(worst,reverse=True)[:6])
    for name,values in [('HIGH → LOW',before),('CENTERS → HIGH',after)]:
        print(name,len(values),np.percentile(values,[50,95,99,100]),'over 10 mm',sum(x>10 for x in values))
    report = mesh_report(home)
    print('MESH',report,flush=True)
    assert not any(report[k] for k in ('tiny','bad_normals','reversed_corners','boundary',
                     'multi','loose_vertices','loose_edges','winding','invalid_material'))
    uv = report['uv']['srubUV']
    assert not any(uv[k] for k in ('negative','collapsed','outside','invalid'))
    return report


if mode=='plain':
    build()
    shape()
    pictures('plain')


SIZE = 2048


def transfer():
    # Перенос нормали с ближайшей грани только того же камня. Рабочая карта в XYZ склада муки.
    hi = np.load(out/'original.npz',allow_pickle=False)
    model = np.load(out/'model.npz',allow_pickle=False)
    p,t = hi['xyz'],hi['tri']
    m = home.data
    xyz = read(m.vertices,'co',3)
    faces = model['faces']
    uv = model['uv'].astype(float)*SIZE
    a,b,c = xyz[faces].transpose(1,0,2)
    normals = np.cross(b-a,c-a)
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    pix = np.zeros((SIZE,SIZE,4),'f')
    pix[:,:,:3] = [.5,.5,1]
    clipped = covered = 0
    for g,h in zip(groups(hi['blocks'][t[:,0]]),groups(model['block'])):
        if len(g)==12:
            continue
        ii,jj = np.unique(t[g].ravel(),return_inverse=True)
        tree = BVHTree.FromPolygons(p[ii].tolist(),jj.reshape(-1,3).tolist(),all_triangles=True)
        # Растеризация центров текселей пакетом для блока.
        origin = np.floor(uv[h].min(1)).astype('i')
        width,height = (np.ceil(uv[h].max(1)).astype('i')-origin).T
        count = width*height
        label = np.repeat(np.arange(len(h)),count)
        offset = np.arange(len(label))-np.repeat(np.cumsum(count)-count,count)
        x,y = origin[label].T
        x += offset%width[label]
        y += offset//width[label]
        v = uv[h]
        proj = np.linalg.inv(v[:,1:]-v[:,:1])
        ab = np.einsum('ij,ijk->ik',np.column_stack((x,y))+.5-v[label,0],proj[label])
        weights = np.column_stack((1-ab.sum(1),ab))
        use = (weights>=0).all(1)
        x,y,j = x[use],y[use],h[label[use]]
        q = np.einsum('ij,ijk->ik',weights[use],xyz[faces[j]]).tolist()
        n = np.asarray([tree.find_nearest(pt)[1][:] for pt in q],dtype='f').reshape(-1,3)
        dot = (normals[j]*n).sum(1)
        # В узких впадинах не переносить обратную сторону и скользящие нормали.
        w = np.clip((dot-.46)*2.65,0,1)[:,None]
        clipped += int((dot<.46).sum())
        covered += len(n)
        n = normals[j]*(1-w)+n*w
        n /= np.linalg.norm(n,axis=1)[:,None]
        pix[y,x,:3] = n*.5+.5
        pix[y,x,3] = 1
    print('TRANSFER',covered,clipped,flush=True)
    assert covered>900000 and np.isfinite(pix).all()
    np.save(out/'transfer.npy',pix)


def bake():
    setup()
    isolate()
    # Запекаем в исходном окружении, чтобы сохранить контактную тень материала.
    s.render.use_persistent_data = False
    s.cycles.samples = 4
    s.cycles.use_denoising = False
    s.cycles.use_adaptive_sampling = False
    # Только в несохраняемом процессе запекания. v15 открывается в Edit Mode.
    if bpy.context.mode!='OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = home
    home.select_set(True)
    assert home.select_get()
    m = home.data
    surface = bpy.data.images.new('High XYZ',width=SIZE,height=SIZE,float_buffer=True,alpha=False)
    surface.colorspace_settings.name = 'Non-Color'
    surface.pixels.foreach_set(np.load(out/'transfer.npy',allow_pickle=False).ravel())
    surface.update()
    for i,mat in enumerate(list(m.materials)):
        m.materials[i] = mat.copy()
    for label,kind in [('Normal','NORMAL'),('Color','EMIT')]:
        im = bpy.data.images.new('M16.'+label,width=SIZE,height=SIZE,alpha=False)
        im.colorspace_settings.name = 'Non-Color' if kind=='NORMAL' else 'sRGB'
        for i,mat in enumerate(m.materials):
            nodes,link = mat.node_tree.nodes,mat.node_tree.links.new
            bs = next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
            print('MATERIAL',i,bs.inputs['Roughness'].default_value,flush=True)
            if kind=='NORMAL' and i==0:
                tex = nodes.new('ShaderNodeTexImage')
                tex.image = surface
                tex.interpolation = 'Closest'
                normal = nodes.new('ShaderNodeNormalMap')
                normal.space = 'OBJECT'
                link(tex.outputs[0],normal.inputs['Color'])
                bump = next(n for n in nodes if n.type=='BUMP')
                link(normal.outputs[0],bump.inputs['Normal'])
            if kind=='EMIT':
                # Смягчить запечённое контактное затемнение на стыках.
                for node in nodes:
                    if node.type=='MAP_RANGE' and any(
                            l.from_node.type=='AMBIENT_OCCLUSION' for l in node.inputs[0].links):
                        edge = node.inputs['To Min']
                        print('AO',edge.default_value,node.inputs['To Max'].default_value)
                        if edge.default_value<.65:
                            edge.default_value = .65
                emit = nodes.new('ShaderNodeEmission')
                link(bs.inputs['Base Color'].links[0].from_socket,emit.inputs[0])
                link(emit.outputs[0],next(n for n in nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
            dest = nodes.new('ShaderNodeTexImage')
            dest.image = im
            nodes.active = dest
        update()
        assert bpy.ops.object.bake(type=kind,use_selected_to_active=False,
                use_clear=True,margin=5,margin_type='EXTEND',normal_space='TANGENT',
                normal_r='POS_X',normal_g='POS_Y',normal_b='POS_Z',uv_layer='srubUV')=={'FINISHED'}
        im.filepath_raw = str(out/('NormalRaw.png' if kind=='NORMAL' else 'Flour16_Color.png'))
        im.file_format = 'PNG'
        im.save()
        print('BAKED',im.filepath_raw,flush=True)


def apply_maps():
    m = home.data
    images = []
    for label in ('Color','Normal'):
        filename = out/('Flour16_'+label+'.png')
        im = bpy.data.images.load(str(filename),check_existing=False)
        im.name = 'M16.'+label
        im.filepath = '//Mill-v16/'+filename.name
        im.colorspace_settings.name = 'Non-Color' if label!='Color' else 'sRGB'
        im.pack()
        images.append(im)
    images.append(bpy.data.images['M14.Grain'])
    for i,original in enumerate(list(m.materials)):
        mat = bpy.data.materials.new(('M16.Бут','M16.Забутовка')[i])
        if not mat.node_tree:
            mat.use_nodes = True
        nodes,link = mat.node_tree.nodes,mat.node_tree.links.new
        bs = nodes.get('Principled BSDF')
        old = next(n for n in original.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        assert not old.inputs['Roughness'].is_linked
        bs.inputs['Roughness'].default_value = old.inputs['Roughness'].default_value
        uv = nodes.new('ShaderNodeUVMap')
        uv.uv_map = 'srubUV'
        uv.location = -1460,150
        for j,im in enumerate(images[:2]):
            tex = nodes.new('ShaderNodeTexImage')
            tex.location = -1090,340-355*j
            tex.image = im
            link(uv.outputs[0],tex.inputs[0])
            if j:
                normal = nodes.new('ShaderNodeNormalMap')
                normal.location = -450,-40
                normal.inputs['Strength'].default_value = .54
                normal.uv_map = 'srubUV'
                scale = nodes.new('ShaderNodeVectorMath')
                scale.operation = 'SCALE'
                scale.location = -1340,-405
                link(uv.outputs[0],scale.inputs[0])
                scale.inputs['Scale'].default_value = 23
                grain_tex = nodes.new('ShaderNodeTexImage')
                grain_tex.location = -1090,-405
                grain_tex.image = images[2]
                link(scale.outputs[0],grain_tex.inputs[0])
                delta = nodes.new('ShaderNodeVectorMath')
                delta.operation = 'SUBTRACT'
                delta.location = -760,-405
                link(grain_tex.outputs[0],delta.inputs[0])
                delta.inputs[1].default_value = .5,.5,1
                add = nodes.new('ShaderNodeVectorMath')
                add.operation = 'ADD'
                add.location = -675,-40
                link(tex.outputs[0],add.inputs[0])
                link(delta.outputs[0],add.inputs[1])
                link(add.outputs[0],normal.inputs['Color'])
                link(normal.outputs[0],bs.inputs['Normal'])
            else:
                color = tex.outputs[0]
        # Одна выборка микрофактуры. Слабый разброс яркости сохраняется в тени.
        channel = nodes.new('ShaderNodeSeparateXYZ')
        channel.location = -660,-660
        link(grain_tex.outputs[0],channel.inputs[0])
        factor = nodes.new('ShaderNodeMath')
        factor.operation = 'MULTIPLY_ADD'
        factor.location = -450,-650
        link(channel.outputs[0],factor.inputs[0])
        factor.inputs[1].default_value = 1.4
        factor.inputs[2].default_value = .3
        shade = nodes.new('ShaderNodeVectorMath')
        shade.operation = 'SCALE'
        shade.location = -430,310
        link(color,shade.inputs[0])
        link(factor.outputs[0],shade.inputs['Scale'])
        link(shade.outputs[0],bs.inputs['Base Color'])
        m.materials[i] = mat
    m.uv_layers.remove(m.uv_layers['projUV'])
    update()


if mode in ('project','bake','try'):
    build()
    if mode=='project':
        transfer()
    elif mode=='bake':
        bake()
    else:
        apply_maps()
        pictures('try')


def filter_normal():
    # Смягчаем единичные скачки на границах граней. Поля у проекций по 5 px.
    im = bpy.data.images.load(str(out/'NormalRaw.png'),check_existing=False)
    im.colorspace_settings.name = 'Non-Color'
    data = np.empty((SIZE,SIZE,4),'f')
    im.pixels.foreach_get(data.ravel())
    n = data[:,:,:3]
    n *= 2
    n -= 1
    n[:,:,2] = np.maximum(.60,n[:,:,2])
    for dim in [0,1]:
        n[:] = .54*n+.23*(np.roll(n,1,dim)+np.roll(n,-1,dim))
    n /= np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-6)
    n *= .5
    n += .5
    im.pixels.foreach_set(data.ravel())
    im.update()
    im.filepath_raw = str(out/'Flour16_Normal.png')
    im.file_format = 'PNG'
    im.save()


if mode=='filter':
    filter_normal()
def separate():
    # Только в несохраняемом процессе. Извлечь фактический цоколь после открытия.
    m = home.data
    stop,end = prefix(m)
    coords = read(m.vertices,'co',3)[START:]
    idx = read(m.loops,'vertex_index',1,'i').reshape(-1)[end:]-START
    face = idx.reshape(-1,3)
    assert (read(m.polygons,'loop_total',1,'i')[stop:]==3).all()
    stone = bpy.data.meshes.new('M16.Extracted')
    stone.from_pydata(coords.tolist(),[],face.tolist())
    for i in [11,12]:
        stone.materials.append(m.materials[i])
    stone.polygons.foreach_set('material_index',read(m.polygons,'material_index',1,'i')[stop:].ravel()-11)
    uv = read(m.uv_layers['srubUV'].uv,'vector',2)[end:]
    assert np.array_equal(uv,read(m.uv_layers['projUV'].uv,'vector',2)[end:])
    stone.uv_layers.new(name='srubUV').uv.foreach_set('vector',uv.ravel())
    stone.update()
    return stone


def upper_signature(m):
    # Сравнение по углам, независимо от сдвига индексов при переносе камня в конец.
    digest = hashlib.sha256()
    mats = read(m.loop_triangles,'material_index',1,'i').ravel()
    mask = ~np.isin(mats,[11,12])
    assert mask.sum()==NTRI
    vi = read(m.loop_triangles,'vertices',3,'i')[mask]
    li = read(m.loop_triangles,'loops',3,'i')[mask]
    digest.update(mats[mask].tobytes())
    digest.update(read(m.vertices,'co',3)[vi].tobytes())
    digest.update(read(m.corner_normals,'vector',3)[li].tobytes())
    for field in ('lograndom','hgt'):
        digest.update(read(m.attributes[field].data,'value',1)[vi].tobytes())
    for layer in m.uv_layers:
        digest.update(layer.name.encode())
        digest.update(read(layer.uv,'vector',2)[li].tobytes())
    digest.update(str([m.materials[i].name for i in np.unique(mats[mask])]).encode())
    return digest.hexdigest()


def verify_atlas():
    model = np.load(out/'model.npz',allow_pickle=False)
    uv = model['uv'].astype(float)*SIZE
    # Для каждой пары в одной проекции проверить шесть разделяющих прямых.
    # Разные проекции должны иметь минимум 10 пикселей между прямоугольниками.
    def separated(a,b):
        e = np.roll(a,-1,axis=1)-a
        d = b[:,None,:,:]-a[:,:,None,:]
        cross = e[:,:,None,0]*d[:,:,:,1]-e[:,:,None,1]*d[:,:,:,0]
        return (cross.max(axis=2)<=1e-10).any(axis=1)
    occupied = np.zeros((SIZE,SIZE),bool)
    charts = groups(model['chart'])
    for g in charts:
        v = uv[g]
        x,y = np.floor(v.min(axis=(0,1))-5).astype(int)
        u,w = np.ceil(v.max(axis=(0,1))+5).astype(int)
        assert x>=0 and y>=0 and u<=SIZE and w<=SIZE and not occupied[y:w,x:u].any()
        occupied[y:w,x:u] = True
        lo,hi = v.min(1),v.max(1)
        i,j = np.triu_indices(len(v),1)
        overlap = ((lo[i]<hi[j]) & (lo[j]<hi[i])).all(1)
        a,b = v[i[overlap]],v[j[overlap]]
        assert (separated(a,b)|separated(b,a)).all()
    print('ATLAS OK',len(charts),flush=True)


def fixed():
    objects = [*obs.values(),s.objects['M03.Следы и вытоптанная земля · проба'],
               s.objects['M10.Крошка и сухие травинки']]
    digest = hashlib.sha256()
    n = count = 0
    for ob in sorted(objects,key=lambda ob:ob.name):
        digest.update(ob.name.encode())
        digest.update(np.asarray(ob.matrix_world,'f').tobytes())
        if ob.type!='MESH' or ob==home:
            continue
        m = ob.data
        count += 1
        n += len(m.vertices)
        for data in (read(m.vertices,'co',3),read(m.edges,'vertices',2,'i'),
                     read(m.loops,'vertex_index',1,'i'),read(m.polygons,'loop_start',1,'i'),
                     read(m.polygons,'material_index',1,'i')):
            digest.update(data.tobytes())
        for layer in m.uv_layers:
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
    print('FIXED',count,n,digest.hexdigest(),flush=True)
    return dict(meshes=digest.hexdigest(),light=light,libs=sorted(i.filepath for i in bpy.data.libraries))


def validate():
    combined = home.data
    upper = upper_signature(combined)
    home.data = separate()
    update()
    verify_atlas()
    report = shape()
    assert report['triangles']<=25000
    orig = np.load(out/'original.npz',allow_pickle=False)
    report['upper'] = upper
    assert np.array_equal(read(home.data.vertices,'co',3)[:32],orig['xyz'][:32])
    assert len(home.data.uv_layers)==1 and len(home.data.materials)==2
    for label,space in [('Normal','Non-Color'),('Color','sRGB'),('Grain','Non-Color')]:
        im = bpy.data.images[('M14.' if label=='Grain' else 'M16.')+label]
        assert list(im.size)==[512 if label=='Grain' else SIZE]*2 and im.colorspace_settings.name==space
        file = (path.parent/'Mill-v14'/'Home14_Grain.png' if label=='Grain' else out/('Flour16_'+label+'.png'))
        assert im.filepath.startswith('//') and Path(bpy.path.abspath(im.filepath)).samefile(file)
        assert im.packed_file and im.packed_file.data==file.read_bytes()
        report[label] = sha(file)
        for mat in home.data.materials:
            assert any(n.type=='TEX_IMAGE' and n.image==im for n in mat.node_tree.nodes)
    home.data = combined
    update()
    report['fixed'] = fixed()
    payload = json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)
    (out/(mode+'.json')).write_text(payload,'utf8')
    if mode=='verify':
        assert (out/'save.json').read_text('utf8')==payload
    if mode!='save':
        record,items = export()
        assert record==json.loads(ref.read_text('utf8'))
        audit(record,items)
    print('PLINTH OK',mode,flush=True)


if mode in ('check','save'):
    initial = fixed()
    hi = home.data
    signature = upper_signature(hi)
    build()
    apply_maps()
    home.data = compose(hi,home.data)
    update()
    print('UPPER',signature,upper_signature(home.data),flush=True)
    assert upper_signature(home.data)==signature
    assert fixed()==initial
if mode in ('check','save','verify'):
    validate()
if mode=='save':
    assert fixed()==initial
    s.render.filepath = '//Mill-v16/'
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False)=={'FINISHED'}
if mode=='final':
    pictures('final')


def roundtrip():
    # Промежуточный статический меш в локальных координатах склада муки.
    if bpy.context.mode!='OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    scene = bpy.data.scenes.new('Test16')
    bpy.context.window.scene = scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    obj = bpy.data.objects.new('Flour16',home.data.copy())
    scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    update()
    filename = str(out/'Flour16.fbx')
    assert bpy.ops.export_scene.fbx(filepath=filename,use_selection=True,object_types={'MESH'},
            use_mesh_modifiers=False,mesh_smooth_type='FACE',use_tspace=True,bake_anim=False,
            axis_forward='-Y',axis_up='Z',path_mode='STRIP',embed_textures=False)=={'FINISHED'}
    scene.collection.objects.unlink(obj)
    assert bpy.ops.import_scene.fbx(filepath=filename,use_custom_normals=True,
                                    use_image_search=False)=={'FINISHED'}
    update()
    incoming, = list(scene.objects)
    def data(ob,name):
        m = ob.data
        print(name,ob.matrix_world,len(m.vertices),len(m.polygons),flush=True)
        assert np.allclose(np.array(ob.matrix_world),np.eye(4),atol=1e-6,rtol=0)
        xyz = read(m.vertices,'co',3)
        np.save(out/(name+'.npy'),xyz)
        face = read(m.loops,'vertex_index',1,'i').reshape(-1,3)
        assert len(face)==len(m.polygons) and len(m.uv_layers)==1
        uv = read(m.uv_layers[0].uv,'vector',2)
        normals = read(m.corner_normals,'vector',3)
        material = read(m.polygons,'material_index',1,'i')
        m.calc_tangents(uvmap=m.uv_layers[0].name)
        tangent = read(m.loops,'tangent',3)
        signs = read(m.loops,'bitangent_sign',1)
        return xyz,face,material,uv,normals,tangent,signs
    a,b = data(obj,'out16'),data(incoming,'in16')
    for key,x,y in zip(('XYZ','F','M','UV','N','T','sign'),a,b):
        print('DELTA',key,abs(x-y).max(),flush=True)
    assert np.array_equal(a[1],b[1]) and np.array_equal(a[2],b[2])
    assert np.linalg.norm(a[0]-b[0],axis=1).max()<.00001
    assert abs(a[3]-b[3]).max()<1e-6 and abs(a[4]-b[4]).max()<.001
    assert np.array_equal(a[6],b[6]) and abs(a[5]-b[5]).max()<.001
    # Отдельная модель потерь при округлении UV, без участия движка.
    for dtype in ('float32','float16'):
        u,v,w = b[3].astype(dtype).astype(float).reshape(-1,3,2).transpose(1,0,2)
        p,q = v-u,w-u
        determinant = p[:,0]*q[:,1]-p[:,1]*q[:,0]
        print('UV',dtype,'collapsed',int(sum(determinant==0)),'flipped',int(sum(determinant<0)))
    print('FBX OK',flush=True)


if mode=='fbx':
    home.data = separate()
    update()
    roundtrip()
if mode in ('scope','qa'):
    collection = bpy.data.collections.new('QA16')
    s.collection.children.link(collection)
    ob = bpy.data.objects.new('M16.Plinth',separate())
    collection.objects.link(ob)
    ob.matrix_world = home.matrix_world
    update()
if mode in ('cost','baseline'):
    owners = {r['id']:r['owner'] for r in json.loads(ref.read_text('utf8'))['parts']}
    def root(k):
        while k in owners:
            k = owners[k]
        return k
    dg = bpy.context.evaluated_depsgraph_get()
    objects = [ob for k,ob in obs.items() if ob.type=='MESH' and root(k)=='flour_store']
    print('STORE',len(objects),sum(len(o.data.loop_triangles) for o in objects),
          sum(len(o.evaluated_get(dg).data.loop_triangles) for o in objects))
    soil = s.objects['M03.Следы и вытоптанная земля · проба']
    layers = [soil,s.objects['valley_land'],s.objects['valley_roads']]
    hits = {o.name:0 for o in layers}
    start = START if mode=='cost' else 0
    xyz = read(home.data.vertices,'co',3)[start:start+32]
    depths = []
    for wall in xyz.reshape(4,8,3):
        a,b = wall.min(0),wall.max(0)
        dim = int(np.argmax((b-a)[:2]))
        for t in np.linspace(a[dim],b[dim],101):
            mid = (a+b)*.5
            mid[dim] = t
            levels = []
            for ground in layers:
                inv = ground.matrix_world.inverted()@home.matrix_world
                q = inv@V((mid[0],mid[1],3))
                ok,loc,_,_ = ground.ray_cast(q,inv.to_3x3()@V((0,0,-1)))
                if ok:
                    hits[ground.name] += 1
                    levels.append((inv.inverted()@loc).z)
            assert levels
            depths.append(max(levels)-a[2])
    print('HITS',hits)
    print('MORTAR',len(depths),min(depths),max(depths),flush=True)
    assert min(depths)>0
    for name in ('flour_store.flour-1','flour_store.flour1'):
        leaf = obs[name]
        gap = min((home.matrix_world.inverted()@leaf.matrix_world@V(x)).z for x in leaf.bound_box)-max(xyz[:,2])
        print('DOOR above mortar',name,gap)
        assert gap>0
    if mode=='cost':
        assert min((home.matrix_world.inverted()@obs[key].matrix_world@V(x)).z for key in ('flour_store.flour-1','flour_store.flour1') for x in obs[key].bound_box)>max(read(home.data.vertices,'co',3)[START:,2])

if mode=='qa':
    # Две независимые проверки после одной загрузки. У каждого отчёта своё имя.
    import runpy
    skill = Path(sys.argv[-2])
    assert skill.name=='environment-art-pipeline'
    args = sys.argv
    try:
        for kind in ('geometry','material'):
            script = skill/'scripts'/(kind+'_qa.py')
            sys.argv = [str(script),'--','--collection','QA16','--out',str(out/(kind+'.json'))]
            if kind=='geometry':
                sys.argv += ['--closed','--max-tris','25000']
            runpy.run_path(str(script),run_name='__main__')
    finally:
        sys.argv = args
