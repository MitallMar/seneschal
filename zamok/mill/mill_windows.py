"""Окна рабочей части. Адаптер действует только в памяти при сборке v02."""
import math, random, sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from mill_site import *

# Координаты внутри сруба, развёрнутого на 180° относительно русла.
extra=(('right',1.57,.96,.93,1.034),('right',-1.28,.84,.93,.91),
       ('back',1.35,.96,.96,1.04),('back',-1.92,.88,.96,.92))

def adapt(src):
    # Первый проход запоминает генератор случайных чисел у неизменяемых частей.
    def patch(old,new):
        nonlocal src
        assert src.count(old)==1,old
        src=src.replace(old,new)
    patch('    opening_info = []',"""    if daylight_pass:
        for wall,sc,width,sill,height in daylight_windows:
            ops.append([wall,sc,width,sill,height,'win',None])
    opening_info = []""")
    patch('        crs = wall_courses(wall)',"""        checkpoint(wall,rng)
        crs = wall_courses(wall)""")
    patch('        # фронтоны',"""        checkpoint(wall+'.gable',rng)
        # фронтоны""")
    patch('                x = X0 + 0.05',"""                first_board = len(acc.V)
                x = X0 + 0.05""")
    patch('                    x += bw_',"""                    x += bw_
                if daylight_pass and wall=='back':
                    vent(acc,first_board,yw)""")
    patch('    # косяки, окна, двери, ставни',"""    checkpoint('jambs',rng)
    # косяки, окна, двери, ставни""")
    patch('        front_like = wall in',"""        if daylight_pass and wall in ('back','right'):
            rng = random.Random(817+round(sc*100))
        elif wall=='left':
            checkpoint(('left',kind,sc),rng)
        front_like = wall in""")
    patch('            bx(c, w, 0.02, za - zb, mat_fill)',"""            if daylight_pass and kind=='win':
                rng.random()  # тот же расход случайных чисел, что у box
                apertures.append((wall,sc,w,zb,za))
            else:
                bx(c, w, 0.02, za - zb, mat_fill)""")
    patch('    Ls = D + 2 * gover',"""    checkpoint('roof',rng)
    if not daylight_pass:
        return
    Ls = D + 2 * gover""")
    return src

def prepare(sl,build):
    seeds={}
    def checkpoint(key,rng):
        if not sl.daylight_pass:
            seeds[key]=rng.getstate()
        else:
            rng.setstate(seeds[key])
    def vent(acc,start,y):
        # Оставляем верх и низ каждой затронутой доски по сторонам продуха.
        rnd=random.Random(3107)
        lo,hi=6.28,7.19
        edges=[]
        for v in acc.V[start:]:
            x=v[:,0].mean()
            if abs(x)>.51:continue
            edges.extend([v[:,0].min(),v[:,0].max()])
            top=v[:,2].max()
            width=v[:,0].max()-v[:,0].min()
            z0=v[:,2].min()
            v[:,2]=z0+(v[:,2]-z0)*(lo-z0)/(top-z0)
            sl.board(acc,(x,y-.081,hi),(0,0,1),(1,0,0),top-hi,width,.035,rnd,
                     mat=sl.W_WOOD,nseg=3,rag=.009,twist=.004,out=(0,-1,0))
        left,right=min(edges),max(edges)
        mid=(left+right)/2
        for x in (left,right):
            sl.box(acc,(x,y-.092,lo-.085),(.108,.203,hi-lo+.17),rnd,sl.W_WOOD)
        for z in (lo-.086,hi-.01):
            sl.box(acc,(mid,y-.109,z),(right-left+.244,.24,.093),rnd,sl.W_DOOR)
        for j in range(6):
            sl.board(acc,(left+.022,y-.091,lo+.078+j*.15),(1,0,0),(0,.75,.66),
                     right-left-.044,.179,.023,rnd,mat=sl.W_ROOF,nseg=5,rag=.004,twist=.002)
    sl.daylight_windows=extra
    sl.checkpoint=checkpoint
    sl.vent=vent
    sl.apertures=[]
    sl.daylight_pass=False
    build()
    sl.daylight_pass=True
    global apertures
    apertures=sl.apertures

def views(house):
    assert len(apertures)==8
    for i,(wall,x,w,lo,hi) in enumerate(apertures):
        house['window_%d'%i]=[wall,str(x),str(w),str(lo),str(hi)]
    camera('M01.yard',(-11.15,19.5,5.84),(1.05,6.05,4.52),42)
    camera('M01.inside',(4.62,7.04,4.01),(-.21,5.72,3.98),19)
    camera('M01.work',(-.95,8.48,4.05),(.14,4.36,3.85),22)
    s.camera=s.objects['M01.inside']
    s.camera.data.clip_start=.035

def orbit(sp):
    rv=sp.region_3d
    rv.view_perspective='PERSP'
    rv.view_location=world(1.05,6.05,4.5)
    rv.view_rotation=s.objects['M01.yard'].rotation_euler.to_quaternion()
    rv.view_distance=14.75
    sp.lens=50
    sp.lock_camera=False
    sp.shading.type='SOLID'
    sp.shading.light='STUDIO'
    sp.shading.color_type='MATERIAL'
    sp.shading.show_cavity=True
    sp.shading.cavity_type='SCREEN'
    sp.overlay.show_overlays=False

def check():
    house=s.objects['M01.House']
    dg=bpy.context.evaluated_depsgraph_get()
    house=house.evaluated_get(dg)
    walls={'back':(V((0,-3.1,0)),V((0,-1,0))), 'front':(V((0,3.1,0)),V((0,1,0))),
           'right':(V((3.7,0,0)),V((1,0,0))), 'left':(V((-3.7,0,0)),V((-1,0,0)))}
    for i in range(8):
        wall,*values=house['window_%d'%i]
        x,w,lo,hi=map(float,values)
        p,n=walls[wall]
        along=V((1,0,0)) if n.y else V((0,1,0))
        for dx in (-.32,0,.32):
            for dz in (.22,.5,.78):
                target=p+along*(x+w*dx)+Z*(lo+(hi-lo)*dz)
                assert not house.ray_cast(target-n*.36,n,distance=.65)[0],(i,dx,dz)
        print('OPEN',wall,x,w,round(lo,3),round(hi,3))
    print('WINDOWS OK 72/72',flush=True)

if __name__=='__main__':
    check()
    if 'preview' in sys.argv:
        # Временный просмотр без дальних коллекций. Учитываем реальный свет неба и солнца.
        for group in s.collection.children:
            if not group.name.startswith('M01'):group.hide_render=True
        for obj in list(bpy.data.collections['M01 • Берег'].objects):
            if (obj.location-world(1,6,0)).length>12:obj.hide_render=True
        s.collection.objects.link(s.objects['valley_land'])
        s.objects['M01.yard'].data.lens=36
        setup()
        s.cycles.device='CPU'
        s.render.threads_mode='FIXED'
        s.render.threads=8
        s.cycles.max_bounces=6
        for n in ('inside','yard'):
            s.view_settings.exposure=5.7 if n=='inside' else .58
            render(n,'',1080,720,18)
