"""Бендзин v10. Форма и разметка v09, рабочая поверхность двора в метрах."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector as V

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import shelter08 as old
from mill_site import s, path, out, setup, camera, render
from yard_export import local, export, audit
from gate_uv import read, mesh_report

mode = sys.argv[-1]
source = path.with_name('Bedzin mill v09.blend')
ref = path.parent/'Mill-v09'/'bedzin_mill.json'
assert path.name == 'Bedzin mill v10.blend' and out == path.parent/'Mill-v10'
assert not path.is_symlink() and not out.is_symlink() and not path.samefile(source)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source) == 'fbff9bee195a4d5bdb0acaa35fa173b206bfb3e442f55f476656da44c88ce657'
assert sha(ref) == '21e29f59a6a6f6cef871b43091552c880afb866fa3bf4a9329c012b95aaa0382'
assert sha(out/ref.name) == sha(ref)
if mode in ('before','try','save','check','seam'):
    assert sha(path) == sha(source)
doc = json.loads(ref.read_text('utf8'))
paths = {i['id']: np.array(i['points_m']) for k in ('paths','zones') for i in doc[k]}
soil = s.objects['M03.Следы и вытоптанная земля · проба']
assert not soil.library and soil.data.users == 1
assert np.allclose(np.array(local @ soil.matrix_world),np.eye(4),atol=.0001)

def pictures(prefix):
    setup()
    s.cycles.adaptive_threshold = .031
    for group in s.collection.children:
        if not group.name.startswith(('M01','M03')):
            group.hide_render = True
    for name in ('valley_land','valley_roads','valley_brook'):
        s.collection.objects.link(s.objects[name])
    def shot(name,eye,target,lens,ortho=0):
        camera('M01.study_'+name,eye,target,lens,ortho)
        render('study_'+name,prefix+'-',1536,960,36)
    if prefix=='motion':
        for k in range(5):
            name = 'edge'+str(k)
            camera('M01.'+name,(-17.4+k*.22,14.12,2.95),(-12.2,13.83,2.4),42)
            render(name,'motion-',960,600,24)
        return
    shot('gate',(-19.87,15.77,4.27),(-6.3,17.26,3.54),29)
    shot('rut',(-12.15,14.54,3.14),(-10.25,15.98,2.42),42)
    for name,eye,target,lens in [
            ('entry',(-11.4,-5.72,2.08),(0,.1,1.85),39),
            ('shelter',(-5.96,-9.2,3.54),(0,0,1.93),35),
            ('foot',(-2.31,-3.36,.74),(-3.11,-1.84,.44),49)]:
        shot(name,old.base@V(eye),old.base@V(target),lens)
    shot('plan',(-6.9,17.1,65),(-6.9,17.1,0),45,52)
    shot('turn',(12.4,22.95,9.3),(.8,15.12,2.15),32)
    shot('bank',(-23,9.1,6.6),(-26.1,13.7,2.7),33)

if mode == 'before':
    pictures(mode)


def smooth(a,b,t):
    q = np.clip((t-a)/(b-a),0,1)
    return q*q*(3-2*q)

def profile(path):
    # Дважды скруглить повороты, не сдвигая концы ветки.
    p = path[:,:2]
    for _ in range(2):
        mid = np.stack((.75*p[:-1]+.25*p[1:],.25*p[:-1]+.75*p[1:]),axis=1)
        p = np.vstack((p[0],mid.reshape(-1,2),p[-1]))
    tang = np.gradient(p,axis=0)
    n = np.stack((-tang[:,1],tang[:,0]),axis=1)/np.linalg.norm(tang,axis=1)[:,None]
    return p,n

def heights(x,y,name):
    ob = s.objects[name]
    mat = ob.matrix_world.inverted() @ soil.matrix_world
    def cast(x,y):
        ok,p,_,_ = ob.ray_cast(mat@V((x,y,35)),(0,0,-1))
        return p.z-mat.translation.z if ok else -100.
    return np.fromiter((cast(i,j) for i,j in zip(x,y)),float,count=len(x))

def surface():
    rng = np.random.default_rng(411071)
    step = .04
    xx = np.arange(-33,18,step)
    yy = np.arange(6,31,step)
    x,y = np.meshgrid(xx.astype('f'),yy.astype('f'))
    def dist(line,limit=3.0):
        best = np.full_like(x,limit**2)
        for (u,v),(r,t) in zip(line[:-1,:2],line[1:,:2]):
            a,b = xx.searchsorted([min(u,r)-limit,max(u,r)+limit])
            c,d = yy.searchsorted([min(v,t)-limit,max(v,t)+limit])
            i = np.s_[c:d,a:b]
            dx,dy = float(r-u),float(t-v)
            if dx*dx+dy*dy<1e-10:
                continue
            px,py = x[i]-float(u),y[i]-float(v)
            f = np.clip((px*dx+py*dy)/(dx*dx+dy*dy),0,1)
            np.minimum(best[i],(px-f*dx)**2+(py-f*dy)**2,out=best[i])
        return np.sqrt(best)
    def noise(size):
        u,v = (x+33)/size,(y-6)/size
        i,j = u.astype('i'),v.astype('i')
        data = rng.standard_normal((j.max()+2,i.max()+2),dtype='f')
        a,b = smooth(0,1,u-i),smooth(0,1,v-j)
        return ((1-b)*((1-a)*data[j,i]+a*data[j,i+1])+b*((1-a)*data[j+1,i]+a*data[j+1,i+1])).astype('f')
    big,mid,fine,grit = [noise(t) for t in (1.55,.47,.147,.059)]
    yard = paths['yard.clear'][:,:2]
    inside = np.zeros_like(x,bool)
    for (u,v),(r,t) in zip(yard,np.roll(yard,-1,axis=0)):
        if v!=t:
            inside ^= ((v>y)!=(t>y)) & (x<u+(r-u)*(y-v)/(t-v))
    rim = dist(np.vstack((yard,yard[0])))*np.where(inside,-1.,1.)
    drive = np.vstack([paths[k][:-1] for k in ('approach','drive','lane')]+[paths['lane'][-1]])
    loop = paths['cart.loop']
    line = np.vstack((drive,loop[1:],drive[::-1]))
    p,n = profile(line)
    lane = dist(p)
    walk = np.minimum.reduce([dist(q[:-1]) for k,q in paths.items() if k.startswith('walk.')])
    edge = np.minimum.reduce((rim-.18,lane-1.42,walk-.62))
    for cx,cy,sx,sy in [(6.2,11.74,3.54,2.1),(5.5,21.35,3.3,1.67),(12.12,16.9,1.47,2.4),
                        (-4.3,17.98,4.2,2.1),(-11.82,23.5,3.62,1.1)]:
        edge = np.minimum(edge,(np.hypot((x-cx)/sx,(y-cy)/sy)-1)*min(sx,sy))
    def band(p,n,weight):
        # След обоих колёс с пологой выемкой, валиком и затухающим соседним проходом.
        d = np.minimum.reduce([dist(p+s*.762*n,.8) for s in (-1,1)])
        d = np.maximum(0,d+.014*mid+.009*fine+.005*grit)
        width = np.clip(.084+.018*big+.014*mid,.059,.13)
        wear = np.clip(.84+.29*big+.18*mid+.11*fine,.09,1.)*weight
        channel = wear*(.66*np.exp(-(d/width)**2)+.34*np.exp(-(d/.183)**2))
        ridge = wear*np.exp(-((d-width*1.63)/.062)**2)
        ghost = np.minimum.reduce([dist(p+(s*.762+.22)*n,.61) for s in (-1,1)])
        drag = np.clip(.19+.18*mid+.12*big+.07*fine,0,.49)*weight
        return np.maximum(channel,drag*np.exp(-(ghost/.085)**2)),ridge
    wheel,lip = band(p,n,(1-smooth(-7,-1,x)*np.clip(.36+.24*big-.13*mid,.07,.87))*smooth(-28.5,-25,x))
    reverse = np.array([old.base@V((1.88-.35*(v+1.84),v,0)) for v in (-5.65,.12)])
    u,v = profile(reverse)
    near = dist(u)
    back,ridge = band(u,v,.86*smooth(15.9,17.65,y)*smooth(21.86,20.47,y))
    wheel,lip = np.maximum(wheel,back),np.maximum(lip,ridge)
    use = np.maximum.reduce((smooth(1.59,.66,lane),.68*smooth(.98,.19,walk),.62*smooth(1.37,.62,near)))
    press = np.clip(.22+.61*use+.09*big+.10*mid+.044*fine+.24*wheel-.2*edge.clip(0,1),0,1)
    # Более тёмная рыхлая земля под краями камней, у коновязи и ворот.
    feet = [old.base@V((u,v,0)) for u,v in old.posts]
    feet += [V((u,18.42,0)) for u in (-8.1,-6.15,-4.2)]
    feet += [V((-19,15.95+sign*2.47,0)) for sign in (-1,1)]
    foot = np.zeros_like(x)
    for pos in feet:
        d = np.hypot(x-pos.x,y-pos.y)
        foot = np.maximum(foot,np.exp(-(d/.405)**2))
    irregular = np.clip(.102*big+.107*mid+.057*fine+.027*grit,-.32,.32)
    border = edge+irregular
    # Внешний хвост полностью прозрачен до места пересечения с рельефом.
    active = edge<1.17
    cells = active[1:,1:] & active[1:,:-1] & active[:-1,1:] & active[:-1,:-1]
    mask = np.zeros_like(active)
    for i,j in ((0,0),(0,1),(1,1),(1,0)):
        mask[i:i+len(yy)-1,j:j+len(xx)-1] |= cells
    ids = np.full(x.shape,-1,'i')
    ids[mask] = np.arange(mask.sum())
    faces = np.stack([ids[i:i+len(yy)-1,j:j+len(xx)-1][cells] for i,j in
                      ((0,0),(0,1),(1,1),(1,0))],axis=1)
    X,Y = x[mask],y[mask]
    land = heights(X,Y,'valley_land')
    assert min(land)>-50
    road = np.full_like(land,-100.)
    west = X<-22
    road[west] = heights(X[west],Y[west],'valley_roads')
    grade = np.interp(X,drive[:,0],drive[:,2])
    bank = np.maximum(0,grade-land)*smooth(-21.75,-23.4,X)*smooth(1.02,-.26,edge[mask])
    bank *= smooth(-29.5,-27.5,X)
    # Расширить насыпь за вертикальную кромку дорожной сетки.
    apron = np.full(x.shape,-100.,'f')
    apron[mask] = road
    patch = apron[:,:xx.searchsorted(-21)]
    for _ in range(42):
        for di,dj in ((1,0),(0,1),(1,1),(1,-1)):
            dz = .39*step*math.hypot(di,dj)
            for sign in (-1,1):
                a,b = sign*di,sign*dj
                dest = patch[max(0,a):len(patch)+min(0,a),max(0,b):patch.shape[1]+min(0,b)]
                src = patch[max(0,-a):len(patch)-max(0,a),max(0,-b):patch.shape[1]-max(0,b)]
                np.maximum(dest,src-dz,out=dest)
    floor = np.maximum(land+bank,apron[mask])
    grain = (.0031*big+.0044*mid+.0046*fine+.0026*grit)*(1-.46*press)
    relief = np.clip(.031+grain-.024*wheel+.0075*lip+.007*foot,.008,.055)
    pad = smooth(-.48,.06,border[mask])
    z = floor+relief[mask]*(1-pad)+.0075*pad-.055*smooth(.81,1.05,edge[mask])
    z += .012*smooth(-25.5,-28,X)*smooth(.99,.74,edge[mask])
    # На высоком съезде грунт становится обочиной до перехода в траву.
    fade = np.minimum(border[mask],.54-9.2*np.maximum(bank,apron[mask]-np.maximum(land,road)))
    fade = np.maximum(fade,edge[mask]-.24)
    tone = np.clip(1+.093*big+.071*mid+.041*fine-.61*foot-.20*smooth(-.62,.28,border),.37,1.36)
    mesh = bpy.data.meshes.new('M10.Суглинок · двор и съезд')
    mesh.vertices.add(len(X))
    mesh.vertices.foreach_set('co',np.column_stack((X,Y,z)).astype('f').ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index',faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,4,dtype='i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    mesh.update(calc_edges=True)
    for key,field in [('edge_m',fade),('press',press[mask]),('rut',wheel[mask]),('tone',tone[mask]),('ridge',lip[mask])]:
        mesh.attributes.new(key,'FLOAT','POINT').data.foreach_set('value',field.astype('f'))
    uv = mesh.uv_layers.new(name='YardUV')
    uv.uv.foreach_set('vector',np.column_stack(((X+33)/51,(Y-6)/25))[faces.ravel()].ravel())
    mesh.materials.append(material())
    soil.data = mesh
    bpy.context.view_layer.update()
    print('EARTH',len(X),len(faces),flush=True)


    # Каменная крошка группами у кромки, на выбросе из колеи и у столбов.
    detail = Debris()
    weights = (.0019+.054*foot+.016*lip+.027*np.exp(-((border+.22)/.32)**2))
    for j,i in zip(*np.where((rng.random(x.shape)<weights)&(border<-.03)&(wheel<.51))):
        for k in range(rng.integers(2,7)):
            u,v = rng.normal((x[j,i],y[j,i]),.068)
            if border[round((v-6)/step),round((u+33)/step)]>-.16:
                continue
            hit,pt,_,_ = soil.ray_cast((u,v,12),(0,0,-1))
            if hit:
                size = .003+.016*rng.random()**2
                detail.stone(pt,size*(1+.57*foot[j,i]))
    # Травинки только за границей служебных полос и открытой площадки.
    safe = (rim>.52)&(lane>2.32)&(walk>1.17)&(x>-18)&(border>.42)&(border<.89)
    for zone in doc['zones']:
        if zone['role']!='no_vegetation':
            continue
        poly = paths[zone['id']][:,:2]
        interior = np.zeros_like(safe)
        for (u,v),(r,t) in zip(poly,np.roll(poly,-1,axis=0)):
            if v!=t:
                interior ^= ((v>y)!=(t>y)) & (x<u+(r-u)*(y-v)/(t-v))
        safe &= ~interior & (dist(np.vstack((poly,poly[0])),.5)>.38)
    for route in doc['paths']:
        if route.get('exclude_plants'):
            w = route['width_m']/2+.38
            safe &= dist(paths[route['id']],w+.1)>w
    for j,i in zip(*np.where(safe&(rng.random(x.shape)<.031)&(mid>-.26))):
        for k in range(rng.integers(2,6)):
            u,v = rng.normal((x[j,i],y[j,i]),.071)
            if math.hypot(u-x[j,i],v-y[j,i])>.21:
                continue
            h = heights([u],[v],'valley_land')[0]
            detail.tuft(V((u,v,h)))
    detail.finish()

class Debris:
    def __init__(self):
        import random
        self.rand = random.Random(1478)
        self.v,self.f,self.ids = [],[],[]

    def stone(self,p,r):
        rand = self.rand.uniform
        a = rand(0,6.28)
        start = len(self.v)
        count = self.rand.randint(4,6)
        k = self.rand.choice([0,0,1,1,1,2,3])
        self.v.append(p+V((0,0,-r*.76)))
        h = rand(.36,.67)
        squash = rand(.51,.91)
        ring = []
        for j in range(count):
            angle = a+math.tau*j/count+rand(-.21,.21)
            vec = V((math.cos(angle),math.sin(angle)*squash,0))*r*rand(.79,1.18)
            self.v.append(p+vec+old.Z*r*rand(-.16,.17))
            ring.append(p+vec*rand(.48,.75)+old.Z*r*h*rand(.79,1.04))
            u,v = start+1+j,start+1+(j+1)%count
            self.f.extend([(u,v,v+count,u+count),(start,v,u)])
            self.ids.extend((k,k))
        self.v.extend(ring)
        self.f.append(tuple(range(start+1+count,start+1+2*count)))
        self.ids.append(k)

    def tuft(self,p):
        rand = self.rand.uniform
        size = rand(.028,.102)
        for j in range(self.rand.randint(7,15)):
            a = rand(0,math.tau)
            vec = V((math.cos(a),math.sin(a),0))
            w = V((-vec.y,vec.x,0))*rand(.001,.0035)
            root = p+vec*rand(.003,.032)-old.Z*.012
            top = root+(old.Z*rand(.46,1.24)+vec*rand(.24,.91))*size
            mid = root.lerp(top,.57)+old.Z*.012
            i = len(self.v)
            self.v.extend((root+w,root-w,mid-w,mid+w,top))
            self.f.extend(((i,i+1,i+2,i+3),(i+3,i+2,i+4)))
            self.ids.extend((4,self.rand.choice([4,5,5,6])))

    def finish(self):
        mesh = bpy.data.meshes.new('M10.Крошка и сухие травинки')
        mesh.from_pydata(self.v,[],self.f)
        for i,col in enumerate([(.078,.050,.029),(.154,.102,.056),(.232,.165,.109),(.32,.276,.20),
                                (.145,.118,.043),(.268,.212,.074),(.419,.348,.159)]):
            m = bpy.data.materials.new('M10.'+('Крошка ' if i<4 else 'Травинки ')+str(i))
            m.diffuse_color = (*col,1)
            if not m.node_tree:
                m.use_nodes = True
            bs = m.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Base Color'].default_value = (*col,1)
            bs.inputs['Roughness'].default_value = .86
            mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',np.array(self.ids,'i'))
        mesh.update()
        ob = bpy.data.objects.new(mesh.name,mesh)
        soil.users_collection[0].objects.link(ob)
        ob.matrix_world = soil.matrix_world.copy()
        bpy.context.view_layer.update()

def material():
    m = bpy.data.materials.new('M10.Сухая земля · накат и обочина')
    m.diffuse_color = (.26,.172,.095,1)
    if not m.node_tree:
        m.use_nodes = True
    tree = m.node_tree
    tree.nodes.clear()
    rows = {}
    def node(kind,col,label=''):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = (col*266,rows.get(col,0))
        rows[col] = n.location.y-{'TexImage':380,'TexNoise':465,'BsdfPrincipled':660}.get(kind,252)
        n.label = label
        return n
    def put(n,i,v):
        if isinstance(v,bpy.types.NodeSocket):
            tree.links.new(v,n.inputs[i])
        else:
            n.inputs[i].default_value = v
    def attr(name):
        n = node('Attribute',0)
        n.attribute_name = name
        return n.outputs['Fac']
    def calc(op,a,b,col):
        n = node('Math',col)
        n.operation = op
        put(n,0,a)
        put(n,1,b)
        return n.outputs[0]
    def remap(a,lo,hi,mn,mx,col):
        n = node('MapRange',col)
        for i,v in enumerate((a,lo,hi,mn,mx)):
            put(n,i,v)
        return n.outputs[0]
    def mix(a,b,f,col,op='MIX'):
        n = node('MixRGB',col)
        n.blend_type = op
        for i,v in enumerate((f,a,b)):
            put(n,i,v)
        return n.outputs[0]
    coord = node('TexCoord',0).outputs['Object']
    def noise(scale,detail):
        n = node('TexNoise',1)
        for i,v in [('Vector',coord),('Scale',scale),('Detail',detail),('Roughness',.69)]:
            put(n,i,v)
        return n.outputs[0]
    def dry(scale,angle):
        n = node('Mapping',1)
        put(n,'Vector',coord)
        put(n,'Rotation',(0,0,angle))
        put(n,'Scale',(scale,scale,scale))
        def tex(key):
            t = node('TexImage',2)
            t.image = bpy.data.images['dry_mud_field_001_'+key]
            put(t,0,n.outputs[0])
            return t.outputs[0]
        return [tex(key) for key in ('Diffuse','Displacement','Rough')]
    press,wheel,edge,tone = [attr(k) for k in ('press','rut','edge_m','tone')]
    broad,clay,sand = noise(.83,5),noise(8,5),noise(119,2)
    a,b = dry(.71,.81),dry(.326,-.24)
    breakup = remap(broad,.37,.62,.03,.87,3)
    col,h,r = [mix(i,j,breakup,4) for i,j in zip(a,b)]
    # На гребнях остаются комки. В продавленной глине больше мелкой пыли.
    powder = mix((.061,.039,.025,1),(.275,.194,.113,1),remap(clay,.27,.72,0,1,3),4)
    base = mix(col,powder,remap(press,0,1,.04,.47,4),5)
    base = mix(base,(1.03,.96,.91,1),1.,6,'MULTIPLY')
    base = mix(base,tone,1.,7,'MULTIPLY')
    base = mix(base,remap(broad,.30,.68,.74,1.25,6),1.,8,'MULTIPLY')
    base = mix(base,(.36,.31,.25,1),wheel,9,'MULTIPLY')
    base = mix(base,(1.34,1.30,1.22,1),attr('ridge'),9,'MULTIPLY')
    base = mix(base,remap(sand,.22,.75,.70,1.27,8),1.,10,'MULTIPLY')
    rough = mix(r,remap(clay,.25,.72,.95,.69,4),.52,5)
    rough = mix(rough,(.69,.69,.69,1),wheel,6)
    grit = mix(h,clay,.23,5)
    grit = mix(grit,sand,.16,6)
    bump = node('Bump',8)
    put(bump,'Height',grit)
    put(bump,'Distance',.033)
    put(bump,'Strength',remap(press,0,1,.83,.42,7))
    bs = node('BsdfPrincipled',11)
    put(bs,'Base Color',base)
    put(bs,'Roughness',rough)
    put(bs,'Normal',bump.outputs[0])
    put(bs,'Specular IOR Level',.24)
    rag = calc('ADD',edge,remap(clay,.29,.71,-.152,.152,3),4)
    rag = calc('ADD',rag,remap(sand,.24,.73,-.081,.081,4),5)
    alpha = remap(rag,-.187,.187,1,0,6)
    sh = node('MixShader',12)
    put(sh,0,alpha)
    put(sh,1,node('BsdfTransparent',11).outputs[0])
    put(sh,2,bs.outputs[0])
    put(node('OutputMaterial',13),0,sh.outputs[0])
    return m



def fixed():
    # Базовые сетки размеченных деталей и матрицы в мировых координатах Blender.
    result = {}
    total = 0
    for key,ob in sorted(old.obs.items()):
        if ob.type != 'MESH':
            continue
        m = ob.data
        digest = hashlib.sha256(np.asarray(ob.matrix_world,'f').tobytes())
        total += len(m.vertices)
        for data in (read(m.vertices,'co',3),read(m.loops,'vertex_index',1,'i'),
                     read(m.polygons,'loop_start',1,'i'),read(m.polygons,'material_index',1,'i')):
            digest.update(data.tobytes())
        for layer in m.uv_layers:
            digest.update(read(layer.uv,'vector',2).tobytes())
        result[key] = [digest.hexdigest(),[a.name for a in m.materials]]
    sun = s.objects['M01.sun']
    light = [sun.data.energy,sun.data.angle,list(sun.data.color),list(map(list,sun.matrix_world)),
             s.world.node_tree.nodes['Background'].inputs['Strength'].default_value,
             s.view_settings.exposure,s.view_settings.look,s.view_settings.view_transform]
    print('FIXED',len(result),total,light)
    return dict(meshes=result,light=light,libs=sorted(i.filepath for i in bpy.data.libraries))

def clearance():
    # Даже с крайними значениями обеих шумовых масок выше 0,42 м альфа равна нулю.
    from mathutils.bvhtree import BVHTree
    mesh = soil.data
    xyz = read(mesh.vertices,'co',3)
    assert len(mesh.loops)==4*len(mesh.polygons)
    fade = read(mesh.attributes['edge_m'].data,'value',1).ravel()
    border,count = np.unique(read(mesh.loops,'edge_index',1,'i'),return_counts=True)
    along = read(mesh.edges,'vertices',2,'i')[border[count==1]]
    print('OUTSIDE',len(along),fade[along].min())
    assert fade[along].min()>.42
    mesh.calc_loop_triangles()
    faces = read(mesh.loop_triangles,'vertices',3,'i')
    assert np.all(read(mesh.loop_triangles,'normal',3)[:,2]>0)
    # Пересечение фактических треугольников и запаса 2 мм с обоими основаниями.
    check = faces[fade[faces].min(1)<=.42]
    print('VISIBLE',len(check),flush=True)
    for name in ('valley_land','valley_roads'):
        ob = s.objects[name]
        data = ob.data
        mat = np.array(soil.matrix_world.inverted() @ ob.matrix_world)
        p = read(data.vertices,'co',3) @ mat[:3,:3].T+mat[:3,3]
        data.calc_loop_triangles()
        f = read(data.loop_triangles,'vertices',3,'i')
        lo,hi = xyz.min(0),xyz.max(0)
        bounds = p[f]
        small = f[((bounds.max(1)>=lo-.1)&(bounds.min(1)<=hi+.1)).all(1)]
        keep,rev = np.unique(small.ravel(),return_inverse=True)
        tree = BVHTree.FromPolygons(p[keep].tolist(),rev.reshape(-1,3).tolist(),all_triangles=True)
        for dz in (0.,.002):
            sheet = BVHTree.FromPolygons((xyz-[0,0,dz]).tolist(),check.tolist(),all_triangles=True)
            pairs = sheet.overlap(tree)
            print('INTERSECTIONS',name,dz,len(small),len(pairs),
                  [xyz[check[i]].mean(0).round(3).tolist() for i,j in pairs[:3]],flush=True)
            assert not pairs
            del sheet
    # Вдоль почти прямого участка сравниваем дно с двумя плечами на том же поперечнике.
    depth = []
    for x in np.linspace(-18,-8,101):
        y = np.interp(x,[-19,-14,-9,-4],[15.95,15.95,15.97,16.02])
        def h(t):
            return soil.ray_cast((x,t,12),(0,0,-1))[1].z
        for sign in (-1,1):
            t = y+sign*.762
            depth.append(1000*((h(t-.14)+h(t+.14))*.5-h(t)))
    print('RUT mm',len(depth),np.percentile(depth,[0,50,95,100]))
    return len(check)

def supports():
    import bmesh
    keys = [a['owner'] for a in doc['paths'] if a['role']=='fence_axis']+['hitch','entry']
    depths,above = [],[]
    for key in keys:
        ob = old.obs[key]
        mat = local @ ob.matrix_world
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        for vert in bm.verts:
            if vert.tag:
                continue
            todo = [vert]
            points = []
            while todo:
                v = todo.pop()
                if not v.tag:
                    v.tag = True
                    points.append(mat @ v.co)
                    todo.extend(e.other_vert(v) for e in v.link_edges)
            lo,hi = np.min(points,0),np.max(points,0)
            if hi[2]-lo[2] < (2 if key=='entry' else .94):
                continue
            x,y,_ = (lo+hi)*.5
            z = max(h for n in ('valley_land',soil.name) if (h:=old.hit(x,y,n)) is not None)
            depths.append(z-lo[2])
            above.append(hi[2]-z)
        bm.free()
    print('POSTS',len(depths),min(depths),max(depths),min(above))
    assert len(depths)==48 and min(depths)>.1 and min(above)>.65
    for x,y in old.posts:
        # Девять точек внутри пятна каждой каменной тумбы.
        mesh = old.shed.data
        stone = [mesh.vertices[k].co for f in mesh.polygons if f.material_index==3 for k in f.vertices
                 if abs(mesh.vertices[k].co.x-x)<.25 and abs(mesh.vertices[k].co.y-y)<.25]
        floor = [old.floor(x+i,y+j) for i in (-.12,0,.12) for j in (-.12,0,.12)]
        buried = min(floor)-min(v.z for v in stone)
        exposed = max(v.z for v in stone)-max(floor)
        print('PLINTH',x,y,buried,exposed)
        assert buried>.12 and exposed>.05

def violations(points):
    found = {}
    x,y = points.T
    for z in doc['zones']:
        if z['role']!='no_vegetation':
            continue
        poly = paths[z['id']][:,:2]
        inside = np.zeros(len(x),bool)
        for (u,v),(r,t) in zip(poly,np.roll(poly,-1,axis=0)):
            if v!=t:
                inside ^= ((v>y)!=(t>y)) & (x<u+(r-u)*(y-v)/(t-v))
        if inside.any():
            found[z['id']] = int(inside.sum())
    return found

def scatter_check(ob):
    m = ob.data
    xyz = read(m.vertices,'co',3)
    # Подземная вершина каждой крошки и корни травинок.
    ids = read(m.polygons,'material_index',1,'i').ravel()
    length = read(m.polygons,'loop_total',1,'i').ravel()
    verts = read(m.loops,'vertex_index',1,'i').ravel()
    start = read(m.polygons,'loop_start',1,'i').ravel()
    anchors = xyz[np.unique(verts[start[(ids<4)&(length==3)]])]
    grass = xyz[verts[start[(ids>=4)&(length==4)]]]
    blades = xyz[verts[np.repeat(ids>=4,length)]]
    failed = violations(blades[:,:2])
    print('GRASS MASK',failed)
    assert not failed
    depth = heights(*anchors[:,:2].T,soil.name)-anchors[:,2]
    roots = heights(*grass[:,:2].T,'valley_land')-grass[:,2]
    print('SCATTER',len(anchors),len(grass),min(depth),min(roots))
    assert min(depth)>0 and min(roots)>0

def verify():
    import gate06
    if mode=='verify':
        assert fixed()==json.loads((out/'fixed.json').read_text('utf8'))
    record,items = export()
    assert record==doc
    audit(record,items)
    supports()
    gate06.mode = 'gate-'+mode
    gate06.check()
    old.validate('shelter-'+mode,ref)
    info = mesh_report(soil)
    print('SHEET',info)
    assert not any(info[k] for k in ('tiny','bad_normals','reversed_corners','multi',
                                     'loose_vertices','loose_edges','winding','invalid_material'))
    uv = info['uv']['YardUV']
    assert not any(uv[k] for k in ('negative','collapsed','outside','invalid'))
    info['visible'] = clearance()
    detail = s.objects['M10.Крошка и сухие травинки']
    scatter_check(detail)
    info['details'] = mesh_report(detail)
    print('DETAIL',info['details'])
    (out/(mode+'.json')).write_text(json.dumps(info,indent=2,ensure_ascii=False),'utf8')
    if mode=='verify':
        for name in ('','gate-','shelter-'):
            assert sha(out/(name+'save.json'))==sha(out/(name+'verify.json'))
    print('EARTH OK',flush=True)

if mode in ('try','check','save','seam'):
    if mode=='save':
        initial = fixed()
    surface()
if mode=='save':
    assert initial==fixed()
    (out/'fixed.json').write_text(json.dumps(initial,ensure_ascii=False,indent=2),'utf8')
    s.render.filepath = '//Mill-v10/'
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False)=={'FINISHED'}
if mode=='mask':
    scatter_check(s.objects['M10.Крошка и сухие травинки'])
if mode=='seam':
    clearance()
if mode in ('check','save','verify'):
    verify()
if mode in ('try','final','motion'):
    pictures(mode)
