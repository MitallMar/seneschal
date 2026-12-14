"""Бендзин v11. Хозяйственный сарай, местный фасад к −Y, высота от пола."""
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix as M, Vector as V
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).parent))
import mill_site as site
import patina09
import shelter08 as old
from mill_site import s, path, out, camera, render, setup, hit, Z
from yard_export import local, export, audit
from gate_uv import read, pack, mesh_report

mode = sys.argv[-1]
source = path.with_name('Bedzin mill v10.blend')
ref = path.parent/'Mill-v10'/'bedzin_mill.json'
assert path.name=='Bedzin mill v11.blend' and out==path.parent/'Mill-v11'
assert not path.is_symlink() and not out.is_symlink() and not path.samefile(source)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)=='cf5d1c4b5825e45c798f4e2661eba4f516df991fa3fdbf80cf9cc085efd88c6f'
assert sha(ref)=='21e29f59a6a6f6cef871b43091552c880afb866fa3bf4a9329c012b95aaa0382'
if mode in ('before','try','check','save'):
    assert sha(path)==sha(source)
if mode in ('try','check'):
    out = site.out = Path.cwd()
root = old.obs['utility_shed']
base = local @ root.matrix_world
X,Y = old.X,old.Y
soil = s.objects['M03.Следы и вытоптанная земля · проба']
bits = s.objects['M10.Крошка и сухие травинки']
sides = [(-1,'utility_shed.left'),(1,'utility_shed.right')]
doc = json.loads(ref.read_text('utf8'))

def ground(x,y):
    p = base@V((x,y,0))
    return max(z for name in ('valley_land',soil.name) if (z:=hit(p.x,p.y,name)) is not None)-p.z

def pictures():
    setup()
    s.cycles.adaptive_threshold = .031
    for group in s.collection.children:
        if not group.name.startswith(('M01','M03')):
            group.hide_render = True
    for name in ('valley_land','valley_roads','valley_brook'):
        s.collection.objects.link(s.objects[name])
    def shot(name,eye,target,lens):
        name = 'shed11_'+name
        assert 'M01.'+name not in s.objects
        camera('M01.'+name,base@V(eye),base@V(target),lens)
        render(name,mode+'-',1536,960,36)
    shot('front',(-.9,-6.79,1.34),(0,-.36,1.6),24)
    shot('gable',(4.81,-4.41,2.75),(.25,-.28,1.69),21)
    shot('path',(-1.9,-4.93,1.27),(-.53,-1.7,1.16),34)
    shot('step',(-1.83,-3.68,.64),(-.29,-1.74,.34),43)
    shot('back',(-6.25,5.97,4.76),(0,.3,1.74),31)
    shot('yard',(-1.32,-14.5,13.8),(.64,-2.95,1.32),32)
    if mode!='before':
        pose(94)
        shot('open',(-.34,-5.52,1.28),(0,-.35,1.15),27)
        s.view_settings.exposure += 4.
        shot('inside',(-.51,-1.47,1.49),(-.22,1.22,1.08),20)
        pose(0)

if mode=='before':
    for y in (-2.47,-2.18,-1.84,0,1.74):
        print('GROUND',y,[round(ground(x,y),3) for x in (-2.29,-1,-.82,0,.82,1,2.29)])
    pictures()


# Вся отделка локальна. Карта M09 уже упакована в v10.
def palette():
    wood = next(i for i in bpy.data.images if i.name.startswith('M09.Oak') and i.packed_file)
    mats = [bpy.data.materials['M09.'+k].copy() for k in
            ('Дуб','Тёс','Дранка','Песчаник','Нагели','Торцы')]
    for m in mats:
        m.name = 'M11.'+m.name.split('.')[1]
    # Более серые стены, тёплые дверные доски и потемневшие от влаги связи.
    for i,scale in enumerate(((.86,.80,.74),(.99,1.04,1.08),(1.11,1.00,.91),(1.07,1.04,.98))):
        ramp = next(n for n in mats[i].node_tree.nodes if n.type=='VALTORGB')
        for e in ramp.color_ramp.elements:
            e.color = (*(np.asarray(e.color[:3])*scale),1)
    mats.append(bpy.data.materials['M06.Кованое железо'].copy())
    mats[-1].name = 'M11.Кованое железо'
    door = patina09.surface('Сарай',[(.018,.009,.003),(.087,.043,.018),(.208,.127,.065),
                                      (.34,.242,.153),(.446,.357,.251)],wood)
    door.name = 'M11.Плахи двери'
    mats.append(door)
    return mats

