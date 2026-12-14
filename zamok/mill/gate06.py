"""Ворота v06. Локальные оси створки: X вдоль бруса, Z вверх."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from mill_site import s, path, out, camera, setup, render
from gate_uv import mesh_report, unwrap, pack
from yard_export import export, audit

mode = sys.argv[-1]
source = path.with_name('Bedzin mill v05.blend')
ref = path.parent/'Mill-v05'/'bedzin_mill.json'
if __name__ != '__main__' and path.name in ('Bedzin mill v07.blend','Bedzin mill v10.blend'):
    assert out == path.parent/('Mill-'+path.stem[-3:])
else:
    assert path.name == 'Bedzin mill v06.blend' and out == path.parent/'Mill-v06'
assert not path.is_symlink() and not out.is_symlink() and not path.samefile(source)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
if path.name == 'Bedzin mill v06.blend':
    assert sha(source) == 'c3e3d94c714880000d7243e1ec99c90ee442089f06460fb5b9a130b5abdd9d5b'
    assert sha(ref) == 'd9078153f2ea6fd1f176bf6c2b97a109d4c2f7a66168d68af30aba051d0ab57b'
s.frame_set(1)
objects = {o['pcg_id']:o for o in s.objects if 'pcg_id' in o}
root = objects['entry']
sides = [('entry.north',1),('entry.south',-1)]
stroke = .26
update = bpy.context.view_layer.update


def finish(name, rgb, metal=0, grain=None, wear=False):
    m = bpy.data.materials.new('M06.'+name)
    m.diffuse_color = (*rgb,1)
    if not m.node_tree:
        m.use_nodes = True
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    bs = nodes.get('Principled BSDF')
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Roughness'].default_value = .51 if metal else .78
    def node(t,x,y):
        n = nodes.new('ShaderNode'+t)
        n.location = x,y
        return n
    coord = node('TexCoord',-1250,0).outputs['Object']
    scale = node('VectorMath',-1000,0)
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = grain or (30,30,30)
    link(coord,scale.inputs[0])
    noise = node('TexNoise',-790,0)
    noise.inputs['Scale'].default_value = 1
    noise.inputs['Detail'].default_value = 4
    link(scale.outputs[0],noise.inputs[0])
    ramp = node('ValToRGB',-540,0)
    for e,p,f in zip(ramp.color_ramp.elements,(.25,.78),(.48,1.42)):
        e.position = p
        e.color = (*(c*f for c in rgb),1)
    link(noise.outputs[0],ramp.inputs[0])
    color = ramp.outputs[0]
    if wear:
        # Проявить волокна около головок креплений и кромок полос.
        sep = node('SeparateXYZ',-1000,440)
        link(coord,sep.inputs[0])
        def op(kind,a,b,x,y):
            n = node('Math',x,y)
            n.operation = kind
            for i,v in enumerate((a,b)):
                if isinstance(v,float):
                    n.inputs[i].default_value = v
                else:
                    link(v,n.inputs[i])
            return n.outputs[0]
        u = op('SUBTRACT',sep.outputs[0],.095,-810,560)
        v = op('SUBTRACT',sep.outputs[2],.1225,-810,350)
        u = op('PINGPONG',u,.206,-630,560)
        v = op('PINGPONG',v,.51,-630,350)
        r = op('ADD',u,v,-450,460)
        r = op('SUBTRACT',.115,r,-280,460)
        mask = op('MULTIPLY',r,5.,-100,460)
        mix = node('MixRGB',100,430)
        mix.inputs[2].default_value = (.58,.326,.144,1)
        link(mask,mix.inputs[0])
        link(color,mix.inputs[1])
        color = mix.outputs[0]
    bump = node('Bump',-240,-210)
    bump.inputs['Strength'].default_value = .24
    bump.inputs['Distance'].default_value = .001 if metal else .002
    link(noise.outputs[0],bump.inputs['Height'])
    bs.location = 380,0
    nodes.get('Material Output').location = 720,0
    link(color,bs.inputs['Base Color'])
    link(bump.outputs[0],bs.inputs['Normal'])
    return m


class Hardware:
    def __init__(self):
        self.v, self.f, self.slots = [],[],[]

    def add(self,verts,faces,slot):
        offset = len(self.v)
        self.v.extend(verts)
        for f in faces:
            self.f.append(tuple(i+offset for i in f))
            self.slots.append(slot)

    def prism(self,points,lower,upper,axis=2,slot=0):
        # Сечение в ориентированной плоскости XY, YZ или ZX.
        n = len(points)
        v = []
        for h in (lower,upper):
            for x,y in points:
                p = (x,y,h)
                v.append(p[2-axis:]+p[:2-axis])
        faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
        self.add(v,faces,slot)

    def box(self,x,y,z,w,d,h,slot=0):
        self.prism([(x+i*w/2,y+j*d/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],
                   z-h/2,z+h/2,slot=slot)

    def round(self,x,y,z,r,h,axis=2,slot=0,n=12):
        a,b,c = ((y,z,x),(z,x,y),(x,y,z))[axis]
        self.prism([(a+r*math.cos(i*math.tau/n),b+r*math.sin(i*math.tau/n)) for i in range(n)],
                   c-h/2,c+h/2,axis,slot)

    def sleeve(self,z):
        n = 16
        v = [(r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),z+h)
             for r,h in [(.020,-.045),(.020,.045),(.012,.045),(.012,-.045)] for i in range(n)]
        self.add(v,[(a*n+i,a*n+j,b*n+j,b*n+i) for a in range(4) for b in [(a+1)%4]
                    for i in range(n) for j in [(i+1)%n]],0)

    def attach(self,parent,key,name,offset=(0,0,0)):
        m = bpy.data.meshes.new('M06.'+name)
        m.from_pydata(self.v,[],self.f)
        for mat in palette:
            m.materials.append(mat)
        for face,slot in zip(m.polygons,self.slots):
            face.material_index = slot
        m.update()
        islands = []
        for face in m.polygons:
            p = [m.vertices[i].co for i in face.vertices]
            u = max((a-b for a,b in zip(p,p[1:]+p[:1])),key=lambda d:d.length).normalized()
            v = face.normal.cross(u)
            uv = np.array([(a.dot(u),a.dot(v)) for a in p])
            uv -= uv.min(axis=0)
            islands.append((list(face.loop_indices),uv,*uv.max(axis=0)))
        pack(m,islands,.0035)
        o = bpy.data.objects.new(m.name,m)
        root.users_collection[0].objects.link(o)
        o.parent = parent
        o.location = offset
        o['pcg_kind'],o['pcg_id'],o['owner'] = 'part',key,parent['pcg_id']
        o['role'] = 'fitting'
        objects[key] = o
        return o


def build():
    global palette
    assert sha(path) == sha(source)
    palette = [finish('Кованое железо',(.061,.053,.045),.76),
               finish('Грани заклёпок',(.15,.128,.097),.7),
               finish('Дубовый засов',(.31,.156,.064),grain=(3,92,82))]
    boards = finish('Плахи у петель',(.405,.224,.098),grain=(73,57,3),wear=True)
    beam = finish('Поперечины',(.209,.103,.043),grain=(3,68,78),wear=True)
    pins = Hardware()
    for key,sign in sides:
        leaf = objects[key]
        m = leaf.data
        assert m.users == 1 and len(m.vertices) == 504
        leaf.matrix_parent_inverse = Matrix.Identity(4)
        leaf.location = (.19,sign*2.337,.19)
        leaf.rotation_euler = (0,0,math.radians(-sign*8))
        # Обе лицевые стороны выходят на дорогу. Освобождаем место под втулку.
        for vert in m.vertices:
            p = vert.co
            p.y *= -sign
            if p.x > 2.22:
                p.x += .07
            elif p.x < .03:
                p.x += .025
        if sign == 1:
            m.flip_normals()
        m.materials[1],m.materials[2] = boards,beam
        m.uv_layers.remove(m.uv_layers.active)
        m.update()
        unwrap(m)
        metal = Hardware()
        for z in (.1235,1.1435):
            h = z+.19
            y = sign*2.337
            pins.box(.172,sign*2.437,h-.062,.012,.147,.14)
            pins.box(.187,sign*2.39,h-.061,.028,.13,.024)
            pins.round(.19,y,h,.0095,.14)
            pins.round(.19,y,h+.063,.015,.012,slot=1)
            pins.round(.19,y,h-.051,.018,.010,slot=1)
            for dz in (-.039,.039):
                pins.round(.181,sign*2.465,h-.062+dz,.012,.012,0,1,8)
            metal.sleeve(z)
            metal.box(.009,-sign*.052,z,.012,.078,.05)
            # Кованая полоса с вытянутым остриём и тремя восьмигранными головками.
            outline = [(.004,-.031),(.87,-.022),(.95,-.036),(1.051,0),
                       (.95,.036),(.87,.022),(.004,.031)]
            metal.prism([(z+dz,x) for x,dz in reversed(outline)],-sign*.087-.006,-sign*.087+.006,1)
            for x in (.095,.507,.919):
                metal.round(x,-sign*.099,z,.016,.014,1,1,8)
                metal.round(x,-sign*.108,z,.010,.006,1,1,8)
        for x in ([1.70,2.24] if sign==1 else [2.24]):
            for dz in (-.046,.046):
                metal.box(x,sign*.134,1.1435+dz,.044,.16,.012)
            metal.box(x,sign*.209,1.1435,.044,.012,.103)
            metal.round(x,sign*.219,1.1435,.012,.010,1,1,8)
        metal.attach(leaf,key+'.iron','Петли и скобы '+('С' if sign==1 else 'Ю'))
    pins.attach(root,'entry.pins','Штыри на стойках')
    bolt = Hardware()
    bolt.prism([(-.45,-.023),(-.443,-.032),(.443,-.032),(.45,-.023),
                (.45,.023),(.443,.032),(-.443,.032),(-.45,.023)],-.034,.034,slot=2)
    bolt.box(.025,.056,0,.043,.062,.047,2)
    bolt.round(.025,.093,0,.021,.129,2,2,10)
    bar = bolt.attach(objects['entry.north'],'entry.bolt','Засов',(1.84,.163,1.1435))
    bar['motion'] = 'slide_x'
    bar['role'] = 'bolt'
    bar['stroke_m'] = stroke
    slide = bar.constraints.new('LIMIT_LOCATION')
    slide.name = 'Ход засова · 26 см'
    slide.owner_space = 'LOCAL'
    slide.use_transform_limit = True
    for axis,value in zip('xyz',bar.location):
        setattr(slide,'use_min_'+axis,True)
        setattr(slide,'use_max_'+axis,True)
        setattr(slide,'min_'+axis,value)
        setattr(slide,'max_'+axis,value+(stroke if axis=='x' else 0))
    bar.lock_location = (False,True,True)
    bar.lock_rotation = (True,True,True)
    bar.lock_scale = (True,True,True)
    for key,sign in sides:
        leaf = objects[key]
        leaf.lock_location = (True,True,True)
        leaf.lock_rotation = (True,True,False)
        leaf.lock_scale = (True,True,True)
        limit = leaf.constraints.new('LIMIT_ROTATION')
        limit.name = 'Поворот створки · 82°'
        limit.owner_space = 'LOCAL'
        limit.use_transform_limit = True
        limit.use_limit_z = True
        limit.min_z,limit.max_z = sorted(math.radians(-sign*i) for i in (8,90))
    update()


def local(o):
    if o == root:
        return Matrix.Identity(4)
    if o.parent is None:
        return root.matrix_world.inverted() @ o.matrix_world
    return local(o.parent) @ o.matrix_parent_inverse @ o.matrix_basis


def check():
    graph = bpy.context.evaluated_depsgraph_get()
    meshes = {}
    report = {}
    for key,o in objects.items():
        if not (key.startswith('entry.') or key in ('entry','entry_south','entry_north')) or o.type != 'MESH':
            continue
        ev = o.evaluated_get(graph)
        m = ev.data
        meshes[key] = ([v.co.copy() for v in m.vertices],[p.vertices[:] for p in m.polygons],local(o))
        if '_' in key:
            continue
        row = report[key] = mesh_report(ev)
        uv = row['uv']['GateUV']
        assert not any(uv[k] for k in ('negative','collapsed','outside','invalid'))
        assert not any(row[k] for k in ('tiny','bad_normals','reversed_corners','boundary',
                                        'multi','winding','invalid_material')),key
    (out/(mode+'.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf8')

    def body(key,delta=0,slide=0):
        points,faces,mat = meshes[key]
        owner = key.removesuffix('.iron') if key != 'entry.bolt' else 'entry.north'
        if owner in dict(sides):
            hinge = meshes[owner][2].translation
            t = Matrix.Translation(hinge)
            mat = t @ Matrix.Rotation(math.radians(-dict(sides)[owner]*delta),4,'Z') @ t.inverted() @ mat
        mat = mat @ Matrix.Translation((slide,0,0))
        v = [mat @ p for p in points]
        return BVHTree.FromPolygons(v,faces),v

    fixed = {k:body(k)[0] for k in ('entry','entry.pins','entry_north','entry_south')}
    collisions = {}
    def test(a,b,step,left,right):
        if left.overlap(right):
            collisions.setdefault(a+' / '+b,[]).append(step)

    ground = [s.objects['valley_land']]+[o for o in s.objects if 'вытоптанная земля' in o.name]
    print('GROUND', [o.name for o in ground])
    assert len(ground)>1
    surfaces = [(o.evaluated_get(graph),o.matrix_world.inverted() @ root.matrix_world) for o in ground]
    floor_gap = math.inf
    limits = []
    clear = []
    for step in range(165):
        groups = []
        for key,sign in sides:
            group = [key,key+'.iron']+(['entry.bolt'] if sign==1 else [])
            moving = {k:body(k,step/2) for k in group}
            for p in moving[key][1]:
                if p.z > .191:
                    continue
                heights = []
                for terrain,transform in surfaces:
                    orig = transform @ p
                    down = transform.to_3x3() @ Vector((0,0,-1))
                    hit,point,_,_ = terrain.ray_cast(orig-down,down)
                    if hit:
                        heights.append((point-orig).dot(down)/down.length_squared)
                assert heights
                floor_gap = min(floor_gap,min(heights))
            for k,(tree,_) in moving.items():
                for label,other in fixed.items():
                    test(k,label,step,tree,other)
            groups.append(min(sign*p.y for _,verts in moving.values() for p in verts))
        limits.append(groups)
        if step in (0,164):
            clear.append(sum(groups))
    # Раздельные полупространства гарантируют зазор и при разных углах.
    margin = np.min(limits,axis=0)
    print('GROUND GAP',floor_gap)
    assert floor_gap > 0
    print('PASSAGE',clear,'INDEPENDENT',margin)
    assert min(margin)>0
    closed = {k:body(k,82)[0] for k in meshes if k != 'entry.bolt'}
    for i in range(53):
        tree,_ = body('entry.bolt',82,i*.005)
        for k,other in closed.items():
            test('bolt',k,i,tree,other)
    for k,seq in collisions.items():
        print('HIT',k,min(seq),max(seq),len(seq))
    assert not collisions
    assert clear[0] >= 3.876 and .013 < clear[-1] < .015
    for key,sign in sides:
        leaf = objects[key]
        assert leaf.parent == root and math.dist(leaf.location,(.19,sign*2.337,.19)) < 1e-5
        other = objects[sides[int(sign==1)][0]]
        mat = other.matrix_world.copy()
        leaf.rotation_euler.z = -sign*math.pi/2
        update()
        assert other.matrix_world == mat
        for k in [key,key+'.iron']+(['entry.bolt'] if sign==1 else []):
            ev = objects[k].evaluated_get(graph)
            actual = root.matrix_world.inverted() @ ev.matrix_world
            assert max(math.dist(actual@v.co,p) for v,p in zip(ev.data.vertices,body(k,82)[1])) < .0002
        leaf.rotation_euler.z = -sign*math.radians(8)
        update()


    bar = objects['entry.bolt']
    x = bar.location.x
    bar.location.x += stroke
    update()
    assert abs((objects['entry.north'].matrix_world.inverted() @ bar.matrix_world).translation.x-2.10)<.0002
    bar.location.x = x
    update()


if __name__ == '__main__' and mode in ('trial','save'):
    build()
    check()
    if mode == 'save':
        assert bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False) == {'FINISHED'}


def pictures():
    setup()
    s.cycles.max_bounces = 4
    s.view_settings.exposure = .33
    for group in s.collection.children:
        if not group.name.startswith(('M01','M03')):
            group.hide_render = True
    for name in ('valley_land','valley_roads','valley_brook'):
        s.collection.objects.link(s.objects[name])

    def shot(name,eye,target,lens):
        camera('M01.'+name,eye,target,lens)
        render(name,'',1440,900,24)

    shot('gate',(-26.5,13.6,5.2),(-18.8,15.95,3.55),36)
    shot('hinge',(-19.36,17.00,4.27),(-18.68,18.271,3.91),58)
    for key,sign in sides:
        objects[key].rotation_euler.z = -sign*math.pi/2
    objects['entry.bolt'].location.x = 2.10
    update()
    shot('closed',(-26.65,15.2,4.61),(-18.8,15.95,3.68),45)
    shot('bolt',(-16.65,15.55,4.47),(-18.7,16.08,3.87),49)


if __name__ == '__main__' and mode == 'pictures':
    pictures()
elif __name__ == '__main__' and mode == 'verify':
    check()
    assert json.loads((out/'save.json').read_text('utf8')) == json.loads((out/'verify.json').read_text('utf8'))
    data,scene_objects = export()
    audit(data,scene_objects)
    expected = json.loads(ref.read_text('utf8'))
    for k in expected:
        if k != 'parts':
            assert expected[k] == data[k], k
    old = {item['id']:item for item in expected['parts']}
    new = {item['id']:item for item in data['parts']}
    assert new.keys()-old.keys() == {'entry.pins','entry.north.iron','entry.south.iron','entry.bolt'}
    for key in old:
        if key not in dict(sides):
            assert old[key] == new[key],key
        else:
            assert math.dist(new[key]['origin_m'],[-18.81,15.95+dict(sides)[key]*2.337,2.80423]) < .0002
    (out/'bedzin_mill.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
    print('GATE OK')
