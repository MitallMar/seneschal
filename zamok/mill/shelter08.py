"""Навес v08. Местный Y от въезда к задней стенке. Размеры в метрах."""
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector as V, Matrix as M
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).parent))
from mill_site import s, path, out, camera, setup, render, hit, Z
from yard_export import export, audit, local
from gate_uv import mesh_report, pack

mode = sys.argv[-1]
source = path.with_name('Bedzin mill v07.blend')
ref = path.parent/'Mill-v07'/'bedzin_mill.json'
if __name__ != '__main__' and path.name in ('Bedzin mill v09.blend', 'Bedzin mill v10.blend','Bedzin mill v11.blend'):
    assert out == path.parent/('Mill-'+path.stem[-3:])
    mode = 'import'
else:
    assert path.name == 'Bedzin mill v08.blend' and out == path.parent/'Mill-v08'
if path.name == 'Bedzin mill v08.blend':
    assert not path.is_symlink() and not out.is_symlink() and not path.samefile(source)
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(source) == '8fd3972689f9308e822fe2833809ee0511626a4bd69b9325ab41c2e2eb8690ce'
    assert sha(ref) == '72ac88692b3d33770f77b279e4550b82761a89fa6f981f3d4d3bc450279d47c1'
s.frame_set(1)
obs = {o['pcg_id']:o for o in s.objects if 'pcg_id' in o}
shed = obs['cart_shelter']
cart = s.objects['M03.Двуколка · габарит']
base = local @ shed.matrix_world
X,Y = V((1,0,0)),V((0,1,0))
U = random.Random(5808).uniform
posts = [(x,y) for x in (-3.11,0,3.11) for y in (-1.84,1.84)]


def floor(x,y):
    p = base @ V((x,y,0))
    return max(h for name in ('valley_land','M03.Следы и вытоптанная земля · проба')
               if (h:=hit(p.x,p.y,name)) is not None)-p.z


def material(name,rgb,grain):
    m = bpy.data.materials['M07.Дуб · стойки'].copy()
    m.name = 'M08.'+name
    m.diffuse_color = (*rgb,1)
    nodes = m.node_tree.nodes
    ramp = next(n for n in nodes if n.type=='VALTORGB')
    for e,scale in zip(ramp.color_ramp.elements,(.48,1.45)):
        e.color = (*(c*scale for c in rgb),1)
    next(n for n in nodes if n.type=='VECT_MATH').inputs[1].default_value = grain
    return m


class Joinery:
    def __init__(self):
        self.v,self.f,self.slots,self.wood,self.wear = [],[],[],[],[]
        self.charts = []
        self.loops = 0

    def face(self,ids,slot,xy,chart):
        self.f.append(ids)
        self.slots.append(slot)
        for p in xy:
            chart[self.loops] = p
            self.loops += 1

    def island(self,chart):
        uv = np.array(list(chart.values()))
        if np.ptp(uv[:,0])<np.ptp(uv[:,1]):
            uv = uv[:,::-1]*[1,-1]
        uv -= uv.min(axis=0)
        self.charts.append((list(chart),uv,*uv.max(axis=0)))

    def bar(self,p,q,width,depth,slot=0,axis=X,bevel=.012,tone=None):
        p,q = V(p),V(q)
        d = (q-p).normalized()
        u = (axis-axis.dot(d)*d).normalized()
        v = d.cross(u)
        assert v.length>.99
        a,b = width/2,depth/2
        e = min(bevel,.48*a,.48*b)
        if slot==4:
            profile = [(a*math.cos(j*math.pi/4),b*math.sin(j*math.pi/4)) for j in range(8)]
        elif not e:
            profile = [(-a,-b),(a,-b),(a,b),(-a,b)]
        else:
            profile = [(-a+e,-b),(a-e,-b),(a,-b+e),(a,b-e),
                       (a-e,b),(-a+e,b),(-a,b-e),(-a,-b+e)]
        n = len(profile)
        k = len(self.v)
        h = (p-q).length
        seed = U(0,100)
        tint = tone if tone is not None else U(.81,1.11)
        for end,center in enumerate((p,q)):
            for x,y in profile:
                if slot==3:
                    x *= U(.925,1.038)
                    y *= U(.93,1.036)
                self.v.append(center+x*u+y*v)
                self.wood.append((x,y,seed+end*h))
                self.wear.append(tint*(.61 if slot in (0,3) and d.z>.97 and not end else 1))
        side = {}
        t = 0
        for j in range(n):
            i = (j+1)%n
            next_t = t+math.dist(profile[i],profile[j])
            self.face([k+j,k+i,k+n+i,k+n+j],slot,
                      [(t,0),(next_t,0),(next_t,h),(t,h)],side)
            t = next_t
        self.island(side)
        for start,sign in [(k,-1),(k+n,1)]:
            cap = {}
            ids = list(range(start,start+n))[::sign]
            self.face(ids,5 if slot in (0,1) else slot,
                      [(self.wood[j][0]*sign,self.wood[j][1]) for j in ids],cap)
            self.island(cap)

    def pin(self,p,d):
        p = V(p)
        self.bar(p-.036*d,p+.016*d,.036,.036,4,Z)

    def finish(self):
        m = bpy.data.meshes.new('M08.Навес · два пролёта')
        m.from_pydata(self.v,[],self.f)
        for mat in [material('Тёсаный дуб',(.178,.088,.039),(62,62,3)),
                    material('Обшивка',(.30,.165,.078),(72,72,3)),
                    material('Выветренная дранка',(.191,.153,.115),(92,80,5)),
                    material('Камень',(.237,.205,.168),(14,14,14)),
                    material('Нагели',(.345,.193,.085),(32,32,8)),
                    bpy.data.materials['M07.Спил']]:
            m.materials.append(mat)
        m.polygons.foreach_set('material_index',np.array(self.slots,np.int32))
        for name,kind,field,values in [('wood_m','FLOAT_VECTOR','vector',self.wood),
                                        ('patina','FLOAT','value',self.wear)]:
            attr = m.attributes.new(name,kind,'POINT')
            attr.data.foreach_set(field,np.array(values,np.float32).ravel())
        m.update()
        pack(m,self.charts,.036,'ShelterUV',max_width=24)
        assert shed.data.users==1 and not shed.library
        shed.modifiers.clear()
        shed.data = m
        bpy.context.view_layer.update()