class Frame(patina09.Hewn):
    def __init__(self,seed):
        super().__init__()
        self.r = random.Random(seed).uniform
        self.names = []
        self.label = 'каркас'

    def bar(self,p,q,width,depth,slot=0,axis=X,bevel=.009,tone=None):
        d = (V(q)-V(p)).normalized()
        assert d.cross(axis).length>.01,(p,q)
        start = len(self.slots)
        self.names.append((len(self.v),self.label))
        super().bar(p,q,width,depth,1 if slot==7 else slot,axis,bevel,tone)
        if slot==7:
            for i in range(start,len(self.slots)):
                if self.slots[i]==1:
                    self.slots[i]=7

    def along(self,a,b,y,z,w,h,slot=0,**kw):
        self.bar((a,y,z),(b,y,z),w,h,slot,Y,**kw)

    def across(self,x,a,b,z,w,h,slot=0,**kw):
        self.bar((x,a,z),(x,b,z),w,h,slot,X,**kw)

    def peg(self,p,axis,r=.014,reach=.024):
        self.bar(V(p)-axis*.021,V(p)+axis*reach,r*2,r*2,4,Z)

    def metal(self,p,q,r,axis=Z,flat=None):
        # Прямые грани без деформации, фаска у полос и восьмигранные штифты.
        p,q = V(p),V(q)
        d = (q-p).normalized()
        if abs(axis.dot(d))>.98:
            axis = X
        u = (axis-axis.dot(d)*d).normalized()
        v = d.cross(u)
        if flat:
            a,b = r,flat
            e = min(a,b)*.33
            profile = [(-a+e,-b),(a-e,-b),(a,-b+e),(a,b-e),
                       (a-e,b),(-a+e,b),(-a,b-e),(-a,-b+e)]
        else:
            profile = [(r*math.cos(j*math.pi/4),r*math.sin(j*math.pi/4)) for j in range(8)]
        start = len(self.v)
        self.names.append((start,self.label))
        length = (p-q).length
        for anchor in (p,q):
            for x,y in profile:
                self.v.append(anchor+x*u+y*v)
                self.wood.append((x,y,(anchor-p).length))
                self.wear.append(.9)
        side = {}
        z = 0
        for i in range(8):
            j = (i+1)%8
            w = z+math.dist(profile[i],profile[j])
            self.face([start+i,start+j,start+j+8,start+i+8],6,
                      [(z,0),(w,0),(w,length),(z,length)],side)
            self.sawn.extend([(0,0,0)]*4)
            z = w
        self.island(side)
        for k,sign in ((start,-1),(start+8,1)):
            cap = {}
            self.face(list(range(k,k+8))[::sign],6,[(x*sign,y) for x,y in profile[::sign]],cap)
            self.sawn.extend([(0,0,0)]*8)
            self.island(cap)

    def finish(self,ob,mats):
        mesh = bpy.data.meshes.new('M11.'+ob['pcg_id'])
        mesh.from_pydata(self.v,[],self.f)
        for m in mats:
            mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',np.asarray(self.slots,'i'))
        for key,kind,domain,field,values in [('wood_m','FLOAT_VECTOR','POINT','vector',self.wood),
                  ('patina','FLOAT','POINT','value',self.wear),('sawn','FLOAT_VECTOR','CORNER','vector',self.sawn)]:
            attr = mesh.attributes.new(key,kind,domain)
            attr.data.foreach_set(field,np.array(values,'f').ravel())
        mesh.update()
        pack(mesh,self.charts,.026,'ShedUV',max_width=24)
        ob.modifiers.clear()
        ob.data = mesh
        bpy.context.view_layer.update()
        print('MODEL',ob.name,len(self.names),len(self.v),flush=True)

