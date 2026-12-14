"""Бендзин v12 · древесина двора. Работать в копии v11, каждый режим в новом процессе."""
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
# Служебные копии для v12. Исходные модули прежних версий остаются без изменений.
scene_file = Path(bpy.data.filepath)
assert scene_file.name == 'Bedzin mill v12.blend' and not scene_file.is_symlink()
work = scene_file.parent/'Mill-v12'
assert work.is_dir() and not work.is_symlink()
helpers = work/'checks12'
helpers.mkdir(exist_ok=True)
assert not helpers.is_symlink() and helpers.resolve().parent == work.resolve()
for name in ('mill_site','yard_export','gate_uv','gate06','shelter08'):
    text = Path(__file__).with_name(name+'.py').read_text('utf8')
    if name != 'gate_uv':
        last = 'v10' if name == 'gate06' else 'v11'
        token = f"'Bedzin mill {last}.blend')"
        assert text.count(token)==1
        text = text.replace(token, "'Bedzin mill v12.blend')")
    if name == 'mill_site':
        text = text.replace("out=path.parent/(", "out=path.parent/('Mill-v12' if path.stem.endswith('v12') else ")
    dest = helpers/(name+'.py')
    if dest.exists():
        assert dest.read_text('utf8') == text
    else:
        with dest.open('x',encoding='utf8') as f:
            f.write(text)
sys.path.insert(0, str(helpers))
from mill_site import s, path, out, setup, camera, render
from gate_uv import read, mesh_report
from yard_export import export, audit
import gate06
import shelter08

mode = sys.argv[-1]
source = path.with_name('Bedzin mill v11.blend')
ref = path.parent/'Mill-v11'/'bedzin_mill.json'
assert path.name == 'Bedzin mill v12.blend' and out == path.parent/'Mill-v12'
assert not path.is_symlink() and not out.is_symlink() and not path.samefile(source)
sha = gate06.sha
assert sha(source) == 'dffe7e59750126a32f12ed190451a2d9fe52e9cff3a40e271ac8971c1d3f053a'
assert sha(ref) == sha(out/ref.name) == '18b2b8c2a0c3723da1773912ffffc6ff48ef06a3c56b32a67a255a87bfa2dc2f'
assert mode in ('before','try','check','save','verify','final')
if mode in ('before','try','check','save'):
    assert sha(path) == sha(source)
obs = gate06.objects
rails = ['garden_west','garden_east','garden_divider','entry_north','entry_south','hitch']
gate = ['entry','entry.north','entry.south','entry.bolt']
hardware = ['entry.north.iron','entry.south.iron','entry.pins']
targets = rails + gate + hardware


def pictures():
    setup()
    s.cycles.adaptive_threshold = .031
    for group in s.collection.children:
        if not group.name.startswith(('M01','M03')):
            group.hide_render = True
    for name in ('valley_land','valley_roads','valley_brook'):
        s.collection.objects.link(s.objects[name])

    def shot(name,eye,target,lens):
        if mode=='try' and name not in ('hinge','ring','fence','closed','bolt'):
            return
        name = 'wood12_'+name
        assert 'M01.'+name not in s.objects
        camera('M01.'+name,eye,target,lens)
        render(name,mode+'-',1536,960,16 if mode=='try' else 36)

    shot('gate',(-26.5,13.6,5.2),(-18.8,15.95,3.55),36)
    shot('hinge',(-19.36,17.00,4.27),(-18.68,18.271,3.91),58)
    shot('ring',(-6.88,17.29,3.47),(-6.15,18.35,3.06),60)
    shot('hitch',(-9.45,14.18,4.35),(-6.31,18.42,3.04),39)
    base = shelter08.base
    shot('yard',base@Vector((-5.96,-9.2,3.54)),base@Vector((0,0,1.93)),35)
    shot('garden',(-26.5,18.04,5.25),(-22.8,22.64,3.64),40)
    shot('fence',(-21.26,19.36,4.29),(-19.95,20.015,3.67),49)
    for key,sign in gate06.sides:
        obs[key].rotation_euler.z = -sign*math.pi/2
    obs['entry.bolt'].location.x = 2.10
    gate06.update()
    shot('closed',(-26.65,15.2,4.61),(-18.8,15.95,3.68),45)
    shot('bolt',(-16.65,15.55,4.47),(-18.7,16.08,3.87),49)


