"""Проверка фактуры на навесе. Контрольные кадры снимаются в отдельном процессе."""
import hashlib
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector as V

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).parent))
import shelter08 as old
from mill_site import s, path, out, setup, camera, render
from gate_uv import pack

mode = sys.argv[-1]
if __name__ != '__main__' and path.name == 'Bedzin mill v11.blend':
    assert out == path.parent/'Mill-v11'
    mode = 'import'
else:
    source = path.with_name('Bedzin mill v08.blend')
    ref = path.parent/'Mill-v08'/'bedzin_mill.json'
    assert path.name == 'Bedzin mill v09.blend' and out == path.parent/'Mill-v09'
    assert not path.is_symlink() and not out.is_symlink() and not path.samefile(source)
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(source) == 'a6cebf91ab2a6bfb7d1e65bad929bcf57bfadaf9596ad795d7bde44d741b6a83'
    assert sha(ref) == '983d05339b3354a5b379a01382013e838baa935bf5a2fcec344f06b48a571830'
    if mode in ('before','try','save','light','check'):
        assert sha(path)==sha(source)

views = [
    ('shelter',(-5.96,-9.2,3.54),(0,0,1.93),35),
    ('joint',(-1.26,-3.39,1.54),(-.04,-1.84,2.1),54),
    ('tiles',(5.34,-5.24,5.87),(1.85,-1.45,3.33),55),
    ('foot',(-2.31,-3.36,.74),(-3.11,-1.84,.44),49),
    ('entry',(-11.4,-5.72,2.08),(0,.1,1.85),39),
]


def lighting():
    sun = s.objects['M01.sun'].data
    assert not sun.library
    sun.energy = 2.48
    sun.angle = .179
    sun.color = (1,.949,.873)
    s.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 1.21
    s.view_settings.exposure = 0


def shots(prefix,short=False):
    setup()
    s.cycles.max_bounces = 5
    s.cycles.adaptive_threshold = .031
    for group in s.collection.children:
        if not group.name.startswith(('M01','M03')):
            group.hide_render = True
    for name in ('valley_land','valley_roads','valley_brook'):
        s.collection.objects.link(s.objects[name])
    for name,eye,target,lens in views[:3 if short else 5]:
        camera('M01.study_'+name,old.base@V(eye),old.base@V(target),lens)
        render('study_'+name,prefix+'-',1536,960,36)


if mode=='before':
    s.view_settings.exposure = .33
    shots(mode)


def wood_data():
    # Периодическое поле 1,536 × 3,072 м. Каналы отражения, высоты и шероховатости.
    w,h = 1536,3072
    rng = np.random.default_rng(90719)
    y,x = np.ogrid[:h,:w]
    x,y = x.astype('f'),y.astype('f')
    def sample(field,u,v):
        j,i = field.shape
        u,v = u*(i/w),v*(j/h)
        a,b = np.floor(u).astype('i'),np.floor(v).astype('i')
        u,v = u-a.astype('f'),v-b.astype('f')
        u,v = u*u*(3-2*u),v*v*(3-2*v)
        def row(r):
            return field[r%j,a%i]*(1-u)+field[r%j,(a+1)%i]*u
        return row(b)*(1-v)+row(b+1)*v
    def noise(u,v,nx,ny):
        return sample(rng.standard_normal((ny,nx),dtype='f'),u,v)
    bend = noise(x,y,12,6)*6 + noise(x,y,34,11)*1.8
    whorl = np.zeros_like(bend)
    for _ in range(38):
        cx,cy = rng.integers(118,w-118),rng.integers(176,h-176)
        patch = np.s_[cy-175:cy+175,cx-116:cx+116]
        dy,dx = np.ogrid[-175:175,-116:116]
        r = rng.uniform(5,16)
        a = (dx+dy*rng.uniform(-.17,.17))/r
        b = dy/(r*rng.uniform(1.3,2.4))
        dist = np.hypot(a,b)
        bend[patch] -= a*r*1.6*np.exp(-dist*.71)
        whorl[patch] += np.clip(1-dist*.92,0,1)*.52+np.sin(16*dist)*.125*np.exp(-dist*.58)
    u = x+bend+noise(x,y,116,44)*.55
    broad = noise(u,y,16,6)
    grain = noise(u,y,168,12)
    streaks = noise(u,y,450,42)
    fibers = noise(u,y,1100,150)
    pores = noise(u,y,1490,650)
    checks = np.zeros_like(bend)
    for _ in range(159):
        cx,cy = rng.integers(0,w),rng.integers(0,h)
        length = rng.integers(38,420)
        line = np.arange(-length,length)
        center = cx+np.cumsum(rng.normal(0,.24,len(line)))+line*rng.uniform(-.025,.025)
        width = rng.uniform(.72,2.6)*(1-abs(line)/length)**.56
        for offset in range(-4,5):
            ix = np.floor(center)+offset
            weight = np.clip(width+.4-abs(ix-center),0,1)
            idx = (cy+line)%h,ix.astype(int)%w
            checks[idx] = np.maximum(checks[idx],weight)
    fissure = sample(checks,x+bend*.65,y)
    bands = np.maximum(.0,np.cos(.81*u+grain*.69))**6
    pores = np.minimum(pores,1.3)
    relief = .5+.043*grain+.047*streaks+.041*fibers+.025*pores-.091*bands-.42*fissure-.36*whorl
    value = (.532+.074*broad+.047*grain+.052*streaks+.042*fibers+
             .028*pores-.092*bands-.465*fissure-.90*whorl)
    rough = .77-.05*broad+.049*grain+.035*fibers+.10*fissure
    pixels = np.stack((value,relief,rough,np.ones_like(value)),axis=-1).astype('f')
    im = bpy.data.images.new('M09.Oak · тон высота шероховатость',width=w,height=h,alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.clip(pixels,0,1).ravel())
    im.update()
    im.pack()
    return im