xs = [-2.27,-.94,.94,2.27]
ys = [-1.735,0,1.735]
feet = [(x,y) for x in xs for y in ys]
hinge_y = -1.902
hinge_x = .842
hinges = [.355,1.666]

def foundation(b):
    b.label = 'тумбы'
    for x,y in feet:
        h = min(ground(x+i,y+j) for i in (-.16,.16) for j in (-.16,.16))
        b.bar((x,y,h-.131),(x,y,-.217),.389,.367,3,bevel=.062)
        b.bar((x,y,-.241),(x,y,-.119),.402,.38,3,bevel=.046,tone=1.09)
    b.label = 'лаги и пол'
    for y in ys:
        b.along(-2.409,2.409,y,-.075,.209,.154)
    for x in [*xs,-1.59,0,1.59]:
        b.across(x,-1.837,1.837,-.098,.159,.124)
    for i in range(24):
        b.across(-2.16+(i+.5)*.18,-1.674,1.674,-.026,.19,.052,1,bevel=.004)
    for x in (-1.087,1.087):
        b.across(x,-1.697,1.697,-.062,2.194,.036,1,bevel=.004,tone=.49)
    # Две низкие каменные ступени. Тыльная часть верхней опирается на цоколь.
    b.label = 'ступени'
    b.along(-.857,.857,-2.235,-.251,.41,.154,3,bevel=.03)
    for i in range(3):
        x = (i-1)*.605
        b.bar((x,-2.262,ground(x,-2.262)-.105),(x,-2.262,-.156),.665,.426,3,bevel=.049)
    for i in (-1,1):
        x = i*.447
        b.bar((x,-1.959,ground(x,-1.959)-.079),(x,-1.959,-.035),.974,.404,3,bevel=.051)
    b.along(-.871,.871,-1.825,-.022,.214,.075,7,bevel=.009)

def walls(b):
    b.label = 'стойки'
    for x,y in feet:
        if y or abs(x)>2:
            b.bar((x,y,-.063),(x,y,2.204),.2,.198)
    for y in (-1.735,1.735):
        b.along(-2.523,2.523,y,2.14,.206,.18)
    for x in (-2.27,-.94,.94,2.27):
        b.across(x,-1.925,1.925,2.16,.167,.172)
    b.along(-.873,.873,-1.753,2.04,.132,.122)
    # Защитная обшивка, подкосы и узкие продухи под выносом кровли.
    b.label = 'фасад'
    for sign in (-1,1):
        for j in range(9):
            b.along(sign*1.005,sign*2.236,-1.709,.098+j*.184,.059,.185,1,bevel=.005)
        b.along(sign*.99,sign*2.23,-1.747,1.664,.153,.104)
        for j in range(6):
            x = sign*(1.134+.184*j)
            b.bar((x,-1.719,1.683),(x,-1.719,2.088),.076,.042,1,bevel=.004)
        b.bar((sign*2.206,-1.775,.139),(sign*.978,-1.775,1.646),.136,.129,0,Y)
        b.along(sign*.979,sign*2.229,-1.768,.081,.152,.162)
        for x,z in ((2.27,.089),(2.27,2.142),(.94,2.142),(.94,1.665),(2.134,.221),(1.065,1.532)):
            b.peg((sign*x,-1.828,z),-Y)
    b.label = 'боковые стены'
    for sign in (-1,1):
        for y in (-.862,.862):
            for j in range(11):
                b.across(sign*2.239,y-.817,y+.817,.095+j*.184,.061,.186,1,bevel=.005)
            b.bar((sign*2.31,y+math.copysign(.787,y),.109),
                  (sign*2.31,y-math.copysign(.798,y),2.1),.124,.143,0,X)
            b.across(sign*2.294,y-.82,y+.82,.067,.142,.139)
        for y in (-1.735,0,1.735):
            for z in (.115,2.113):
                b.peg((sign*2.363,y,z),sign*X)
    b.label = 'тыл'
    for x1,x2 in zip(xs,xs[1:]):
        for j in range(11):
            b.along(x1+.04,x2-.04,1.754,.095+j*.184,.064,.186,1,bevel=.005)
        b.bar((x1+.06,1.678,.073),(x2-.04,1.678,2.115),.116,.132,0,Y)


