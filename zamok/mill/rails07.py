"""Бендзин v07. Изгороди по осям v06, отдельная коновязь."""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).parent))
from mill_site import s, path, out, hit, camera, setup, render, Z
from yard_export import export, audit
from gate_uv import mesh_report, pack
import gate06

mode = sys.argv[-1]
source = path.with_name('Bedzin mill v06.blend')
ref = path.parent/'Mill-v06'/'bedzin_mill.json'
assert path.name == 'Bedzin mill v07.blend' and out == path.parent/'Mill-v07'
assert not path.is_symlink() and not out.is_symlink() and not path.samefile(source)
assert gate06.sha(source) == 'd7dd1873dc5fb5c714ecdbeaed0959617e89a35cefa11bacfe9b64c582e62ab1'
assert gate06.sha(ref) == '9cac653f31cbc99808e0c21b02618eec718971b435d2ea73687af61baa1adcd9'
old = json.loads(ref.read_text('utf8'))
origins = {i['id']:V(i['origin_m']) for i in old['modules']}
axes = {i['owner']:i['points_m'] for i in old['paths'] if i['role']=='fence_axis'}
keys = sorted(axes)+['hitch']
assert len(keys)==6
objects = gate06.objects
X,Y = V((1,0,0)),V((0,1,0))


def timber(name,color,ends=False):
    # Локальные координаты каждого бруса сохраняют продольное волокно на поворотах.
    m = gate06.finish('07 '+name,color,grain=(54,54,3))
    m.name = 'M07.'+name
    nodes,links = m.node_tree.nodes,m.node_tree.links
    def attr(label,x,y):
        a = nodes.new('ShaderNodeAttribute')
        a.attribute_name = label
        a.location = x,y
        return a
    coords = attr('wood_m',-1400,300)
    scale = next(n for n in nodes if n.type=='VECT_MATH')
    links.new(coords.outputs['Vector'],scale.inputs[0])
    if ends:
        wave = nodes.new('ShaderNodeTexWave')
        wave.location = -820,450
        wave.wave_type = 'RINGS'
        wave.rings_direction = 'Z'
        wave.inputs['Scale'].default_value = 61
        wave.inputs['Distortion'].default_value = 3.2
        links.new(coords.outputs['Vector'],wave.inputs['Vector'])
        links.new(wave.outputs[0],next(n for n in nodes if n.type=='VALTORGB').inputs[0])
    bs = nodes.get('Principled BSDF')
    mult = nodes.new('ShaderNodeMixRGB')
    mult.location = 110,260
    mult.blend_type = 'MULTIPLY'
    mult.inputs[0].default_value = 1
    links.new(bs.inputs['Base Color'].links[0].from_socket,mult.inputs[1])
    links.new(attr('patina',-190,460).outputs['Fac'],mult.inputs[2])
    links.new(mult.outputs[0],bs.inputs['Base Color'])
    return m


def section(n):
    if n==8:
        return [(-.76,-1),(.78,-1),(1,-.77),(1,.81),(.75,1),(-.8,1),(-1,.74),(-1,-.8)]
    return [(math.cos(i*math.tau/n),math.sin(i*math.tau/n)) for i in range(n)]