if mode=='before':
    pictures()


def packed(name, rgb):
    h,w,_ = rgb.shape
    image = bpy.data.images.new('M12.'+name,width=w,height=h,alpha=False)
    image.colorspace_settings.name = 'Non-Color'
    rgba = np.ones((h,w,4),'f')
    rgba[:,:,:3] = np.clip(rgb,0,1)
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    return image


def end_grain():
    # 4 × 4 независимых среза по 0,48 м. Не накладываем продольные поры поперёк волокна.
    rng = np.random.default_rng(1263)
    atlas = np.empty((2048,2048,3),'f')
    y,x = (np.indices((512,512))-255.5)*(.48/512)
    for k in range(16):
        u,v = (x+rng.uniform(-.026,.026))*rng.uniform(.88,1.14),y+rng.uniform(-.024,.024)
        r,a = np.hypot(u,v),np.arctan2(v,u)
        t = r*(1+.029*np.sin(a*3+12*r)+.034*np.sin(2*a+r*31))
        t += .00048*np.sin(52*u+87*v)+.00031*np.sin(188*u-93*v)
        phase = t*rng.uniform(820,1390)+1.2*np.sin(t*129)+.8*np.sin(t*241)
        fiber = (.5+.5*np.cos(phase))**4
        splits = np.zeros_like(t)
        for j in range(6):
            angle = rng.uniform(-np.pi,np.pi)
            start = rng.uniform(.002,.045) if j==0 else rng.uniform(.027,.16)
            d = r*np.sin(a-angle)+.00047*np.sin(t*307)+.00028*np.sin(t*719)
            crack = np.clip((r-start)*74,0,1)*np.exp(-(d/rng.uniform(.0005,.0014))**2)
            splits += crack*(np.cos(a-angle)>0)
        noise = rng.normal(0,.044,t.shape)
        tone = .527+.022*np.sin(phase*.19)+noise-.135*fiber-.42*splits-.075*np.exp(-r*96)
        atlas[k//4*512:k//4*512+512,k%4*512:k%4*512+512] = np.stack(
            [tone,.49+noise-.068*fiber-.34*splits,.79-.77*noise+.08*fiber],axis=2)
    return packed('Торцы',atlas)


def rub_map():
    # Координаты в метрах. Четыре полосы для разных мест износа.
    # R — касание, G — впитавшаяся влага и след обоймы. B оставлен свободным.
    rng = np.random.default_rng(1237)
    atlas = np.zeros((2048,4096,3),'f')
    for row,(width,height) in enumerate([(4.6,.6),(2.6,1.6),(1.2,.3),(.85,3.2)]):
        y,x = np.indices((512,4096),dtype='f')
        x = (x/4096-.5)*width
        y = (y/512-.5)*height
        dust = rng.normal(0,1,x.shape).astype('f')
        def cloud(n,m):
            grid = rng.normal(0,1,(n,m)).astype('f')
            a,b = np.linspace(0,n-1.01,512)[:,None],np.linspace(0,m-1.01,4096)[None,:]
            i,j = a.astype(int),b.astype(int)
            a,b = a-i,b-j
            return ((1-a)*(grid[i,j]*(1-b)+grid[i,j+1]*b)+a*(grid[i+1,j]*(1-b)+grid[i+1,j+1]*b))
        fleck = cloud(37,156)
        drift = cloud(13,54)
        x += .0028*fleck+.004*drift+.0009*dust
        y += .002*fleck+.004*drift
        def spot(a,b,w,h):
            return np.exp(-((x-a)/w)**2-((y-b)/h)**2)
        wear = stain = 0.
        if row==0:  # Перекладина, следы верёвки с разным наклоном витков.
            for c,offset in [(-1.95,.148),(0,-.165),(1.95,-.13)]:
                stain += spot(c,0,.053,.44)*.63
                mid = c+offset
                wear += .26*spot(mid,.01,.129,.125)
                for i in range(3):
                    d = x-mid-.021*i-y*(offset*1.39+.04*i)
                    wear += .63*np.exp(-(d/.013)**2)
            wear += .28*spot(-1.23,.067,.5,.049)+.19*spot(.69,.06,.65,.063)
        elif row==1:  # Створка в её собственных осях.
            x += 1.17
            y += .66
            wear = .97*spot(2.162,1.09,.084,.173)+.52*spot(2.27,1.19,.17,.074)
            for z in (.1235,1.1435):
                stain += .48*spot(.48,z,.57,.047)
                for c in (.095,.507,.919):
                    stain += .39*spot(c,z-.028,.019,.082)
            stain += .42*spot(1.13,.02,3,.091)
        elif row==2:  # Засов скользит в скобах, рукоять полируется по высоте.
            wear = .81*spot(.025,0,.048,.095)+.6*spot(.315,0,.155,.05)+.53*spot(-.29,0,.15,.046)
            stain = .42*spot(-.14,0,.04,.055)+.32*spot(.4,0,.03,.063)
        else:  # При земле. Верхние ряды чистые.
            stain = np.clip(.67-2.85*(y+.84)+.08*drift,0,.88)
        atlas[512*row:512*(row+1),:,0] = wear*(.81+.14*drift+.16*fleck+.09*dust)
        atlas[512*row:512*(row+1),:,1] = stain*(.87+.13*drift+.17*fleck+.08*dust)
    return packed('Касания',atlas)