def roof(b):
    slope = 1.52/1.84
    def at(x,y,h=0):
        return V((x,y,3.75-abs(y)*slope+h))
    b.label = 'фронтоны'
    for side in (-1,1):
        for j in range(-9,10):
            y = j*.173
            limit = 3.73-abs(y)*slope
            if abs(j)<=1:
                b.bar((side*2.293,y,2.184),(side*2.293,y,2.53),.172,.054,1,Y,.004)
                bottom = 3.133
            else:
                bottom = 2.184
            b.bar((side*2.293,y,bottom),(side*2.293,y,limit),.172,.054,1,Y,.004)
        for t in (-1,1):
            b.bar((side*2.315,t*.263,2.455),(side*2.315,t*.263,3.207),.07,.116,0,Y,.006)
            b.bar(at(side*2.255,0,-.074),at(side*2.255,t*1.754,-.074),.136,.122)
        for h in (2.51,3.15):
            b.across(side*2.326,-.333,.333,h,.144,.082)
        for h in np.arange(2.592,3.14,.11):
            b.bar((side*2.314,-.247,h),(side*2.314,.247,h),.117,.032,1,V((side,0,-.57)),.004)
    b.label = 'стропила'
    b.along(-2.836,2.836,0,3.698,.131,.17)
    for sign in (-1,1):
        # Над входом вынос меньше, чтобы створки проходили под карнизом.
        reach = .893 if sign<0 else 1.
        for x in np.linspace(-2.661,2.661,11):
            b.bar(at(x,0),at(x,sign*2.23*reach),.109,.147)
        b.label = 'настил'
        for j in range(14):
            y = sign*(j+.5)*2.324*reach/14
            b.bar(at(-2.714,y,.085),at(2.714,y,.085),.217*reach,.043,1,V((0,1,-sign*slope)),.004)
        b.label = 'дранка'
        for row in range(10):
            edges = [-2.734]+[-2.734+(j+.5*(row%2))*5.468/28+b.r(-.027,.027)
                               for j in range(1-row%2,28)]+[2.734]
            for a,c in zip(edges,edges[1:]):
                x = (a+c)/2
                head = max(.004,row*.232*reach-.07)
                tip = (row+1)*.232*reach+b.r(-.013,.014)
                b.bar(at(x,sign*head,.113),at(x,sign*tip,b.r(.163,.178)),c-a-.002,
                      .031,2,X,0,b.r(.69,1.22))
        b.label = 'ветровые доски'
        for t in (-1,1):
            x = t*2.751
            b.bar(at(x,0,.065),at(x,sign*2.369*reach,.065),.079,.238)
            for y in (.16,1.07,2.24):
                b.peg(at(x+t*.038,sign*y*reach,.058),t*X)
        b.along(-2.788,2.788,sign*2.258*reach,3.75-2.258*reach*slope,.103,.15)
        b.bar(at(-2.85,sign*.057,.195),at(2.85,sign*.057,.195),.238,.066,0,
              V((0,1,-sign*slope)))

def racks(b):
    # Полки, запасные плахи и настенные колышки. Середина остаётся для прохода.
    b.label = 'полки'
    for x in (-1.9,-.35):
        for y in (1.102,1.563):
            b.bar((x,y,-.021),(x,y,1.692),.086,.092,0,bevel=.013)
        for z in (.274,.863,1.53):
            b.across(x,1.054,1.66,z,.073,.085)
    for z in (.274,.863,1.53):
        for y in (1.178,1.353,1.528):
            b.along(-2.02,-.209,y,z+.055,.171,.042,1,bevel=.004)
    for i in range(4):
        for j in range(2):
            b.along(-1.831+b.r(0,.15),-.466-b.r(0,.25),1.236+.169*j,.362+.055*i,.155,.066,7,bevel=.004)
    for i in range(6):
        x = .55+.232*i
        b.bar((x,1.233,-.022),(x,1.706,b.r(1.34,1.993)),.196,.057,1,bevel=.005)
    for sign in (-1,1):
        b.across(2.171*sign,-1.62,1.62,1.43,.101,.144)
        for j in (-1.25,-.85,-.45,.45,.85,1.25):
            b.bar((sign*2.18,j,1.436),(sign*1.957,j,1.494),.044,.044,4,Y)