class Rail:
    def __init__(self,key):
        self.key = key
        self.rand = random.Random('mill07/'+key).uniform
        self.verts,self.faces,self.slots,self.islands = [],[],[],[]
        self.wood,self.wear = [],[]
        self.counts = dict(posts=0,rails=0,pegs=0,rings=0)
        self.loops = 0

    def face(self,ids,slot,uv,chart):
        self.faces.append(ids)
        self.slots.append(slot)
        for p in uv:
            chart[self.loops] = p
            self.loops += 1

    def island(self,chart):
        xy = np.array(list(chart.values()))
        if np.ptp(xy[:,0]) < np.ptp(xy[:,1]):
            xy = xy[:,::-1]*[1,-1]
        xy -= xy.min(axis=0)
        self.islands.append((list(chart),xy,*xy.max(axis=0)))

    def sweep(self,rows,profile,slot,cycle=False):
        # rows: центр, оси сечения с радиусами, коэффициент потемнения.
        n = len(profile)
        k = len(self.verts)
        lengths = [0.]
        seed = self.rand(0,20)
        for i,(p,u,v,tone) in enumerate(rows):
            if i:
                lengths.append(lengths[-1]+(p-rows[i-1][0]).length)
            for x,y in profile:
                self.verts.append(p+x*u+y*v)
                self.wood.append((x*u.length,y*v.length,seed+lengths[-1]))
                self.wear.append(tone)
        if cycle:
            lengths.append(lengths[-1]+(rows[-1][0]-rows[0][0]).length)
        ring = self.verts[k:k+n]
        dist = [0.]
        for a,b in zip(ring,ring[1:]+ring[:1]):
            dist.append(dist[-1]+(a-b).length)
        chart = {}
        for i in range(len(lengths)-1):
            # У длинной перекладины шов за средней обоймой.
            if lengths[-1]>4 and i==len(rows)//2:
                self.island(chart)
                chart = {}
            a,b = k+i*n,k+((i+1)%len(rows))*n
            for j in range(n):
                t = (j+1)%n
                self.face([a+j,a+t,b+t,b+j],slot,
                          [(dist[j],lengths[i]),(dist[j+1],lengths[i]),
                           (dist[j+1],lengths[i+1]),(dist[j],lengths[i+1])],chart)
        self.island(chart)
        if not cycle:
            for i,sign in [(0,-1),(len(rows)-1,1)]:
                chart = {}
                ids = list(range(k+i*n,k+(i+1)*n))[::sign]
                self.face(ids,2 if slot!=3 else 3,
                          [(self.wood[j][0]*sign,self.wood[j][1]) for j in ids],chart)
                self.island(chart)

    def pin(self,p,d,r,slot):
        u = d.cross(Z).normalized()
        v = d.normalized().cross(u)
        self.sweep([(p+t*d,u*r*f,v*r*f,1) for t,f in [(0,1),(.93,1),(1,.81)]],section(10),slot)

    def post(self,p,side,hitch=False):
        self.counts['posts'] += 1
        radius = .092 if hitch else self.rand(.061,.070)
        height = .97 if hitch else self.rand(1.09,1.19)
        lean = V((self.rand(-.013,.013),self.rand(-.013,.013),0)) if not hitch else V()
        rows = []
        phase = self.rand(-.08,.08) if not hitch else 0
        for z,r,t in [(-.245,1.04,.36),(.035,1,.49),(.216,1,.86),
                      (.68,.985,1),(height-.045,.96,1),(height,.73,1.2)]:
            theta = phase+z*.032 if not hitch else 0
            u = side*math.cos(theta)+Z.cross(side)*math.sin(theta)
            rows.append((p+z*(Z+lean),u*radius*r,Z.cross(u)*radius*r,t))
        self.sweep(rows,section(8),0)
        if not hitch:
            for z in (.448,.922):
                self.pin(p+z*(Z+lean)-Z.cross(side)*.081,Z.cross(side)*.162,.014,1)
                self.counts['pegs'] += 1

    def pole(self,a,b,hitch=False):
        self.counts['rails'] += 1
        axis = (b-a).normalized()
        u = Z.cross(axis).normalized()
        v = axis.cross(u)
        radius = .069 if hitch else self.rand(.044,.05)
        profile = section(8 if hitch else 11)
        if not hitch:
            profile = [(x*f,y*f) for (x,y) in profile for f in [self.rand(.91,1.07)]]
        rows = []
        bow = self.rand(-.016,.016)
        sag = self.rand(.004,.023)
        tint = self.rand(.87,1.09)
        for t in (0,.01,.09,.26,.5,.74,.91,.99,1):
            w = math.sin(math.pi*t)
            p = a.lerp(b,t)
            if not hitch:
                p += w*(u*bow-v*sag)
            r = radius*(.91 if t in (0,1) else 1)
            if not hitch:
                r *= 1+.036*math.sin(5*t)
            rows.append((p,u*r,v*r,tint*(1.21 if hitch and .2<t<.8 else 1)))
        self.sweep(rows,profile,1)

    def torus(self,p,u,v,r,tube):
        rows = []
        for i in range(24):
            ang = math.tau*i/24
            radial = math.cos(ang)*u+math.sin(ang)*v
            rows.append((p+r*radial,radial*tube,v.cross(u)*tube,1))
        self.sweep(rows,section(7),3,True)

    def iron(self,p):
        self.counts['rings'] += 1
        # Скоба под перекладиной, кольцо свободно проходит сквозь ушко.
        eye = p+.813*Z-.123*Y
        self.pin(eye+.015*Y,.052*Y,.012,3)
        self.torus(eye,Y,Z,.024,.007)
        self.torus(eye-.055*Z,X,Z,.064,.008)
        for side in (-1,1):
            self.pin(p+.885*Z+.071*side*Y,.034*side*Y,.017,3)
        # Кованая полоса огибает верх поперечины.
        contour = [(-.097,.855),(-.094,.954),(-.073,1.059),(-.055,1.073),
                   (.055,1.073),(.073,1.059),(.094,.954),(.097,.855)]
        rows = []
        for i,(y,z) in enumerate(contour):
            lo,hi = contour[max(i-1,0)],contour[min(i+1,len(contour)-1)]
            d = V((0,hi[0]-lo[0],hi[1]-lo[1])).normalized()
            rows.append((p+Y*y+Z*z,.024*X,.005*d.cross(X),1))
        self.sweep(rows,section(8),3)

    def finish(self):
        m = bpy.data.meshes.new('M07.'+self.key)
        m.from_pydata(self.verts,[],self.faces)
        for mat in palette:
            m.materials.append(mat)
        m.polygons.foreach_set('material_index',np.array(self.slots,np.int32))
        m.update()
        for name,kind,field,values in [('wood_m','FLOAT_VECTOR','vector',self.wood),
                                        ('patina','FLOAT','value',self.wear)]:
            attr = m.attributes.new(name,kind,'POINT')
            attr.data.foreach_set(field,np.array(values,np.float32).ravel())
        pack(m,self.islands,.012,'RailUV')
        ob = objects[self.key]
        assert ob.data.users == 1 and not ob.library
        ob.modifiers.clear()
        ob.data = m
        print(self.key,self.counts)


