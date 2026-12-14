"""Схема двора Бендзина. Только для копии готовой мельницы v02 под именем v03."""
import sys, random, math
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from mill_site import *
from math import sin,cos,pi,tau
import numpy as np
assert path.name in ('Bedzin mill v03.blend','Bedzin mill v04.blend') and 'M01.inside' in s.objects
TAG='M03 • Двор · схема'
rng=random.Random(831)
def ground(x,y):
    return hit(float(x),float(y))
def material(name,rgb):
    m=bpy.data.materials.new('M03.'+name)
    m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Roughness'].default_value=.88
    return m
def palette():
    global mats
    mats=[material(n,c) for n,c in [
        ('Известь',(.74,.59,.395)),('Плахи',(.49,.29,.135)),('Брус',(.17,.089,.043)),
        ('Тень',(.038,.024,.016)),('Бут',(.32,.288,.226)),('Дом',(.32,.074,.031)),
        ('Зерно',(.55,.278,.068)),('Мука',(.44,.235,.073)),('Навес',(.084,.161,.148)),
        ('Грунт',(.305,.196,.099)),('Колея',(.198,.123,.064)),('Грядки',(.116,.08,.037)),
        ('Лён',(.735,.55,.31)),('Масштаб',(.17,.26,.357)),('Железо',(.055,.049,.043)),
        ('Укатанная земля',(.282,.172,.084)),('Сухая земля',(.332,.215,.114))]]
def group(name):
    col=bpy.data.collections.new('M03 • '+name)
    main.children.link(col)
    return col