def pins(b):
    b.label = 'подпятники петель'
    for side,_ in sides:
        for h in hinges:
            x = side*hinge_x
            b.metal((side*.925,-1.821,h-.067),(side*.925,hinge_y,h-.067),.022,flat=.026)
            b.metal((side*.931,hinge_y,h-.067),(x,hinge_y,h-.067),.016,flat=.018)
            b.metal((x,hinge_y,h-.081),(x,hinge_y,h+.071),.009)
            b.metal((x,hinge_y,h+.048),(x,hinge_y,h+.067),.018)

def leaf(b,side):
    # Начало именно на оси штыря. Наружное открывание от 0 до 94 градусов.
    t = -side
    b.label = 'полотно'
    ends = (.023,.172,.349,.509,.679,.834)
    for u,v in zip(ends,ends[1:]):
        x = t*(u+v)/2
        b.bar((x,.054,b.r(.034,.047)),(x,.054,b.r(1.945,1.959)),v-u-.002,.061,7,bevel=.005)
    for z in hinges:
        b.along(t*.045,t*.796,.100,z,.055,.139,0,bevel=.007)
    b.bar((t*.092,.105,.384),(t*.75,.105,1.627),.063,.107,0,Y,.006)
    b.label = 'петли'
    for z in hinges:
        for i in range(12):
            def ring(a):
                return V((.016*math.cos(a),.016*math.sin(a),z))
            a = i*math.tau/12
            b.metal(ring(a-.065),ring(a+math.tau/12+.065),.042,flat=.004)
        b.metal((t*.013,.017,z),(t*.468,.017,z),.026,flat=.012)
        b.metal((t*.428,.017,z-.035),(t*.521,.017,z+.004),.012,Y,.013)
        b.metal((t*.428,.017,z+.035),(t*.521,.017,z-.004),.012,Y,.013)
        for d in (.066,.235,.401):
            b.metal((t*d,.012,z),(t*d,-.006,z),.013)
    # Накладки с тёмными кольцами.
    b.label = 'кольцо'
    x = t*.743
    b.metal((x,.019,.93),(x,.019,1.085),.034,X,.012)
    b.metal((x,.018,1.035),(x,-.029,1.035),.015)
    for z in (.951,1.068):
        b.metal((x,.012,z),(x,-.002,z),.009)
    for i in range(16):
        def at(a):
            return V((x+.056*math.cos(a),-.021,.982+.056*math.sin(a)))
        a = i*math.tau/16
        b.metal(at(a-.04),at(a+math.tau/16+.04),.008,Y)

def pose(degrees):
    for side,key in sides:
        old.obs[key].rotation_euler.z = math.radians(side*degrees)
    bpy.context.view_layer.update()

def build():
    mats = palette()
    assert root.data.users==1 and not root.library
    b = Frame(11711)
    for part in (foundation,walls,roof,racks,pins):
        part(b)
    b.finish(root,mats)
    for side,key in sides:
        ob = bpy.data.objects.new('M11.Створка · '+('левая' if side<0 else 'правая'),bpy.data.meshes.new(key))
        root.users_collection[0].objects.link(ob)
        ob.parent = root
        ob.location = (side*hinge_x,hinge_y,0)
        ob['pcg_id'],ob['pcg_kind'],ob['owner'] = key,'part','utility_shed'
        ob['pivot'],ob['role'],ob['motion'] = 'hinge','door_leaf','rotate_z'
        ob['animated'] = True
        old.obs[key] = ob
        model = Frame(12110+side)
        leaf(model,side)
        model.finish(ob,mats)
        ob.lock_location = ob.lock_scale = (True,True,True)
        ob.lock_rotation = (True,True,False)
        limit = ob.constraints.new('LIMIT_ROTATION')
        limit.name = 'Открывание наружу · 94°'
        limit.owner_space = 'LOCAL'
        limit.use_transform_limit = limit.use_limit_z = True
        limit.min_z,limit.max_z = sorted((0,math.radians(side*94)))
    pose(0)