def frame(b):
    for x,y in posts:
        # Высоты по девяти точкам с учётом слоя утоптанного грунта.
        heights = [floor(x+i,y+j) for i in (-.19,0,.19) for j in (-.19,0,.19)]
        z = max(heights)+.145
        b.bar((x,y,min(heights)-.18),(x,y,z-.084),.38,.38,3,bevel=.055)
        b.bar((x,y,z-.092),(x,y,z),.394,.398,3,bevel=.046,tone=1.14)
        b.bar((x,y,z-.005),(x,y,2.52),.24,.232)
        # Продольные и поперечные подкосы в разных плоскостях.
        sign = math.copysign(1,y)
        b.bar((x,y-sign*.048,1.87),(x,y-sign*.805,2.715),.142,.154,0)
        for side in (-1,1):
            if abs(x+side)>3.11:
                continue
            b.bar((x+side*.044,y,1.893),(x+side*.757,y,2.558),.137,.16,0,Y)
            b.pin((x+side*.676,y+sign*.118,2.59),sign*Y)
        for h in (1.925,2.415):
            b.pin((x,y+sign*.116,h),sign*Y)
        if x:
            b.pin((x+math.copysign(.12,x),y,1.995),math.copysign(1,x)*X)
    for y in (-1.84,1.84):
        b.bar((-3.54,y,2.619),(3.54,y,2.619),.245,.278,0,Y)
    for x in (-3.11,0,3.11):
        b.bar((x,-2.07,2.728),(x,2.07,2.728),.198,.19)
        b.bar((x,0,2.80),(x,0,3.92),.151,.155)
        for side in (-1,1):
            b.bar((x,side*1.168,2.77),(x,side*.037,3.65),.113,.124)
    b.bar((-3.68,0,3.872),(3.68,0,3.872),.159,.176,0,Y)
    # Низкий дощатый экран у задних стоек с перемычками и перепадом по земле.
    for sign in (-1,1):
        for h in (.486,1.19):
            b.bar((sign*.06,1.84,h),(sign*3.06,1.84,h),.108,.118,0,Y)
        for i in range(15):
            x = sign*(.12+(i+.5)*(2.87/15))
            b.bar((x,1.765,floor(x,1.765)+U(.094,.133)),(x,1.765,1.28+U(-.012,.012)),
                  .182,.05,1,bevel=.005)
        b.bar((sign*.079,1.797,1.309),(sign*3.043,1.797,1.309),.192,.06,0,Y)