def surface(name,colors,im=None,stone=False):
    m = bpy.data.materials.new('M09.'+name)
    m.diffuse_color = (*colors[2],1)
    if not m.node_tree:
        m.use_nodes = True
    nodes = m.node_tree.nodes
    nodes.clear()
    link = m.node_tree.links.new
    def node(t,x,y):
        n = nodes.new('ShaderNode'+t)
        n.location = x,y
        return n
    def attr(name,x,y):
        n = node('Attribute',x,y)
        n.attribute_name = name
        return n
    def calc(op,a,b,x,y):
        n = node('Math',x,y)
        n.operation = op
        link(a,n.inputs[0])
        if isinstance(b,float):
            n.inputs[1].default_value = b
        else:
            link(b,n.inputs[1])
        return n.outputs[0]
    def noise(vec,scale,detail,x,y):
        n = node('TexNoise',x,y)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = .68
        link(vec,n.inputs[0])
        return n.outputs[0]
    if im:
        tex = node('TexImage',-1150,80)
        tex.image = im
        link(attr('sawn',-1370,30).outputs['Vector'],tex.inputs[0])
        rgb = node('SeparateXYZ',-855,20)
        link(tex.outputs[0],rgb.inputs[0])
        val,height,rough = rgb.outputs[:3]
    else:
        pos = node('TexCoord',-1500,240).outputs['Object']
        strata = noise(pos,7.,6.,-1270,400)
        fine = noise(pos,103.,4.,-1270,-40)
        val = calc('ADD',calc('MULTIPLY',fine,.38,-1050,50),
                   calc('MULTIPLY',strata,.62,-1050,380),-845,120)
        height = calc('ADD',fine,strata,-840,-120)
        rough = calc('ADD',strata,.34,-845,-360)
    ramp = node('ValToRGB',-565,300)
    steps = ramp.color_ramp.elements
    steps.remove(steps[1])
    for i,(p,c) in enumerate(zip((.08,.32,.52,.73,.92),colors)):
        e = steps.new(p) if i else steps[0]
        e.position = p
        e.color = (*c,1)
    link(val,ramp.inputs[0])
    bump = node('Bump',-280,-190)
    bump.inputs['Strength'].default_value = .77 if stone else .64
    bump.inputs['Distance'].default_value = .018 if stone else .008
    link(height,bump.inputs['Height'])
    tint = node('MixRGB',-196,320)
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1
    color = ramp.outputs[0]
    if name in ('Дранка','Песчаник'):
        # Неравномерное выветривание на плоскости крыши и на камне.
        pos = node('TexCoord',-1500,1000).outputs['Object']
        cloud = noise(pos,1.43 if im else 9.,7.,-1220,1060)
        patches = node('MapRange',-960,1020)
        link(cloud,patches.inputs[0])
        for i,k in enumerate((.47,.685,0.,.78),1):
            patches.inputs[i].default_value = k
        lichen = node('MixRGB',-448,725)
        lichen.blend_type = 'MULTIPLY'
        link(patches.outputs[0],lichen.inputs[0])
        link(color,lichen.inputs[1])
        lichen.inputs[2].default_value = (.453,.56,.345,1)
        color = lichen.outputs[0]
    link(color,tint.inputs[1])
    link(attr('patina',-515,62).outputs['Fac'],tint.inputs[2])
    bs = node('BsdfPrincipled',90,250)
    link(tint.outputs[0],bs.inputs['Base Color'])
    link(rough,bs.inputs['Roughness'])
    link(bump.outputs[0],bs.inputs['Normal'])
    link(bs.outputs[0],node('OutputMaterial',415,250).inputs[0])
    return m