def baseline():
    digest = hashlib.sha256()
    count = n = 0
    for ob in sorted([*old.obs.values(),soil,bits],key=lambda o:o.name):
        if ob.type!='MESH' or ob==root or ob.get('pcg_id') in dict(sides).values():
            continue
        count += 1
        m = ob.data
        n += len(m.vertices)
        digest.update(np.asarray(ob.matrix_world,'f').tobytes())
        for data in (read(m.vertices,'co',3),read(m.loops,'vertex_index',1,'i'),
                     read(m.polygons,'loop_start',1,'i'),read(m.polygons,'material_index',1,'i')):
            digest.update(data.tobytes())
        for layer in m.uv_layers:
            digest.update(read(layer.uv,'vector',2).tobytes())
        digest.update(str([a.name for a in m.materials]).encode())
        if ob==soil:
            for field in ('press','tone','rut','ridge','edge_m'):
                digest.update(read(m.attributes[field].data,'value',1).tobytes())
    sun = s.objects['M01.sun']
    light = [sun.data.energy,sun.data.angle,list(sun.data.color),list(map(list,sun.matrix_world)),
             s.world.node_tree.nodes['Background'].inputs['Strength'].default_value,
             s.view_settings.exposure,s.view_settings.look,s.view_settings.view_transform]
    print('FIXED',count,n,digest.hexdigest(),flush=True)
    return dict(meshes=digest.hexdigest(),light=light,libs=sorted(i.filepath for i in bpy.data.libraries))

def contacts(ob):
    # Связные части сначала по рёбрам, затем по пересечениям поверхностей.
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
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
                v.index = len(groups)
                todo.extend(e.other_vert(v) for e in v.link_edges)
        groups.append(np.mean([v.co[:] for v in verts],axis=0))
    labels = [f.verts[0].index for f in bm.faces]
    bm.free()
    graph = [set() for _ in groups]
    tree = old.bvh(old.geometry(ob),M.Identity(4))
    for i,j in tree.overlap(tree):
        a,b = labels[i],labels[j]
        if a!=b:
            graph[a].add(b)
            graph[b].add(a)
    pending = set(range(len(groups)))
    sets = []
    while pending:
        todo = [next(iter(pending))]
        component = []
        while todo:
            i = todo.pop()
            if i in pending:
                pending.remove(i)
                component.append(i)
                todo.extend(graph[i])
        sets.append(component)
    sets.sort(key=len,reverse=True)
    print('CONTACT',ob.name,len(groups),len(sets),[(len(g),g[0],groups[g[0]].round(3).tolist())
          for g in sets[1:12]],flush=True)
    return len(sets)

def swing():
    geo = {key:old.geometry(old.obs[key]) for _,key in sides}
    frame = old.bvh(old.geometry(root),M.Identity(4))
    collisions = {}
    margin = [10.,10.]
    opening = []
    for degree in np.linspace(0,94,189):
        halves = []
        for i,(side,key) in enumerate(sides):
            mat = M.Translation(old.obs[key].location) @ M.Rotation(math.radians(degree*side),4,'Z')
            pts = [mat@p for p in geo[key][0]]
            leaf_tree = BVHTree.FromPolygons(pts,geo[key][1])
            overlaps = frame.overlap(leaf_tree)
            if overlaps:
                a,b = overlaps[0]
                f = root.data.polygons[a]
                collisions.setdefault(key,[]).append((float(degree),a,b,list(f.center),f.material_index))
            halves.append(min(side*p.x for p in pts))
            margin[i] = min(margin[i],halves[-1])
        opening.append(sum(halves))
    print('ROTATE',[(k,len(v),v[0],v[-1]) for k,v in collisions.items()],
          'SPLIT',margin,'CLOSED/90/94',opening[0],opening[180],opening[-1],flush=True)
    for side,key in sides:
        ob = old.obs[key]
        other = old.obs[dict(sides)[-side]]
        unchanged = other.matrix_world.copy()
        ob.rotation_euler.z = math.radians(side*94)
        bpy.context.view_layer.update()
        assert other.matrix_world==unchanged
        expected = root.matrix_world @ M.Translation(ob.location) @ M.Rotation(math.radians(side*94),4,'Z')
        assert max(math.dist(expected@p,ob.matrix_world@p) for p in geo[key][0])<.0002
        pose(0)
    return not collisions and min(margin)>0 and opening[-1]>1.25