def trace(key):
    points = [V(p) for p in axes[key]]
    if key=='garden_west':
        # Привязка перегородки на прямом участке, проекция сохраняет линию ограды.
        a,b = points[2:4]
        d = (b-a).xy
        foot = a.lerp(b,(origins['garden_divider']-a).xy.dot(d)/d.length_squared)
        points.insert(3,foot)
    chain = [points[0]]
    for a,b in zip(points,points[1:]):
        n = math.ceil((b-a).xy.length/2.12)
        chain.extend(a.lerp(b,i/n) for i in range(1,n+1))
    for p in chain:
        p.z = hit(p.x,p.y)
    return [p-origins[key] for p in chain]


def build():
    global palette
    assert gate06.sha(path) == gate06.sha(source)
    palette = [timber('Дуб · стойки',(.187,.102,.049)),
               timber('Колотые жерди',(.292,.166,.081)),
               timber('Спил',(.329,.199,.101),True),
               gate06.finish('07 Обоймы',(.069,.058,.046),.73)]
    palette[-1].name = 'M07.Железо'
    for key in keys:
        model = Rail(key)
        if key=='hitch':
            x,y,z = origins[key]
            foot = hit(x,y)-z
            rise = (hit(x+3.9,y)-z-foot)/3.9
            def bar(t):
                return V((t,0,foot+rise*t))
            for t in (0,1.95,3.90):
                model.post(bar(t),X,True)
                model.iron(bar(t))
            model.pole(bar(-.17)+Z,bar(4.05)+Z,True)
        else:
            chain = trace(key)
            for i,p in enumerate(chain):
                if i==0 and key in ('entry_north','entry_south','garden_divider'):
                    continue
                if i==len(chain)-1 and key=='entry_north':
                    continue
                d = chain[min(i+1,len(chain)-1)]-chain[max(0,i-1)]
                d.z = 0
                model.post(p,d.normalized())
            for i,(p,q) in enumerate(zip(chain,chain[1:])):
                axis = (q-p).normalized()
                start = .046
                if i==0 and key.startswith('entry_'):
                    start = .156 if key=='entry_north' else .135
                if i==0 and key=='garden_divider':
                    start = .002
                joint = key in ('garden_divider','entry_north')
                for h in (.448,.922):
                    a = p+Z*(h-(.103 if joint and i==0 and key=='garden_divider' else 0))
                    b = q+Z*(h-(.103 if key=='entry_north' and i==len(chain)-2 else 0))
                    model.pole(a+axis*start,b-axis*.046)
        model.finish()
    bpy.context.view_layer.update()