def wood(name,scale,ends,rub):
    m = bpy.data.materials['M09.Дуб'].copy()
    m.name = 'M12.'+name
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    def one(kind):
        return next(n for n in nodes if n.type==kind)
    def node(kind,x,y):
        n = nodes.new('ShaderNode'+kind)
        n.location = x,y
        return n
    def attr(name,x,y):
        n = node('Attribute',x,y)
        n.attribute_name = name
        return n.outputs['Vector']
    def split(source,x,y):
        n = node('SeparateXYZ',x,y)
        link(source,n.inputs[0])
        return n.outputs
    def image(im,coord,x,y):
        n = node('TexImage',x,y)
        n.image = im
        link(coord,n.inputs[0])
        return n.outputs[0]
    def blend(f,a,b,x,y,how='MIX'):
        n = node('MixRGB',x,y)
        n.blend_type = how
        link(f,n.inputs[0])
        link(a,n.inputs[1])
        if isinstance(b,tuple):
            n.inputs[2].default_value = (*b,1)
        else:
            link(b,n.inputs[2])
        return n.outputs[0]
    ramp = one('VALTORGB')
    for e in ramp.color_ramp.elements:
        value = np.asarray(e.color[:3])
        # Не все усушечные трещины одинаково глубокие.
        e.color = (*((value*.89+.11*np.array([.146,.107,.076]))*scale),1)
    m.diffuse_color = ramp.color_ramp.elements[2].color
    bs = one('BSDF_PRINCIPLED')
    bs.location = 815,270
    one('OUTPUT_MATERIAL').location = 1140,270
    for n in nodes:
        if n.type=='ATTRIBUTE':
            n.attribute_name = {'sawn':'cut12','patina':'tone12'}[n.attribute_name]
    tex = one('TEX_IMAGE')
    rgb = one('SEPXYZ')
    tex.location = -1540,400
    coord = tex.inputs[0].links[0].from_socket
    coord.node.location = -1780,120
    cap = image(ends,coord,-1540,-170)
    mix = blend(split(coord,-1300,640)[2],tex.outputs[0],cap,-1110,345)
    link(mix,rgb.inputs[0])
    mask = image(rub,attr('use12',-1070,-630),-815,-607)
    wear,stain,_ = split(mask,-480,-620)
    tone = bs.inputs['Base Color'].links[0].from_socket
    shade = blend(stain,tone,(.36,.34,.33),84,467,'MULTIPLY')
    link(blend(wear,shade,(1.59,1.36,1.12),410,466,'MULTIPLY'),bs.inputs['Base Color'])
    # Рельеф сглажен там, где берутся рукой. Сохраняем рисунок древесины.
    bump = one('BUMP')
    bump.inputs['Distance'].default_value = .0054
    for source,factor,base,target,y in [
            (wear,-.42,.61,bump.inputs['Strength'],-420),
            (wear,-.36,rgb.outputs[2],bs.inputs['Roughness'],-760)]:
        n = node('Math',56,y)
        n.operation = 'MULTIPLY_ADD'
        link(source,n.inputs[0])
        n.inputs[1].default_value = factor
        if isinstance(base,float):
            n.inputs[2].default_value = base
        else:
            link(base,n.inputs[2])
        link(n.outputs[0],target)
    return m