def neighbors():
    tree = old.bvh(old.geometry(root),M.Identity(4))
    for key in ('miller_home','cart_shelter','grain_store','garden_west','garden_divider'):
        ob = old.obs[key]
        other = old.bvh(old.geometry(ob),root.matrix_world.inverted()@ob.matrix_world)
        print('NEIGHBOR',key,len(tree.overlap(other)))
        assert not tree.overlap(other)
    heights = []
    for x,y in feet:
        z = min(v.co.z for v in root.data.vertices if abs(v.co.x-x)<.241 and abs(v.co.y-y)<.241)
        heights.append(ground(x,y)-z)
    print('DEPTH',len(heights),min(heights),max(heights))
    assert min(heights)>.1
    # Коридор до полок, 1,25 м по ширине пути. Снизу ступени и чистый пол.
    floor,clear = [],[]
    for y in np.linspace(-2.41,.94,68):
        row = []
        for x in np.linspace(-.625,.625,21):
            p = V((x,y,.45))
            lower = tree.ray_cast(p,-Z)[0]
            upper = tree.ray_cast(p,Z)[0]
            assert lower is not None,(x,y)
            row.append(lower.z)
            if upper is not None:
                clear.append(upper.z-lower.z)
        floor.append(row)
    print('HEADROOM',len(clear),min(clear),'STEP',np.abs(np.diff(floor,axis=0)).max(),flush=True)
    assert min(clear)>1.94

def validate():
    info = {}
    clear = swing()
    for ob in [root]+[old.obs[k] for _,k in sides]:
        components = contacts(ob)
        row = mesh_report(ob)
        print('REPORT',ob.name,row,flush=True)
        uv = row['uv']['ShedUV']
        assert not any(uv[k] for k in ('negative','collapsed','outside','invalid'))
        if row['reversed_corners']:
            m = ob.data
            for tri in m.loop_triangles:
                if any(tri.normal.dot(m.corner_normals[i].vector)<0 for i in tri.loops):
                    print('REVERSED',tri.polygon_index,tri.material_index,[list(m.vertices[i].co) for i in tri.vertices])
        assert not any(row[k] for k in ('tiny','bad_normals','boundary',
                     'multi','loose_vertices','loose_edges','winding','invalid_material'))
        info[ob['pcg_id']] = dict(row,components=components)
    neighbors()
    assert clear and all(row['components']==1 and not row['reversed_corners'] for row in info.values())
    (out/(mode+'.json')).write_text(json.dumps(info,ensure_ascii=False,indent=2),'utf8')
    if mode=='verify':
        assert sha(out/'save.json')==sha(out/'verify.json')
        record,items = export()
        audit(record,items)
        for key in doc:
            if key not in ('modules','parts'):
                assert doc[key]==record[key],key
        assert [p for p in record['parts'] if p['id'] not in dict(sides).values()]==doc['parts']
        assert len(record['parts'])==len(doc['parts'])+2
        assert len(record['modules'])==len(doc['modules'])
        for a,b in zip(record['modules'],doc['modules']):
            if a['id']=='utility_shed':
                print('BOUNDS',a['bounds_local_m'])
                a = dict(a,bounds_local_m=b['bounds_local_m'])
            assert a==b
        assert all(o.data.uv_layers for o in items.values() if o.type=='MESH')
        (out/ref.name).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n','utf8')
    print('SHED OK',flush=True)

if mode in ('try','save','check'):
    initial = baseline()
    build()
    assert baseline()==initial
if mode in ('check','save','verify'):
    if mode=='verify':
        assert baseline()==json.loads((out/'fixed.json').read_text('utf8'))
    validate()
if mode=='save':
    (out/'fixed.json').write_text(json.dumps(initial,ensure_ascii=False,indent=2),'utf8')
    s.render.filepath = '//Mill-v11/'
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False)=={'FINISHED'}
if mode in ('try','final'):
    pictures()