def connections():
    # Независимая сверка после загрузки. Выделяем отдельные детали по связности.
    import bmesh
    supports,rails,pegs = [],[],[]
    depths = []
    for key in keys+['entry']:
        ob = objects[key]
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        mat = gate06.local(ob)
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
            idx = {v:i for i,v in enumerate(verts)}
            faces = {f for v in verts for f in v.link_faces}
            slots = {f.material_index for f in faces}
            if key=='entry' and len(verts)!=56:
                continue
            ps = [mat @ v.co for v in verts]
            tree = BVHTree.FromPolygons(ps,[[idx[v] for v in f.verts] for f in faces])
            if key=='entry':
                if max(p.z for p in ps)-min(p.z for p in ps)>2:
                    supports.append(tree)
            elif 0 in slots:
                supports.append(tree)
                bottom = min(verts,key=lambda v:v.co.z).co+origins[key]
                depths.append(hit(bottom.x,bottom.y)-bottom.z)
            elif 1 in slots:
                if len(verts)==30:
                    pegs.append(tree)
                else:
                    rails.append((key,tree))
        bm.free()
    print('POSTS',len(supports),len(depths),min(depths),max(depths))
    assert min(depths)>.18 and len(depths)==46 and len(supports)==48
    failed = []
    for key,tree in rails:
        n = sum(bool(tree.overlap(t)) for t in supports)
        if n!=(3 if key=='hitch' else 2):
            failed.append((key,n))
    print('CONNECTIONS',len(rails),len(pegs),failed)
    assert not failed and len(rails)==85 and len(pegs)==86
    assert all(any(t.overlap(p) for t in supports) for p in pegs)



def validate():
    connections()
    report = {}
    ground = ['valley_land']+[o.name for o in s.objects if 'вытоптанная земля' in o.name]
    for key in keys:
        ob = objects[key]
        m = ob.data
        row = report[key] = mesh_report(ob)
        uv = row['uv']['RailUV']
        assert not any(uv[k] for k in ('negative','collapsed','outside','invalid'))
        assert not any(row[k] for k in ('tiny','bad_normals','reversed_corners','boundary','multi',
                                        'loose_vertices','winding','invalid_material')),key
        slots = {i:set() for i in range(4)}
        for f in m.polygons:
            slots[f.material_index].update(f.vertices)
        depths,gaps = [],[]
        for i in slots[0]|slots[1]|slots[3]:
            p = m.vertices[i].co + origins[key]
            top = max(t for name in ground if (t:=hit(p.x,p.y,name)) is not None)
            if i in slots[0]:
                if p.z<top:
                    depths.append(top-p.z)
            else:
                gaps.append(p.z-top)
        assert min(gaps)>0 and depths
        row.update(depth_max=max(depths),clearance_min=min(gaps))
        print('RAIL',key,len(m.vertices),round(uv['coverage'],3),min(gaps),max(depths))
    (out/(mode+'-rails.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    gate06.check()


if mode in ('trial','save'):
    build()
    validate()
    if mode=='save':
        assert bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False)=={'FINISHED'}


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
        render(name,'',1440,900,20)
    shot('hitch',(-9.45,14.18,4.35),(-6.31,18.42,3.04),39)
    shot('ring',(-6.88,17.29,3.47),(-6.15,18.35,3.06),60)
    shot('entry',(-25.8,19.65,4.85),(-19.42,18.87,3.43),44)
    shot('garden',(-26.5,18.04,5.25),(-22.8,22.64,3.64),40)
    shot('slope',(-24.4,9.3,4.18),(-18.91,11.44,2.88),35)


if mode in ('preview','pictures'):
    if mode=='preview':
        build()
    pictures()


if mode=='verify':
    validate()
    for suffix in ('-rails.json','.json'):
        assert (out/('save'+suffix)).read_bytes()==(out/('verify'+suffix)).read_bytes()
    record,obs = export()
    audit(record,obs)
    for k in old:
        if k!='modules':
            assert record[k]==old[k],k
    assert len(record['modules'])==len(old['modules'])
    for a,b in zip(record['modules'],old['modules']):
        if a['id'] in keys:
            a = dict(a,bounds_local_m=b['bounds_local_m'])
        assert a==b,a['id']
    active = {k:o for k,o in obs.items() if o.type=='MESH' and o['pcg_kind'] in ('module','part')}
    missing = sorted(k for k,o in active.items() if not o.data.uv_layers)
    print('MESHES',len(active),'NO UV',missing)
    assert len(active)==73 and missing==['cart_shelter','utility_shed']
    (out/'bedzin_mill.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n','utf8')
    print('RAILS OK')