def covering(b):
    slope = 1.32/1.99
    def roof(x,y,z=0):
        return V((x,y,4.04-abs(y)*slope+z))
    for sign in (-1,1):
        for x in np.linspace(-3.42,3.42,13):
            b.bar(roof(x,0),roof(x,sign*2.337),.104,.153,0)
        # Настил из досок удерживает дранку. Ряды перекрывают стыки соседних рядов.
        for j in range(14):
            y = sign*(j+.5)*2.405/14
            along = V((0,1,-sign*slope))
            b.bar(roof(-3.604,y,.098),roof(3.604,y,.098),.205,.038,1,along,.004)
        for j in range(10):
            step = 2.45/10
            ends = [-3.6]+[i*.2-3.6+(j%2)*.1+U(-.029,.029)
                          for i in range(1-j%2,36)]+[3.6]
            for a,c in zip(ends,ends[1:]):
                x = (a+c)/2
                top = max(.005,j*step-.061)
                toe = (j+1)*step+U(-.013,.014)
                b.bar(roof(x,sign*top,.132),roof(x,sign*toe,U(.174,.187)),c-a-.002,
                      .029,2,X,0,U(.69,1.26))
        for side in (-1,1):
            x = side*3.626
            b.bar(roof(x,0,.075),roof(x,sign*2.456,.075),.087,.234,0)
            for y in (.16,1.04,2.295):
                b.pin(roof(x+side*.044,sign*y,.091),side*X)
        b.bar(roof(-3.65,sign*2.363),roof(3.65,sign*2.363),.086,.145,0,Y)
        b.bar(roof(-3.724,sign*.066,.20),roof(3.724,sign*.066,.20),.235,.065,0,
              V((0,1,-sign*slope)))
    # Проветриваемые фронтоны.
    for sign in (-1,1):
        x = sign*3.226
        for i in range(-9,10):
            y = i*.171
            if abs(i)==1:
                continue
            b.bar((x,y,2.697),(x,y,3.985-abs(y)*slope),.151,.048,1,Y,.005)
        for side in (-1,1):
            b.bar(roof(sign*3.178,0,-.077),roof(sign*3.178,side*1.895,-.077),.127,.121,0)


def build():
    assert sha(path)==sha(source)
    model = Joinery()
    frame(model)
    covering(model)
    model.finish()


def pictures():
    setup()
    s.cycles.max_bounces = 5
    s.view_settings.exposure = .33
    for group in s.collection.children:
        if not group.name.startswith(('M01','M03')):
            group.hide_render = True
    for name in ('valley_land','valley_roads','valley_brook'):
        s.collection.objects.link(s.objects[name])

    def shot(name,eye,target,lens):
        camera('M01.'+name,base@V(eye),base@V(target),lens)
        render(name,'',1536,960,20)

    shot('shelter',(-5.96,-9.2,3.54),(0,0,1.93),35)
    shot('frame',(2.54,-4.25,1.31),(.26,.55,2.18),27)
    shot('from-entry',(-11.4,-5.72,2.08),(0,.1,1.85),39)
    shot('tiles',(7.5,-5.8,6.45),(.4,0,2.57),35)
    if mode in ('pictures','preview'):
        cart.matrix_world = shed.matrix_world @ test_drive()
        bpy.context.view_layer.update()
        shot('parked',(3.26,-9.17,2.3),(.45,-.5,1.75),32)
        # Только для контрольного кадра. Выбрать целые детали ниже подкосов.
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(shed.data)
        keep = {v for v in bm.verts if v.co.z<1.6}
        todo = list(keep)
        while todo:
            v = todo.pop()
            for e in v.link_edges:
                w = e.other_vert(v)
                if w not in keep:
                    keep.add(w)
                    todo.append(w)
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in keep],context='VERTS')
        temp = shed.data.copy()
        bm.to_mesh(temp)
        bm.free()
        shed.data = temp
        cam = camera('M01.parking',base@V((0,-1,18)),base@V((0,-1,0)),50,10.6)
        cam.rotation_euler = shed.matrix_world.to_euler()
        render('parking','',1440,960,16)


if mode in ('trial','save','preview'):
    build()



def geometry(ob):
    m = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    return [v.co.copy() for v in m.vertices],[f.vertices[:] for f in m.polygons]


def bvh(geo,tr):
    return BVHTree.FromPolygons([tr@v for v in geo[0]],geo[1])