def sections(m):
    adj = [[] for _ in m.vertices]
    faces = [[] for _ in m.vertices]
    for e in m.edges:
        i,j = e.vertices
        adj[i].append(j)
        adj[j].append(i)
    for p in m.polygons:
        faces[p.vertices[0]].append(p)
    seen = set()
    for i in range(len(adj)):
        if i in seen:
            continue
        seen.add(i)
        q = [i]
        for j in q:
            for k in adj[j]:
                if k not in seen:
                    seen.add(k)
                    q.append(k)
        yield sorted(q),[p for j in q for p in faces[j]]


def assign(key):
    m = obs[key].data
    rng = random.Random(key+'/12')
    xyz = read(m.vertices,'co',3).astype(float)
    uvw = np.zeros((len(m.loops),3),'f')
    mask = np.zeros_like(uvw)
    tone = np.ones(len(xyz),'f')
    if key in rails:
        grain = read(m.attributes['wood_m'].data,'vector',3).astype(float)
        base = read(m.attributes['patina'].data,'value',1).ravel()
    else:
        grain = np.zeros_like(xyz)
    for ids,faces in sections(m):
        slot = min(f.material_index for f in faces)
        if key in rails and slot==3:
            continue
        pos = xyz[ids]
        x,y,z = pos.T
        shade = rng.uniform(.84,1.08)
        if key in rails:
            tone[ids] = shade*base[ids]
            if key=='hitch' and slot==1:
                tone[ids] = .96
        else:
            # Створки, шляпки столбов и ползун. Продольная ось подкоса по опорам из yard.py.
            d = (0,0,1)
            if key=='entry.bolt':
                d = {16:(1,0,0),8:(0,1,0),20:(0,0,1)}[len(ids)]
                if len(ids)==20:
                    shade = 1.21
            elif key=='entry':
                if slot==1:
                    d = (0,1,0)
            elif slot==2:
                d = (2.06,0,1.04) if np.ptp(z)>.5 else (1,0,0)
            d = np.asarray(d)/np.linalg.norm(d)
            u = np.eye(3)[np.argmin(abs(d))]
            v = np.cross(d,u)
            grain[ids] = (pos-(pos.min(0)+pos.max(0))/2) @ np.array([u,v,d]).T
            tone[ids] = shade
        use = np.zeros_like(pos)
        # За пределами мест касания выборка с чистой строки.
        use[:,:2] = [.5,.734]
        if key=='hitch' and slot==1:
            use[:,0] = .5+(x-1.95)/4.6
            use[:,1] = (.5+grain[ids,1]/.6)/4
        elif key in ('entry.north','entry.south'):
            use[:,0] = .5+(x-1.17)/2.6
            use[:,1] = (1.5+(z-.66)/1.6)/4
        elif key=='entry.bolt':
            use[:,0] = .5+x/1.2
            use[:,1] = (2.5+z/.3)/4
        elif key=='entry' and slot==2:
            use[:,0] = .5+x/.85
            use[:,1] = (3.5+(z-.84)/3.2)/4
        # Шов на одной образующей. Каждый торец получает отдельный срез.
        a,b,h = grain[ids].T
        radius = np.median(np.hypot(a,b))
        phase = np.arctan2(b,a)
        origin = rng.random(),rng.random()
        if key=='entry' and slot==2:
            origin = (origin[0]+.17,origin[1])
        if key=='hitch':
            origin = (origin[0]+(.293 if slot==0 else .233),origin[1])
        left,right = rng.randrange(16),rng.randrange(16)
        index = {k:i for i,k in enumerate(ids)}
        for p in faces:
            i = [index[k] for k in p.vertices]
            loops = list(p.loop_indices)
            mask[loops] = use[i]
            end = p.material_index==2 if key in rails else abs(np.dot(d,p.normal))>.91
            if end:
                k = left if h[i].mean()<h.mean() else right
                uvw[loops,0] = (k%4+.5+a[i]/.48)/4
                uvw[loops,1] = (k//4+.5+b[i]/.48)/4
                uvw[loops,2] = 1
            else:
                angle = phase[i].copy()
                if np.ptp(angle)>np.pi:
                    angle[angle<0] += 2*np.pi
                uvw[loops,0] = origin[0]+angle*radius/(1.22 if key in rails and slot==1 else 1.536)
                uvw[loops,1] = origin[1]+h[i]/3.072
    for name,data in [('tone12',tone),('cut12',uvw),('use12',mask)]:
        kind,domain,field = ('FLOAT','POINT','value') if data.ndim==1 else ('FLOAT_VECTOR','CORNER','vector')
        attr = m.attributes.new(name,kind,domain)
        assert attr.name==name and np.isfinite(data).all()
        attr.data.foreach_set(field,data.ravel())
    m.update()


def build():
    ends,rub = end_grain(),rub_map()
    oak,plank,split,bar = [
        wood(label,scale,ends,rub) for label,scale in [
            ('Тёсаный дуб',(.91,.858,.81)),('Плахи ворот',(1.18,1.045,.92)),
            ('Колотые жерди',(1.095,1.14,1.15)),('Привязь и засов',(1.19,1.06,.92))]]
    iron = bpy.data.materials['M06.Кованое железо'].copy()
    iron.name = 'M12.Окалина'
    iron.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = .615
    for node in iron.node_tree.nodes:
        if node.type=='TEX_NOISE':
            node.inputs['Scale'].default_value = 3.3
    rivet = bpy.data.materials['M06.Грани заклёпок'].copy()
    rivet.name = 'M12.Заклёпки'
    for e in next(n for n in rivet.node_tree.nodes if n.type=='VALTORGB').color_ramp.elements:
        e.color = (*(np.asarray(e.color[:3])*.68),1)
    for key in targets:
        ob = obs[key]
        m = ob.data
        assert m.users==1 and not (ob.library or m.library or ob.modifiers)
        if key in rails:
            slots = {0:oak,1:bar if key=='hitch' else split,2:plank,3:iron}
        elif key in hardware:
            slots = {0:iron,1:rivet}
        elif key=='entry.bolt':
            slots = {2:bar}
        else:
            slots = {1:plank,2:oak}
        for slot in {p.material_index for p in m.polygons}:
            m.materials[slot] = slots[slot]
        if key not in hardware:
            assign(key)
    gate06.update()


def baseline(sample=None):
    digest = hashlib.sha256()
    points = []
    count = n = 0
    soil = s.objects['M03.Следы и вытоптанная земля · проба']
    bits = s.objects['M10.Крошка и сухие травинки']
    for ob in sorted([*obs.values(),soil,bits],key=lambda o:o.name):
        if ob.type!='MESH':
            continue
        key = ob.get('pcg_id')
        m = ob.data
        count += 1
        n += len(m.vertices)
        xyz = read(m.vertices,'co',3)
        mat = np.array(ob.matrix_world)
        digest.update(ob.name.encode())
        digest.update(mat.tobytes())
        for data in (xyz,read(m.edges,'vertices',2,'i'),read(m.loops,'vertex_index',1,'i'),
                     read(m.polygons,'loop_start',1,'i'),read(m.polygons,'material_index',1,'i')):
            digest.update(data.tobytes())
        for layer in m.uv_layers:
            digest.update(layer.name.encode())
            digest.update(read(layer.uv,'vector',2).tobytes())
        if key in targets:
            points.append(xyz@mat[:3,:3].T+mat[:3,3])
            digest.update(read(m.corner_normals,'vector',3).tobytes())
        else:
            digest.update(str([a.name for a in m.materials]).encode())
        for field in ('press','tone','rut','ridge','edge_m','wood_m','patina','sawn'):
            if field in m.attributes:
                attr = m.attributes[field]
                prop,width = ('value',1) if attr.data_type=='FLOAT' else ('vector',3)
                digest.update(read(attr.data,prop,width).tobytes())
    assert s.frame_current==1 and s.unit_settings.scale_length==1
    sun = s.objects['M01.sun']
    light = [sun.data.energy,sun.data.angle,list(sun.data.color),list(map(list,sun.matrix_world)),
             s.world.node_tree.nodes['Background'].inputs['Strength'].default_value,
             s.view_settings.exposure,s.view_settings.look,s.view_settings.view_transform]
    if sample:
        np.save(out/(sample+'.npy'),np.vstack(points))
    print('FIXED',count,n,digest.hexdigest(),flush=True)
    return dict(meshes=digest.hexdigest(),light=light,libs=sorted(i.filepath for i in bpy.data.libraries))


def validate():
    service = bpy.data.collections['M03 • PCGEx · разметка']
    layer = bpy.context.view_layer.layer_collection.children['M03 • Двор · схема'].children[service.name]
    visibility = service.hide_viewport,layer.hide_viewport
    record,items = export()
    service.hide_viewport,layer.hide_viewport = visibility
    gate06.update()
    assert record==json.loads(ref.read_text('utf8'))
    audit(record,items)
    assert all(o.data.uv_layers for o in items.values() if o.type=='MESH')
    gate06.mode = 'gate-'+mode
    gate06.check()
    shelter08.validate('shelter-'+mode,ref)
    info = {}
    attrs = hashlib.sha256()
    for key in targets:
        ob = obs[key]
        m = ob.data
        row = mesh_report(ob)
        info[key] = row
        uv = row['uv']['RailUV' if key in rails else 'GateUV']
        assert not any(uv[k] for k in ('negative','collapsed','outside','invalid'))
        assert not any(row[k] for k in ('tiny','bad_normals','reversed_corners','boundary','multi',
                      'loose_vertices','loose_edges','winding','invalid_material')),key
        assert all(m.materials[int(i)].name.startswith('M12.') for i in row['materials'])
        if key not in hardware:
            for field in ('tone12','cut12','use12'):
                prop,width = ('value',1) if field=='tone12' else ('vector',3)
                data = read(m.attributes[field].data,prop,width)
                assert np.isfinite(data).all()
                attrs.update(data.tobytes())
    print('TARGETS',len(info),sum(r['vertices'] for r in info.values()),
          sum(r['triangles'] for r in info.values()))
    info['attrs'] = attrs.hexdigest()
    for name in ('M12.Касания','M12.Торцы','M09.Oak'):
        im = next(i for i in bpy.data.images if i.name.startswith(name))
        assert im.packed_file and im.size[0] and im.colorspace_settings.name=='Non-Color'
        print('PACKED',im.name,im.size[:])
    (out/(mode+'.json')).write_text(json.dumps(info,indent=2,ensure_ascii=False),'utf8')
    if mode=='verify':
        for prefix in ('','gate-','shelter-'):
            assert sha(out/(prefix+'save.json'))==sha(out/(prefix+'verify.json')),prefix
    print('WOOD OK',mode,flush=True)


if mode in ('try','save','check'):
    initial = baseline('v11' if mode=='save' else None)
    build()
    assert baseline()==initial
if mode in ('check','save','verify'):
    if mode=='verify':
        assert baseline('v12')==json.loads((out/'fixed.json').read_text('utf8'))
    validate()
if mode=='save':
    assert baseline()==initial
    (out/'fixed.json').write_text(json.dumps(initial,indent=2),'utf8')
    s.render.filepath = '//Mill-v12/'
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False)=={'FINISHED'}
if mode in ('try','final'):
    pictures()
