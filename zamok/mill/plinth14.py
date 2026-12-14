"""Бендзин v14 · проба бута дома мельника. Один режим на процесс Blender."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
# Служебные копии для v14. Исходные модули прежних версий остаются без изменений.
scene_file = Path(bpy.data.filepath)
assert scene_file.name == 'Bedzin mill v14.blend' and not scene_file.is_symlink()
work = scene_file.parent/'Mill-v14'
assert work.is_dir() and not work.is_symlink()
helpers = work/'checks14'
helpers.mkdir(exist_ok=True)
assert not helpers.is_symlink() and helpers.resolve().parent == work.resolve()
for name in ('mill_site','yard_export','gate_uv'):
    text = Path(__file__).with_name(name+'.py').read_text('utf8')
    if name != 'gate_uv':
        last = 'v11'
        token = f"'Bedzin mill {last}.blend')"
        assert text.count(token)==1
        text = text.replace(token, "'Bedzin mill v14.blend')")
    if name == 'mill_site':
        text = text.replace("out=path.parent/(", "out=path.parent/('Mill-v14' if path.stem.endswith('v14') else ")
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
source = path.with_name('Bedzin mill v13.blend')
ref = path.parent/'Mill-v13'/'bedzin_mill.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert not path.samefile(source)
assert sha(source)=='90ad43c63bb037aae45d649ee5090bf919f7f350d7e0e3e7bf1f10b4509f0a87'
assert sha(ref)==sha(out/ref.name)=='18b2b8c2a0c3723da1773912ffffc6ff48ef06a3c56b32a67a255a87bfa2dc2f'
if mode not in ('verify','final','fbx'):
    assert sha(path)==sha(source)
s.frame_set(1)
obs = {o['pcg_id']:o for o in s.objects if 'pcg_id' in o}
home = obs['miller_home']
assert not home.library and not home.data.library and not home.modifiers and home.data.users==1
base = local@home.matrix_world
update = bpy.context.view_layer.update


def isolate():
    for group in s.collection.children:
        if not group.name.startswith(('M01','M03')):
            group.hide_render = True
    for name in ('valley_land','valley_roads','valley_brook'):
        s.collection.objects.link(s.objects[name])


def pictures(prefix):
    setup()
    isolate()
    s.cycles.adaptive_threshold = .031
    def shot(name,eye,target,lens):
        name = 'plinth_'+name
        camera('M01.'+name,base@V(eye),base@V(target),lens)
        render(name,prefix+'-',1536,960,36)
    shot('front',(-2.87,-6.18,.39),(-3.85,-4.08,-.14),55)
    shot('corner',(-5.97,-4.76,.13),(-5.27,-4.00,-.12),35)
    shot('side',(7.46,-3.67,.43),(5.21,-.67,-.23),52)
    shot('porch',(5.04,-3.45,.23),(4.77,-1.49,-.20),44)
    shot('walk',(-8.14,-8.63,1.34),(-2.85,-3.27,.54),39)
    shot('house',(4.92,-16.7,3.54),(0,-.8,1.83),36)


def groups(ids):
    order = np.argsort(ids,kind='stable')
    return np.split(order,np.flatnonzero(np.diff(ids[order]))+1)


def collect():
    m = home.data
    m.calc_loop_triangles()
    xyz = read(m.vertices,'co',3)
    tri = read(m.loop_triangles,'vertices',3,'i')
    mats = read(m.loop_triangles,'material_index',1,'i').ravel()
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
             tone=read(m.attributes['lograndom'].data,'value',1).ravel())


if mode=='before':
    collect()
    pictures('before')


def build():
    hi = home.data
    model = np.load(out/'model.npz',allow_pickle=False)
    ids,faces,uv = (model[k] for k in ('ids','faces','uv'))
    src = np.load(out/'original.npz',allow_pickle=False)
    assert np.array_equal(read(hi.vertices,'co',3),src['xyz'])
    m = bpy.data.meshes.new('M14.Бут дома')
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
    m.uv_layers.new(name='PlinthUV').uv.foreach_set('vector',uv.ravel())
    # Забутовка использует старую проекцию. Её 144 треугольника сохранены.
    orig = read(hi.uv_layers['projUV'].uv,'vector',2)
    loops = read(hi.loop_triangles,'loops',3,'i')
    proj = uv.copy()
    proj[slots==1] = orig[loops[src['mats']==12]]
    m.uv_layers.new(name='projUV').uv.foreach_set('vector',proj.ravel())
    m.uv_layers.active_index = 0
    m.uv_layers[0].active_render = True
    for attr in ('lograndom','hgt'):
        values = read(hi.attributes[attr].data,'value',1).ravel()
        m.attributes.new(attr,'FLOAT','POINT').data.foreach_set('value',values[ids])
    m.update()
    home.data = m
    update()


def shape():
    hi = np.load(out/'original.npz',allow_pickle=False)
    model = np.load(out/'model.npz',allow_pickle=False)
    mesh = home.data
    v = read(mesh.vertices,'co',3)
    f = read(mesh.loops,'vertex_index',1,'i').reshape(-1,3)
    assert abs(v-hi['xyz'][model['ids']]).max()<.0021 and np.array_equal(f,model['faces'])
    assert np.array_equal(read(mesh.uv_layers['PlinthUV'].uv,'vector',2).reshape(-1,3,2),model['uv'])
    def tree(p,t):
        i,j = np.unique(t.ravel(),return_inverse=True)
        return BVHTree.FromPolygons(p[i].tolist(),j.reshape(-1,3).tolist(),all_triangles=True)
    before,after = [],[]
    p,tri = hi['xyz'],hi['tri']
    blocks = hi['blocks']
    groups_hi = groups(blocks[tri[:,0]])
    groups_lo = groups(model['block'])
    assert len(groups_hi)==len(groups_lo)==923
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
    uv = report['uv']['PlinthUV']
    assert not any(uv[k] for k in ('negative','collapsed','outside','invalid'))
    return report


if mode=='plain':
    build()
    shape()
    pictures('plain')


SIZE = 4096


def transfer():
    # Перенос нормали с ближайшей грани только того же камня. Рабочая карта в XYZ дома.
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
    assert covered>5000000 and np.isfinite(pix).all()
    np.save(out/'transfer.npy',pix)


def bake():
    setup()
    isolate()
    # Запекаем в исходном окружении, чтобы сохранить контактную тень материала.
    s.render.use_persistent_data = False
    s.cycles.samples = 4
    s.cycles.use_denoising = False
    s.cycles.use_adaptive_sampling = False
    # Только в несохраняемом процессе запекания. v13 открывается в Edit Mode.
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
        im = bpy.data.images.new('M14.'+label,width=SIZE,height=SIZE,alpha=False)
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
                normal_r='POS_X',normal_g='POS_Y',normal_b='POS_Z',uv_layer='PlinthUV')=={'FINISHED'}
        im.filepath_raw = str(out/('NormalRaw.png' if kind=='NORMAL' else 'Home14_Color.png'))
        im.file_format = 'PNG'
        im.save()
        print('BAKED',im.filepath_raw,flush=True)


def apply_maps():
    m = home.data
    images = []
    for label in ('Color','Normal','Grain'):
        filename = out/('Home14_'+label+'.png')
        im = bpy.data.images.load(str(filename),check_existing=False)
        im.name = 'M14.'+label
        im.filepath = '//Mill-v14/'+filename.name
        im.colorspace_settings.name = 'Non-Color' if label!='Color' else 'sRGB'
        im.pack()
        images.append(im)
    for i,original in enumerate(list(m.materials)):
        mat = bpy.data.materials.new(('M14.Бут','M14.Забутовка')[i])
        if not mat.node_tree:
            mat.use_nodes = True
        nodes,link = mat.node_tree.nodes,mat.node_tree.links.new
        bs = nodes.get('Principled BSDF')
        old = next(n for n in original.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        assert not old.inputs['Roughness'].is_linked
        bs.inputs['Roughness'].default_value = old.inputs['Roughness'].default_value
        uv = nodes.new('ShaderNodeUVMap')
        uv.uv_map = 'PlinthUV'
        uv.location = -1460,150
        for j,im in enumerate(images[:2]):
            tex = nodes.new('ShaderNodeTexImage')
            tex.location = -1090,340-355*j
            tex.image = im
            link(uv.outputs[0],tex.inputs[0])
            if j:
                normal = nodes.new('ShaderNodeNormalMap')
                normal.location = -450,-40
                normal.uv_map = 'PlinthUV'
                scale = nodes.new('ShaderNodeVectorMath')
                scale.operation = 'SCALE'
                scale.location = -1340,-405
                link(uv.outputs[0],scale.inputs[0])
                scale.inputs['Scale'].default_value = 42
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
        factor.inputs[1].default_value = 1.8
        factor.inputs[2].default_value = .1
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
    im.filepath_raw = str(out/'Home14_Normal.png')
    im.file_format = 'PNG'
    im.save()


if mode=='filter':
    filter_normal()


def grain():
    # Небольшая повторяемая микронормаль. Частоты не привязаны к размеру атласа.
    width = 512
    noise = np.random.default_rng(1401).standard_normal((width,width))
    k = np.fft.fftfreq(width)
    freq = k[:,None]**2+k[None,:]**2
    z = np.fft.ifft2(np.fft.fft2(noise)*np.exp(-8*freq)/(freq+.001)**.92).real
    du,dv = [np.roll(z,1,dim)-np.roll(z,-1,dim) for dim in (1,0)]
    amp = .052/du.std()
    normals = np.stack((amp*du,amp*dv,np.ones_like(z)),axis=-1)
    normals /= np.linalg.norm(normals,axis=-1,keepdims=True)
    pixels = np.ones((width,width,4),'f')
    pixels[:,:,:3] = normals*.5+.5
    im = bpy.data.images.new('Detail',width=width,height=width,alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(pixels.ravel())
    im.update()
    im.filepath_raw = str(out/'Home14_Grain.png')
    im.file_format = 'PNG'
    im.save()


if mode=='grain':
    grain()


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
    verify_atlas()
    report = shape()
    assert len(home.data.uv_layers)==1 and len(home.data.materials)==2
    for label,space in [('Normal','Non-Color'),('Color','sRGB'),('Grain','Non-Color')]:
        im = bpy.data.images['M14.'+label]
        assert list(im.size)==[512 if label=='Grain' else SIZE]*2 and im.colorspace_settings.name==space
        file = out/('Home14_'+label+'.png')
        assert im.filepath.startswith('//') and Path(bpy.path.abspath(im.filepath)).samefile(file)
        assert im.packed_file and im.packed_file.data==file.read_bytes()
        report[label] = sha(file)
        for mat in home.data.materials:
            assert any(n.type=='TEX_IMAGE' and n.image==im for n in mat.node_tree.nodes)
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
    build()
    apply_maps()
    assert fixed()==initial
if mode in ('check','save','verify'):
    validate()
if mode=='save':
    assert fixed()==initial
    s.render.filepath = '//Mill-v14/'
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False)=={'FINISHED'}
if mode=='final':
    pictures('final')


def roundtrip():
    # Промежуточный статический меш в локальных координатах дома.
    if bpy.context.mode!='OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    scene = bpy.data.scenes.new('Test14')
    bpy.context.window.scene = scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    obj = bpy.data.objects.new('Home14',home.data.copy())
    scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    update()
    filename = str(out/'Home14.fbx')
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
    a,b = data(obj,'out14'),data(incoming,'in14')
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
    roundtrip()