def test_drive():
    # Габарит исходной двуколки. Отрицательный Y тележки направлен под навес.
    geo = geometry(cart)
    points = np.array(geo[0])
    low = [v for v in geo[0] if v.z<.065]
    print('CART',len(geo[0]),points.min(0),points.max(0))
    obstacles = {}
    inv = shed.matrix_world.inverted()
    for key in ('cart_shelter','hitch'):
        ob = obs[key]
        obstacles[key] = bvh(geometry(ob),inv @ ob.matrix_world)
    def pose(x,y,slope):
        rot = M.Rotation(math.pi+math.atan(slope),4,'Z')
        mat = M.Translation((x,y,0)) @ rot
        # Посадить нижние точки обоих колёс на слой двора поперечным наклоном.
        for _ in range(2):
            heights = []
            for sign in (-1,1):
                wheel = [mat@v for v in low if sign*v.x>0]
                heights.append(max(floor(v.x,v.y)-v.z for v in wheel))
            mat.translation.z += sum(heights)*.5
            mat = mat @ M.Rotation(math.atan((heights[0]-heights[1])/1.524),4,'Y')
        return mat

    for center,slope in [(1.63,0),(1.88,.35)]:
        counts = dict.fromkeys(obstacles,0)
        margin = dict.fromkeys(obstacles,10)
        for y in np.linspace(-5.65,.12,145):
            mat = pose(center-slope*(y+1.84),y,slope)
            tree = bvh(geo,mat)
            for name,t in obstacles.items():
                if t.overlap(tree):
                    counts[name] += 1
                if slope:
                    for p in geo[0]:
                        nearest = t.find_nearest(mat@p,margin[name])
                        if nearest[0] is not None:
                            margin[name] = min(margin[name],nearest[3])
        print('PARK',center,slope,counts,margin if slope else None,mat.translation,flush=True)
        if slope:
            assert not any(counts.values())
            parked = np.array([mat@p for p in geo[0]])
            print('PARKED',parked.min(0),parked.max(0))
            return mat


def contacts():
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(shed.data)
    groups = []
    for start in bm.verts:
        if start.tag:
            continue
        todo = [start]
        verts = []
        while todo:
            v = todo.pop()
            if not v.tag:
                v.tag = True
                verts.append(v)
                todo.extend(e.other_vert(v) for e in v.link_edges)
        label = len(groups)
        for v in verts:
            v.index = label
        groups.append(np.mean([v.co[:] for v in verts],axis=0))
    labels = [f.verts[0].index for f in bm.faces]
    bm.free()
    tree = bvh(geometry(shed),M.Identity(4))
    graph = [set() for _ in groups]
    for i,j in tree.overlap(tree):
        a,b = labels[i],labels[j]
        if a!=b:
            graph[a].add(b)
            graph[b].add(a)
    visited = set()
    todo = [0]
    while todo:
        n = todo.pop()
        if n not in visited:
            visited.add(n)
            todo.extend(graph[n])
    print('CONNECTED',len(visited),len(groups),[(i,c.round(3)) for i,c in enumerate(groups) if i not in visited][:8])
    assert len(visited)==len(groups)


def validate(mode,ref):
    contacts()
    data = mesh_report(shed)
    uv = data['uv']['ShelterUV']
    print('MESH',data,flush=True)
    assert not any(uv[k] for k in ('negative','collapsed','outside','invalid'))
    assert not any(data[k] for k in ('tiny','bad_normals','reversed_corners','boundary','multi',
                                      'loose_vertices','loose_edges','winding','invalid_material'))
    # Проверить основания, свободный проход и пересечения с соседями.
    geo = geometry(shed)
    tree = bvh(geo,M.Identity(4))
    depths = []
    overhead = []
    for x,y in posts:
        bottom = min(v.z for v in geo[0] if abs(v.x-x)<.25 and abs(v.y-y)<.25)
        depths.append(floor(x,y)-bottom)
    for x in np.linspace(.66,2.54,17):
        for y in np.linspace(-2.51,1.44,33):
            origin = V((x,y,floor(x,y)))
            top = tree.ray_cast(origin,Z)[0]
            if top is not None:
                overhead.append(top.z-origin.z)
    print('DEPTH',depths,'CLEAR HEIGHT',min(overhead),len(overhead))
    assert min(depths)>.15 and min(overhead)>2
    for key in ('utility_shed','grain_store','garden_west','hitch','miller_home'):
        ob = obs[key]
        touching = tree.overlap(bvh(geometry(ob),shed.matrix_world.inverted() @ ob.matrix_world))
        print('NEIGHBOUR',key,len(touching))
        assert not touching
    test_drive()
    (out/(mode+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    if mode=='save':
        assert bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False)=={'FINISHED'}
    elif mode=='verify':
        assert (out/'save.json').read_bytes()==(out/'verify.json').read_bytes()
        record,items = export()
        audit(record,items)
        old = json.loads(ref.read_text('utf8'))
        for key in old:
            if key!='modules':
                assert record[key]==old[key],key
        assert len(old['modules'])==len(record['modules'])
        for a,b in zip(record['modules'],old['modules']):
            if a['id']=='cart_shelter':
                print('BOUNDS',a['bounds_local_m'])
                a = dict(a,bounds_local_m=b['bounds_local_m'])
            assert a==b,a['id']
        missing = [k for k,o in items.items() if o.type=='MESH' and o['pcg_kind'] in ('module','part')
                   and not o.data.uv_layers]
        assert missing==['utility_shed'],missing
        (out/'bedzin_mill.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n','utf8')
        print('SHELTER OK')


if mode in ('trial','save','verify'):
    validate(mode,ref)
elif mode in ('preview','pictures'):
    pictures()