def palette():
    wood = wood_data()
    oak = [(.012,.008,.004),(.077,.048,.029),(.154,.116,.079),(.264,.231,.179),(.39,.362,.31)]
    plank = [(.016,.01,.006),(.086,.059,.038),(.186,.148,.108),(.298,.261,.213),(.42,.38,.31)]
    shake = [(.012,.01,.008),(.057,.048,.036),(.121,.112,.094),(.213,.208,.185),(.317,.313,.283)]
    rock = [(.018,.015,.013),(.072,.063,.049),(.177,.159,.131),(.308,.288,.253),(.436,.407,.367)]
    ends = bpy.data.materials['M07.Спил'].copy()
    ends.name = 'M09.Торцы'
    for n in ends.node_tree.nodes:
        if n.type=='VALTORGB':
            for e,c in zip(n.color_ramp.elements,[(.114,.080,.052),(.258,.191,.132)]):
                e.color = (*c,1)
        elif n.type=='TEX_WAVE':
            n.inputs['Distortion'].default_value = 5.3
    return [surface('Дуб',oak,wood),surface('Тёс',plank,wood),surface('Дранка',shake,wood),
            surface('Песчаник',rock,stone=True),surface('Нагели',plank,wood),
            ends]


class Hewn(old.Joinery):
    def __init__(self):
        super().__init__()
        self.sawn = []
        self.r = random.Random(901).uniform

    def bar(self,p,q,width,depth,slot=0,axis=old.X,bevel=.012,tone=None):
        # Сохранить последовательность генератора v08 для шага досок и рисунка рядов.
        seed = old.U(0,100)
        tint = tone if tone is not None else old.U(.81,1.11)
        if slot==3:
            for _ in range(32):
                old.U(0,1)
        p,q = V(p),V(q)
        d = (q-p).normalized()
        u = (axis-axis.dot(d)*d).normalized()
        v = d.cross(u)
        a,b = width/2,depth/2
        h = (p-q).length
        r = self.r
        offset = r(0,1)
        e = min(bevel*r(.55,1.35),.47*a,.47*b)
        if slot==4:
            profile = [(a*math.cos(j*math.pi/4),b*math.sin(j*math.pi/4)) for j in range(8)]
            levels = (0,.86,1)
        elif slot==2:
            profile = [(-a,-b),(a,-b),(a,b),(-a,b)]
            levels = (0,.68,1)
        else:
            profile = [(-a+e,-b),(a-e,-b),(a,-b+e),(a,b-e),
                       (a-e,b),(-a+e,b),(-a,b-e),(-a,-b+e)]
            if slot==3:
                levels = (0,.15,.49,.83,1)
            else:
                levels = np.linspace(0,1,max(4,math.ceil(h/(.139 if slot==0 else .245))+1)).tolist()
        n = len(profile)
        k = len(self.v)
        bend = (u*r(-1,1)+v*r(-1,1))*min(h*.0036,.012)
        twist = r(-.049,.049)
        slope = r(-.011,.011)
        rag = r(-.016,.016)
        if slot==2:
            tint *= r(.705,1.03)
        for i,t in enumerate(levels):
            center = p.lerp(q,t)
            end = i==0 or i==len(levels)-1
            wav = math.sin(math.pi*t)
            if slot in (0,1):
                center += bend*wav*(.25 if slot==1 and h>6 else 1)
            for j,(x,y) in enumerate(profile):
                along = t*h
                light = tint
                if slot==2:
                    # Неровная кромка, перекос и выгиб конца дранки.
                    center_shift = -.014*(1-t)**2
                    along += t*t*(rag+slope*x/a)
                    y += t*(twist*x+r(-.0012,.0012))
                    x *= 1-r(0,.039)*t
                    light *= (.70+.36*t)
                elif slot==3:
                    amp = .087 if end else .041
                    scale = (.905 if end else 1)*r(1-amp,1+amp)
                    x *= scale
                    y *= scale
                    if not end:
                        along += r(-.055,.055)*h
                    light *= r(.76,1.16)*(.58+.42*t)
                elif slot==4:
                    if t==1:
                        x *= .805
                        y *= .805
                        along += r(-.0018,.0018)
                else:
                    # Разная ширина фаски по длине бруса, редкие выбоины у рёбер.
                    f = r(-.0038,.0038) if slot==0 else r(-.0016,.0016)
                    if not end and r(0,1)<.077:
                        f -= min(e*.78,.007)
                    if j in (0,1,4,5):
                        x += math.copysign(1,x)*f
                    else:
                        y += math.copysign(1,y)*f
                    x,y = x-y*twist*wav,y+x*twist*wav
                    if not end:
                        along += r(-.025,.025)
                    if d.z>.97:
                        light *= .48+.52*min(1,t*h/.535)
                    light *= r(.90,1.085)
                self.v.append(center+(along-t*h)*d+x*u+y*v+(old.Z*center_shift if slot==2 else V()))
                self.wood.append((x+.017,y-.021,seed+along))
                self.wear.append(light)
        distances = [0.]
        for j in range(n):
            distances.append(distances[-1]+math.dist(profile[j],profile[(j+1)%n]))
        side = {}
        for i in range(len(levels)-1):
            for j in range(n):
                left = k+i*n+j
                right = k+i*n+(j+1)%n
                ids = [left,right,right+n,left+n]
                xy = [(distances[col],levels[row]*h) for col,row in
                      [(j,i),(j+1,i),(j+1,i+1),(j,i+1)]]
                self.face(ids,slot,xy,side)
                self.sawn.extend((offset+x/1.536,seed%1+y/3.072,0) for x,y in xy)
        self.island(side)
        for start,sign in [(k,-1),(k+(len(levels)-1)*n,1)]:
            cap = {}
            ids = list(range(start,start+n))[::sign]
            self.face(ids,5 if slot in (0,1,4) else slot,
                      [(self.wood[j][0]*sign,self.wood[j][1]) for j in ids],cap)
            self.sawn.extend((offset+self.wood[j][0]/1.536,seed%1+self.wood[j][1]/3.072,0) for j in ids)
            self.island(cap)

    def finish(self):
        m = bpy.data.meshes.new('M09.Навес · тёсаный дуб')
        m.from_pydata(self.v,[],self.f)
        mats = palette()
        for mat in mats:
            m.materials.append(mat)
        m.polygons.foreach_set('material_index',np.array(self.slots,np.int32))
        for name,kind,domain,field,values in [('wood_m','FLOAT_VECTOR','POINT','vector',self.wood),
                ('patina','FLOAT','POINT','value',self.wear),('sawn','FLOAT_VECTOR','CORNER','vector',self.sawn)]:
            attr = m.attributes.new(name,kind,domain)
            attr.data.foreach_set(field,np.array(values,np.float32).ravel())
        m.update()
        pack(m,self.charts,.036,'ShelterUV',max_width=24)
        assert old.shed.data.users==1 and not old.shed.library
        old.shed.data = m
        bpy.context.view_layer.update()


if mode in ('try','save','light','check'):
    model = Hewn()
    old.frame(model)
    old.covering(model)
    model.finish()
if mode=='check':
    old.validate('trial',ref)
elif mode in ('try','same'):
    if mode=='same':
        assert any(i.name.startswith('M09.Oak') and i.packed_file for i in bpy.data.images)
        sun = s.objects['M01.sun'].data
        sun.energy,sun.angle,sun.color = 3.45,.12,(1,.792,.527)
        s.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 1.
    s.view_settings.exposure = .33
    shots(mode,mode=='try')
elif mode in ('save','light'):
    lighting()
    if mode=='light':
        shots(mode)
    else:
        old.validate(mode,ref)
elif mode in ('verify','final'):
    assert any(i.name.startswith('M09.Oak') and i.packed_file for i in bpy.data.images)
    assert abs(s.objects['M01.sun'].data.energy-2.48)<1e-5
    if mode=='verify':
        old.validate(mode,ref)
    else:
        shots(mode)