class Parts:
    def __init__(self,x=0,y=0,z=0,degrees=0):
        self.v=[];self.f=[];self.mat=[]
        self.p=(x,y,z);self.t=math.radians(degrees)
    def xy(self,x,y):
        return self.p[0]+x*cos(self.t)-y*sin(self.t),self.p[1]+x*sin(self.t)+y*cos(self.t)
    def add(self,v,f,m):
        n=len(self.v)
        self.v.extend(v)
        self.f.extend(tuple(n+i for i in face) for face in f)
        self.mat.extend([m]*len(f))
    def box(self,x,y,z,w,d,h,m):
        self.add([(x+i*w/2,y+j*d/2,z+k) for k in (0,h) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],
            [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def beam(self,p,q,w,m):
        p,q=V(p),V(q)
        d=(q-p).normalized()
        u=d.cross(Z if abs(d.z)<.99 else V((0,1,0))).normalized()*w/2
        v=d.cross(u)
        self.add([r+i*u+j*v for r in (p,q) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],
            [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def finish(self,name,col,bevel=.024):
        me=bpy.data.meshes.new('M03.'+name)
        me.from_pydata(self.v,[],self.f)
        for m in mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.array(self.mat,np.int32))
        me.update()
        ob=bpy.data.objects.new(me.name,me)
        col.objects.link(ob)
        ob.location=world(*self.p)
        ob.rotation_euler.z=a+self.t
        if bevel:
            mod=ob.modifiers.new('Ребро макета','BEVEL')
            mod.width=bevel;mod.segments=2
        return ob
    def roof(self,w,d,h,rise,m,open_sides):
        # Конёк вдоль фасада. У навеса просвет до подкровельного бруса.
        if not open_sides:
            v=[(x,y,z) for x in (-w/2,w/2) for y,z in [(-d/2,h),(d/2,h),(0,h+rise)]]
            self.add(v,[(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],1)
        for sign in (-1,1):
            v=[(x,y,z+k) for k in (0,.145) for x in (-(w/2+.39),w/2+.39)
               for y,z in [(0,h+rise),(sign*(d/2+.46),h-.46*rise/(d/2))]]
            faces=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]
            self.add(v,[f[::-1] if sign>0 else f for f in faces],m)
        self.box(0,0,h+rise+.12,w+.95,.185,.105,2)
def building(name,x,y,degrees,w,d,h,rise,m):
    b=Parts(x,y,0,degrees)
    heights=[ground(*b.xy(i,j)) for i in np.linspace(-w/2,w/2,11) for j in np.linspace(-d/2,d/2,9)]
    house=m==5
    grain=m in (6,7)
    shelter=m==8 and name.startswith('04')
    floor=ground(*b.xy(w*.25,-d/2)) if shelter else max(heights)+(.48 if grain else .18)
    bottom=min(heights)-.14-floor
    b.p=(x,y,floor)
    print('FOOT',name,'ground',min(heights),max(heights),'floor',floor,flush=True)
    if shelter or grain:
        for i in (-w/2+.18,0,w/2-.18):
            for j in (-d/2+.21,d/2-.21):
                b.box(i,j,bottom,.4,.4,-bottom+(.13 if shelter else 0),4)
                if grain:b.box(i,j,-.15,.6,.6,.15,4)
        if grain:b.box(0,0,-.15,w+.18,d+.18,.15,2)
    else:
        b.box(0,0,bottom,w+.1,d+.1,-bottom+.12,4)
    if shelter:
        for i in (-w/2+.15,0,w/2-.15):
            for j in (-d/2+.15,d/2-.15):
                b.box(i,j,0,.2,.2,h,2)
                b.beam((i,j,h-.88),(i,j-math.copysign(.96,j),h),.135,2)
        for j in (-d/2+.15,d/2-.15):b.box(0,j,h-.18,w,.2,.23,2)
        b.box(0,d/2-.16,.19,w,.14,1.08,1)
    else:
        b.box(0,0,0,w,d,h,0 if house else 1)
        for i in (-w/2+.06,w/2-.06):
            for j in (-d/2+.06,d/2-.06):b.box(i,j,.07,.19,.19,h-.05,2)
        for z_ in (.02,h-.19):b.box(0,0,z_,w+.15,d+.15,.185,2)
        door=1.02 if house else 1.68
        b.box(0,-d/2-.045,0,door,.115,1.94,3)
        b.box(0,-d/2-.114,.06,door-.14,.052,1.79,2)
        b.box(0,-d/2-.116,1.92,door+.31,.2,.15,2)
        if grain:
            for sign in (-1,1):
                b.beam((sign*.728,-d/2-.16,.17),(sign*.065,-d/2-.16,1.78),.093,1)
            b.box(0,-d/2-.55,-.16,w*.71,1.15,.2,1)
            for i in (-1,1):b.box(i*w*.27,-d/2-.94,bottom,.16,.16,-bottom,2)
            stair=-d/2-1.11
        else:stair=-d/2
        dz=floor-ground(*b.xy(0,stair-.75))
        n=max(1,math.ceil(dz/.185))
        for j in range(n):
            b.box(0,stair-.16-j*.304,bottom,door+.26,.33,max(.1,-bottom-j*dz/n),1)
        if house:
            for xx in (-2.32,2.32):
                b.box(xx,-d/2-.044,.96,.8,.126,.94,3)
                for side in (-1,1):b.box(xx+.6*side,-d/2-.09,.94,.33,.138,.99,5)
            b.box(-1.85,.85,h-.2,.61,.65,rise+.9,4)
            b.box(-1.85,.85,h+rise+.66,.744,.76,.17,2)
        else:
            for xx in (-w*.32,w*.32):b.box(xx,-d/2-.038,h-.74,.54,.092,.32,3)
    b.roof(w,d,h,rise,m,shelter)
    ob=b.finish(name,group(name))
    ob['pcg_id']=('miller_home','grain_store','flour_store','cart_shelter','utility_shed')[int(name[:2])-1]
    ob['pcg_kind']='module'
    ob['size_m']=[w,d,h+rise]
    ob['wall_m']=h
    ob['rise_m']=rise
    ob['pivot']='floor_center'
    ob['door_width_m']=w/2-.39 if shelter else door
    ob['Пятно, м']=[w,d]
    ob['Дверь XY']=b.xy(w*.25 if shelter else 0,-d/2)
    return ob
# Один въезд с кольцом у лестницы. Координаты в системе мельницы.
sites=[
    ('01 Дом мельника',-14.2,26.8,-13,7.6,5.6,2.68,2.44,5),
    ('02 Амбар зерна',5.75,26.86,-3,6.5,4.85,2.98,2.24,6),
    ('03 Амбар муки',16.67,17.35,-82,5.6,4.36,2.54,1.89,7),
    ('04 Навес для телег',-4.88,21.64,-8,6.52,3.98,2.72,1.32,8),
    ('05 Хозяйственный сарай',-5.22,29.42,-27,4.76,3.68,2.23,1.52,8)]
def yard_parts():
    b=Parts()
    def rail(points,key):
        b=Parts(points[0][0],points[0][1],ground(*points[0]))
        prev=None
        for p,q in zip(points,points[1:]):
            n=math.ceil(math.dist(p,q)/2.12)
            for i in range(n+1):
                if i==0 and prev:continue
                x,y=[p[k]+(q[k]-p[k])*i/n for k in (0,1)]
                z=ground(x,y)
                x-=b.p[0];y-=b.p[1];z-=b.p[2]
                b.box(x,y,z-.18,.13,.13,1.32,2)
                if prev:
                    for h in (.46,.928):b.beam((*prev[:2],prev[2]+h),(x,y,z+h),.081,1)
                prev=(x,y,z)
        ob=b.finish('Изгородь · '+key,sections,.012)
        register(ob,key,'fence','first_post')
        line(key+'.axis','fence_axis',follow(points),owner=ob,width_m=.13)
    rail([(-10.22,21.7),(-12.9,21.1),(-20.9,21.56),(-24.4,22.94),(-24.1,30.77),(-19.1,31.35)],'garden_west')
    rail([(-2.41,26.8),(.2,28.2),(.07,32.7),(-12.05,32.31),(-17.88,31.53)],'garden_east')
    rail([(-19,18.47),(-20.9,21.56)],'entry_north')
    rail([(-19,13.43),(-18.85,10.42),(-18.27,8.65)],'entry_south')
    rail([(-19.7,22),(-19.85,26.8)],'garden_divider')
    for i in range(3):
        x=-23.3+i*1.21
        for j in range(2):
            y=24.79+j*2.9
            b.box(x,y,ground(x,y)-.12,.87,2.29,.245,11)
    b.finish('Грядки · ориентир',preview,.012)
    b=Parts(-8.1,18.42,ground(-8.1,18.42))
    for x in (-8.1,-6.15,-4.2):
        z=ground(x,18.42)
        b.box(x+8.1,0,z-b.p[2]-.12,.17,.17,1.26,2)
    b.beam((-.17,0,1),(4.05,0,ground(-4.2,18.42)+1-b.p[2]),.124,1)
    register(b.finish('Коновязь',sections,.01),'hitch','hitching_rail','first_post')
    # Габарит двуколки у разгрузки, высота фигуры 1,72 м.
    b=Parts(9.3,12.86,ground(9.3,12.86),-57)
    b.box(0,0,.64,1.2,2.23,.145,2)
    for side in (-1,1):
        b.box(side*.59,0,.77,.097,2.24,.44,1)
        b.box(side*.398,1.53,.61,.084,3.36,.097,2)
        for j in range(12):
            def rim(k):
                return (side*.762,.55*cos(k*tau/12),.55+.55*sin(k*tau/12))
            b.beam(rim(j),rim(j+1),.087,14)
            if j%2==0:b.beam((side*.762,0,.55),rim(j),.068,2)
    b.box(0,-1.067,.78,1.13,.089,.39,1)
    for i in (-1,1):
        for j in range(3):b.box(.232*i,-.716+j*.555,.78,.42,.49,.35,12)
    b.finish('Двуколка · габарит',preview,.012)
    for j,(x,y) in enumerate([(6.46,10.38),(7.13,20.72),(-12.54,22.65)]):
        b=Parts(x,y,ground(x,y),j*61)
        for sign in (-1,1):b.box(.109*sign,0,0,.156,.198,.84,2)
        b.box(0,0,.82,.427,.275,.606,13 if j==0 else 5)
        b.box(0,0,1.435,.239,.226,.285,12)
        b.finish('Рост 1,72 м · %d'%j,preview,.055)


frame=M.Translation(O)@M.Rotation(a,4,'Z')
def register(ob,uid,role,pivot):
    ob['pcg_id']=uid;ob['pcg_kind']='module'
    ob['role']=role;ob['pivot']=pivot
    return ob
def bind(ob,parent):
    ob.parent=parent
    ob.matrix_parent_inverse=parent.matrix_world.inverted()
def annotate(ob,uid,kind,role,owner,props):
    ob['pcg_id']=uid;ob['pcg_kind']=kind;ob['role']=role
    ob['owner']=owner['pcg_id'] if owner else 'yard'
    for k,v in props.items():ob[k]=v
    ob.hide_render=True
    ob.show_in_front=True
    if owner:bind(ob,owner)
    return ob
def marker(uid,role,pt,azimuth=0,owner=None,**props):
    ob=bpy.data.objects.new('P · '+uid,None)
    points.objects.link(ob)
    ob.empty_display_type='ARROWS'
    ob.empty_display_size=.65
    ob.location=world(*pt)
    ob.rotation_euler.z=a+math.radians(azimuth)
    return annotate(ob,uid,'point',role,owner,props)
def line(uid,role,pts,owner=None,closed=False,**props):
    data=bpy.data.curves.new('C · '+uid,'CURVE')
    data.dimensions='3D'
    sp=data.splines.new('POLY')
    sp.points.add(len(pts)-1)
    for vertex,p in zip(sp.points,pts):
        vertex.co=(*(V(p)-V(pts[0])),1)
    sp.use_cyclic_u=closed
    ob=bpy.data.objects.new(data.name,data)
    (areas if closed and role!='cart' else axes).objects.link(ob)
    ob.location=world(*pts[0])
    ob.rotation_euler.z=a
    ob.color=(.93,.35,.08,1) if closed else (.07,.74,1,1)
    return annotate(ob,uid,'zone' if closed and role!='cart' else 'path',role,owner,props)
def follow(pts):
    return [(x,y,ground(x,y)) for x,y in pts]
def boxzone(uid,role,x,y,w,d,angle=0,owner=None,**kw):
    o=Parts(x,y,0,angle)
    return line(uid,role,follow([o.xy(i*w/2,j*d/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]),owner,True,**kw)
def at(p):
    return (*p,ground(*p))
def gate():
    x,y=-19.,15.95
    z=ground(x,y)
    b=Parts(x,y,z)
    for sign in (-1,1):
        p=sign*2.52
        b.box(0,p,-.42,.335,.335,2.52,2)
        b.box(0,p,2.03,.407,.407,.185,1)
    ob=register(b.finish('Ворота · стойки',sections),'entry','gate','ground_center')
    bpy.context.view_layer.update()
    marker('entry.gap','gate',(x,y,z),0,ob,width_m=4.7)
    for sign in (-1,1):
        b=Parts(x,y+sign*2.337,z+.19,-sign*8)
        for h in (.06,1.08):b.box(1.13,0,h,2.26,.112,.127,2)
        for i in range(6):b.box(.095+.412*i,.026,0,.112,.111,1.32,1)
        b.beam((.08,-.064,.13),(2.14,-.064,1.17),.106,2)
        leaf=b.finish('Ворота · створка '+str(sign),sections)
        leaf['pcg_id']='entry.'+('north' if sign>0 else 'south')
        leaf['motion']='hinge_z';leaf['pcg_kind']='part';leaf['owner']='entry'
        bind(leaf,ob)
    return ob
def mill():
    import yard_parts
    s.frame_set(1)
    col=bpy.data.collections['M01 • Мельница']
    moving=group('Мельница · подвижные детали')
    col.children.link(moving)
    main.children.unlink(moving)
    extra=yard_parts.split_mill(moving)
    sun=s.objects['M01.sun']
    main.objects.link(sun)
    col.objects.unlink(sun)
    root=bpy.data.objects.new('M03.00 Мельница · основание',None)
    col.objects.link(root)
    root.empty_display_size=.8
    root.location=world(1.35,6.35,2.42);root.rotation_euler.z=a
    register(root,'mill','watermill','floor_center')
    root['size_m']=[7.4,6.2]
    bpy.context.view_layer.update()
    for key in ('House','Gallery','Floor','Headgate','Hoist','Bents','Wheel','Runner'):
        ob=s.objects['M01.'+key]
        ob['pcg_id']='mill.'+key.lower()
        ob['pcg_kind']='part';ob['owner']='mill'
        ob['motion']={'Wheel':'spin_y','Runner':'spin_z'}.get(key,'static')
        if key in ('Wheel','Runner'):ob['animated']=True
        extra.append(ob)
    for ob in extra:bind(ob,root)
    # Берег и вода остаются на месте при переносе конструкции.
    for name in ('Берег','Русло'):
        g=bpy.data.collections['M01 • '+name]
        preview.children.link(g)
        col.children.unlink(g)
    marker('mill.door','door',(5.05,6.93,2.42),0,root,width_m=1.14,access='both')
    marker('mill.stairs','landing',at((6.3,9.66)),90,root,width_m=1.85)
    marker('mill.lift','load_socket',(2.62,-.418,3.124),-90,root)
    marker('mill.axle','wheel_axis',(0,0,2.02),90,root)
    boxzone('mill.pad','no_vegetation',2.55,5.63,11.1,9.45,owner=root)
    boxzone('mill.rotor','no_vegetation',0,0,5.44,3.45,owner=root)
    boxzone('mill.work','processing',.03,4.6,2.25,2.32,owner=root)
    line('mill.access','walk',[at((6.3,9.66)),(6.3,9.24,1.84),(6.3,8.19,2.39),(6.3,6.93,2.42),(5.05,6.93,2.42)],root,width_m=1.08,source_id='mill.stairs',target_id='mill.door')
    return root
def hydro(root):
    # Поперечные лучи в исходную ленту. Видимая кромка — пересечение накладок v01.
    def level(name,x,y):
        if name=='M01.Ripple':
            o=s.objects[name];m=o.matrix_world
            ok,v,_,idx=o.ray_cast(m.inverted()@world(x,y,12),-Z)
            if ok and o.material_slots[o.data.polygons[idx].material_index].name=='M01.Стрежень':
                return (m@v).z-O.z
            return None
        return hit(x,y,name)
    def edge(x,sign,visible):
        lo,hi=0.,7.
        for _ in range(13):
            mid=(lo+hi)*.5
            z=level('M01.Ripple' if visible else 'valley_brook',x,sign*mid)
            if z is None or (visible and z<ground(x,sign*mid)):hi=mid
            else:lo=mid
        y=sign*lo
        return (x,y,level('M01.Ripple' if visible else 'valley_brook',x,y))
    for sign,side in [(1,'left'),(-1,'right')]:
        line('brook.'+side,'channel_edge',[edge(x,sign,False) for x in range(-19,20)],side=side)
        line('bank.'+side,'shoreline',[edge(x,sign,True) for x in np.linspace(-17,17,69)],side=side)
        xy=[(-9,sign*1.98+.26),(-6,sign*1.44+.16),(-3.45,sign*.959),(2.3,sign*.959),(5.5,sign*1.46-.18)]
        pts=[(x,y,level('valley_brook',x,y)) for x,y in xy]
        line('race.'+side,'millrace_edge',pts,root,side=side)
        if sign>0:left=pts
        else:line('race.reserve','no_vegetation',pts+left[::-1],root,True)
    line('brook.flow','water_flow',[(x,0,level('valley_brook',x,0)) for x in range(-18,19,2)],direction='downstream')
def places():
    doors={}
    for spec in sites:
        name,x,y,theta,w,d,h,rise,m=spec
        ob=building(*spec)
        key=ob['pcg_id']
        ob['role']=key
        bpy.context.view_layer.update()
        xp,yp=ob['Дверь XY']
        z=ob.location.z-O.z
        doors[key]=(xp,yp,z)
        marker(key+'.door','door',(xp,yp,z),theta-90,ob,width_m=ob['door_width_m'],access='both')
        boxzone(key+'.pad','no_vegetation',x,y,w+1.55,d+1.6,theta,ob)
        if m in (6,7,8):
            boxzone(key+'.storage','storage',x,y,w-.6,d-.6,theta,ob,stock={6:'grain',7:'flour',8:'equipment'}[m],floor_m=z)
        if m in (6,7):
            p=Parts(x,y,0,theta)
            marker(key+'.sacks','prop',(*p.xy(w*.22,-d/2-.63),z+.04),theta,ob,asset='sack_stack')
    return doors
# Центральный двор и навес используют один контур в эталоне и в разметке.
worn=[(-13.95,14.23),(-9.8,13.55),(-5.4,12.92),(-2.94,11.56),(-1.5,10.48),
      (1.84,9.81),(6.45,9.36),(9.05,10.17),(11.84,12.68),(14.6,14.69),
      (14.2,19.65),(11.95,20.44),(10.06,22.37),(8.64,24.38),(2.14,24.61),
      (.22,23.2),(-1.62,23.46),(-4.37,24.53),(-8.04,24.98),(-8.98,23.02),
      (-9.38,21.03),(-12.42,19.36),(-14.53,17.92)]
def routes(doors):
    # Ширина всегда полная, все точки идут в порядке движения.
    line('yard.boundary','farm_boundary',follow([(-24.9,22),(-20.9,21.56),(-19,18.47),(-19,13.43),(-18.85,10.42),(-18.27,8.65),(-11,8.65),(-3.45,.64),(8.44,.52),(20.67,12.58),(20.71,22.58),(12.4,29.67),(1,33.72),(-7,33.78),(-24.9,32)]),closed=True)
    boxzone('access.clear','no_vegetation',-11.18,15.98,16.4,3.98)
    boxzone('unloading','unloading',6.26,11.47,5.42,3.26)
    line('yard.clear','no_vegetation',follow(worn),closed=True,surface='packed_earth')
    boxzone('unloading.clear','no_vegetation',6.26,11.47,5.42,3.26)
    boxzone('garden','garden',-22,26.12,4.37,6.15)
    for name,p,asset in [('hitch',(-6.3,18.25),'tether'),('logs',(-3.2,25.9),'firewood'),('barrel',(-16.9,23.44),'barrel'),('drop',(7.85,10.69),'sack_stack'),('cart',(9.3,12.86),'handcart')]:
        marker('prop.'+name,'prop',at(p),-57 if name=='cart' else 0,asset=asset)
    port=(-29.,11.,hit(-29,11,'valley_roads'))
    marker('road.in','road_socket',port,42,width_m=3.45,access='both',road='mill_track')
    marker('road.fork','junction',at((-14,15.95)),0)
    marker('yard.turn','junction',at((-4,16.02)),0)
    marker('yard.drop','landing',at((6.26,11.47)),90)
    entry=[port,(-27.4,12.41,2.94),(-25.8,14,2.86),(-23.7,15.25,2.78)]+follow([(-21.55,15.84),(-19,15.95),(-14,15.95),(-9,15.97),(-4,16.02)])
    for key,source,target,pts in [('approach','road.in','entry.gap',entry[:6]),('drive','entry.gap','road.fork',entry[5:7]),('lane','road.fork','yard.turn',entry[6:])]:
        line(key,'cart',pts,width_m=3.15,source_id=source,target_id=target,exclude_plants=True)
    # Каплевидный разворот, выезд и въезд сходятся у навеса.
    ring=[(-4,16.02),(-2.2,15.89),(-.74,15.47),(1.2,14.68),(2.65,14.09)]
    ring.extend((5.78+4.33*cos(pi+i*tau/48),16.66+3.51*sin(pi+i*tau/48)) for i in range(8,41))
    ring.extend([(2.63,19.2),(1.12,18.21),(-.56,17.01),(-2.12,16.32)])
    line('cart.loop','cart',follow(ring),closed=True,width_m=2.86,source_id='yard.turn',target_id='yard.turn',exclude_plants=True)
    walks=[
        ('miller_home',[(-14,15.95),(-13.42,18.35),(-11.31,20.2),(-9.25,21.56),(-10.6,22.84),(-14.97,22.96)]),
        ('utility_shed',[(-9.25,21.56),(-8.14,23.38),(-6.39,27.21)]),
        ('cart_shelter',[(-2.51,16.03),(-2.72,17.3),(-3.51,19.13)]),
        ('grain_store',[(6.26,11.47),(6.25,15.6),(5.74,18.37),(5.53,22.61)]),
        ('flour_store',[(6.26,11.47),(9.82,14.93),(12.82,16.79)])]
    for key,pts in walks:
        start={'miller_home':'road.fork','grain_store':'yard.drop','flour_store':'yard.drop'}.get(key)
        line('walk.'+key,'walk',follow(pts)+[doors[key]],width_m=1.25,target_id=key+'.door',exclude_plants=True,**({'source_id':start} if start else {}))
    line('walk.stairs','walk',[at((6.26,11.47)),at((6.3,9.66))],width_m=1.85,source_id='yard.drop',target_id='mill.stairs',exclude_plants=True)
    return entry,ring,walks

def tracks(entry,ring,walks):
    # Один лёгкий слой для чтения схемы. Сеть и ширины передаются отдельно.
    step=.115
    xs=np.arange(-35,15,step)
    ys=np.arange(8.95,29.4,step)
    x,y=np.meshgrid(xs,ys)
    def distance(pts):
        best=np.full_like(x,1e4)
        for p,q in zip(pts,pts[1:]):
            dx,dy=q[0]-p[0],q[1]-p[1]
            t=np.clip(((x-p[0])*dx+(y-p[1])*dy)/(dx*dx+dy*dy),0.,1.)
            best=np.minimum(best,(x-p[0]-t*dx)**2+(y-p[1]-t*dy)**2)
        return np.sqrt(best)
    lane=np.minimum(distance(entry),distance(ring+[ring[0]]))
    field=lane-1.42
    for name,pts in walks:
        field=np.minimum(field,distance(pts)-.617)
    for cx,cy,sx,sy in [(6.2,11.74,3.54,2.1),(5.5,21.35,3.3,1.67),(12.12,16.9,1.47,2.4),(-4.3,17.98,4.2,2.1),(-11.82,23.5,3.62,1.1)]:
        field=np.minimum(field,(np.sqrt(((x-cx)/sx)**2+((y-cy)/sy)**2)-1)*min(sx,sy))
    b=Parts()
    ids={}
    inside=np.zeros_like(x,dtype=bool)
    for (x0,y0),(x1,y1) in zip(worn,worn[1:]+worn[:1]):
        if y1!=y0:inside^=((y0>y)!=(y1>y)) & (x<x0+(x1-x0)*(y-y0)/(y1-y0))
    rim=distance(worn+[worn[0]])*np.where(inside,-1,1)
    edge=.22*np.sin(1.43*x+.68*y)+.141*np.cos(2.62*y-x)+.068*np.sin(6*x+y)
    valid=(field<.112*np.sin(2.42*x+y)+.061*np.cos(5*y-x))|(rim<.19+edge)
    # Разбитая колея кое-где затухает в утоптанном дворе.
    wave=np.sin(x*1.03-y*.56)+.6*np.cos(.85*y+1.6*x)+.38*np.sin(3.2*y+x)
    rut=abs(lane-.714+.048*np.sin(.76*x+y))<.095+.035*wave
    tone=np.where((lane<1.28+.17*wave)&(x>-12),15,9)
    tone[(field>.34+wave*.22)&(rim<0)]=16
    tone[rut & ((x<-5.7)|(wave>-.38))]=10
    def node(i,j):
        if (i,j) not in ids:
            ids[i,j]=len(b.v)
            xx,yy=xs[j]+rng.uniform(-.041,.041),ys[i]+rng.uniform(-.041,.041)
            z=ground(xx,yy)
            if xx<-22:
                road=hit(xx,yy,'valley_roads')
                grade=np.interp(xx,[p[0] for p in entry],[p[2] for p in entry])
                z=max(z,grade,road if road!=None else z)
            b.v.append((xx,yy,z+.029))
        return ids[i,j]
    for i,j in zip(*np.where(valid[:-1,:-1])):
        if not valid[i:i+2,j:j+2].all():continue
        b.f.append((node(i,j),node(i,j+1),node(i+1,j+1),node(i+1,j)))
        b.mat.append(int(tone[i,j]))
    # Кромка земляного съезда опускается до грунта.
    border={}
    for face in b.f:
        for i,j in zip(face,face[1:]+face[:1]):
            if (j,i) in border:del border[j,i]
            else:border[i,j]=True
    for i,j in border:
        p,q=b.v[i],b.v[j]
        if max(p[0],q[0])<-22:
            b.add([q,p,(p[0],p[1],ground(*p[:2])-.035),(q[0],q[1],ground(*q[:2])-.035)],[(0,1,2,3)],9)
    return b.finish('Следы и вытоптанная земля · проба',preview,0)
def view():
    ob=camera('M01.farm',(-12.2,63,51),(-4.75,15.7,2.2),43)
    camera('M01.brook',(-6.5,-35,57),(-4.8,15.9,2.1),46)
    plan=camera('M01.layout',(-6.9,15.2,67),(-6.9,15.2,0),45,65)
    for cam in (ob,plan,s.objects['M01.brook']):
        main.objects.link(cam);s.collection.objects.unlink(cam)
    s.camera=plan
    s.render.filepath='//Mill-v03/'
    s.render.resolution_x=1800
    s.render.resolution_y=1200
    s.render.resolution_percentage=100
    # В Solid выделяем макет цветом, без изменения узлов материалов.
    for key,color in [('blk_land',(.315,.331,.164)),('blk_water',(.076,.203,.217)),('road_dirt',(.366,.232,.124)),
        ('M01.Стрежень',(.08,.207,.19)),('M01.Берег',(.28,.221,.112)),('M01.srub_roof',(.154,.104,.074)),
        ('M01.srub_wood',(.44,.26,.124)),('M01.srub_door',(.25,.136,.07)),('M01.srub_boulder',(.34,.32,.271)),
        ('M01.srub_mortar',(.22,.195,.16)),('M01.srub_end',(.32,.204,.082)),('M01.srub_iron',(.063,.042,.032))]:
        mat=bpy.data.materials.get(key)
        if mat and not mat.library:mat.diffuse_color=(*color,1)
    for area in (ar for screen in bpy.data.screens for ar in screen.areas if ar.type=='VIEW_3D'):
        sp=area.spaces.active
        sp.camera=s.camera
        sp.clip_end=3500
        rv=sp.region_3d
        rv.view_rotation=s.objects['M01.brook'].rotation_euler.to_quaternion()
        rv.view_perspective='PERSP'
        rv.view_location=world(-4.75,16,2.2)
        rv.view_distance=46
        sp.lens=50
        sp.shading.type='SOLID'
        sp.shading.light='STUDIO'
        sp.shading.color_type='MATERIAL'
        sp.shading.show_cavity=True
        sp.shading.cavity_type='SCREEN'
        sp.overlay.show_overlays=False
def build():
    global main,preview,sections,points,axes,areas
    assert path.stem.endswith('v03') and TAG not in bpy.data.collections
    palette()
    main=bpy.data.collections.new(TAG)
    s.collection.children.link(main)
    preview=group('Временное окружение')
    preview['reference_only']=True
    sections=group('Ограды и ворота')
    service=group('PCGEx · разметка')
    service.hide_render=True
    points,axes,areas=[bpy.data.collections.new('M03 • '+x) for x in ('Привязки','Пути','Зоны')]
    for g in (points,axes,areas):service.children.link(g)
    root=mill()
    # Невысокие деревья для читаемости схемы, изменение только в слое показа.
    for tree in bpy.data.collections['M01 • Берег'].objects:
        if tree.dimensions.z>9:tree.scale*=.57
    doors=places()
    gate()
    yard_parts()
    network=routes(doors)
    print('LAYOUT',flush=True)
    bpy.context.view_layer.update()
    hydro(root)
    print('HYDRO',flush=True)
    tracks(*network)
    print('TRACKS',flush=True)
    bpy.context.view_layer.layer_collection.children[TAG].children[service.name].hide_viewport=True
    view()
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False,compress=True)
if __name__=='__main__':build()
