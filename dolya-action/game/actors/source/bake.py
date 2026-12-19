"""Assemble movable miniatures from the local Models02 tailoring study.

Called in a factory-startup Blender by tools/actors.ps1. Axes here are X side,
Y forward, Z up. GLB converts these to X, -Z, Y respectively. Pivot names
are the animation contract. No changes are made to the original study.
"""
from pathlib import Path
import sys
import hashlib

dest, study = map(Path, sys.argv[sys.argv.index('--')+1:][:2])

def source(name, digest):
    source_dir = 'source' if (study / 'source').is_dir() else 'Источники'
    script = study / source_dir / (name + '.py')
    data = script.read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(data).hexdigest().upper() != digest:
        raise ValueError(f'Check version of {script} before adapting rig')
    return data.decode('utf-8')

# Keep the original metric dimensions and vertex paint functions. Insert joint
# boundaries while generating each body rather than bisecting a finished GLB.
base = source('maquette', '8B06CAA18864F7B99EE60DC0036245124587E81FA79E7951E0433248BB6D2A02')
heads = source('heads', 'ECD5A05438D5704D137D0C3BF0A55A1CBBB7387A7EA37C2DF5AA07BEF7D18AF1')
fit = source('fit', 'AC8C11A6BFEC7396073D115170402A618A668998DC30734721DC06D34B2E5AB0')
base = (base.replace('def body(k):','def body(k):\n    global part')
        .replace('        beam(hip,knee', '        part=joint("Thigh"+lr(side),hip)\n        beam(hip,knee')
        .replace('        beam(knee,ankle','        part=joint("Shin"+lr(side),knee,"Thigh"+lr(side))\n        beam(knee,ankle')
        .replace('        foot_ang=0','        part=joint("Foot"+lr(side),ankle,"Shin"+lr(side))\n        foot_ang=0')
        .replace('    belt=1.046','    part=joint("Chest",(0,0,.91))\n    belt=1.046')
        .replace('    a,b,c=V(a),V(b),V(c)', '    global part\n    a,b,c=V(a),V(b),V(c)')
        .replace('hem=[.684,.62,.282]','hem=[.684,.62,.365]')
        .replace('coat_depth=.335','coat_depth=.38')
        .replace('    d=c-b\n    beam(b,c', '    part=joint("Hand"+lr(a.x),b,"Arm"+lr(a.x))\n    d=c-b\n    beam(b,c'))
# The face sculpt and its head covering can be combined independently.
heads = (heads.replace('    headwear(k,hair,', '    hat(k,hair,')
         .replace('        # Single over-shoulder plait.', '        if role==5:return')
         .replace('        # Hammered brim', '        if role==5:headwear(1,hair,shade,pt);return\n        # Hammered brim'))
exec(compile(base, 'maquette.py', 'exec'))
exec(compile(heads, 'heads.py', 'exec'))
exec(compile('from mathutils.bvhtree import BVHTree\nfrom math import sqrt\ndef bake(obj):'+
             fit.split('def bake(obj):',1)[1].split('def tailors_dummy',1)[0], 'fit.py', 'exec'))

rig={}
def lr(x):
    return 'L' if x<0 else 'R'
def joint(name,point,parent=None):
    assert name not in rig
    rig[name]=(Part(), V(point), parent)
    return rig[name][0]

def export(name):
    bpy.ops.object.select_all(action='DESELECT')
    objects={}
    for key,(geo,loc,parent) in rig.items():
        assert geo.v and geo.f, (name,key)
        # One draw surface per animated part. Pigment alpha carries material.
        alpha=[1.,.86,.57,.17,.74,.92,.44]
        for face,category in zip(geo.f,geo.m):
            for i in face:
                geo.c[i]=geo.c[i][:3]+(alpha[category],)
        geo.m=[0]*len(geo.m)
        geo.v=[p-loc for p in geo.v]
        obj=geo.mesh(key,loc)
        if parent:
            obj.parent=objects[parent]
            obj.location=loc-rig[parent][1]
        objects[key]=obj
        # A small amount of baked occlusion, especially for fine assemblies.
        if key in ['Chest','Head','Pack','GearL','GearR']:
            channel=obj.data.color_attributes['Pigment'].data
            values=[a.color[3] for a in channel]
            bake(obj)
            for a,v in zip(channel,values): a.color[3]=v
        obj.select_set(True)
    bpy.context.view_layer.objects.active=objects['Chest']
    bpy.context.view_layer.update()
    result=bpy.ops.export_scene.gltf(filepath=str(dest/(name+'.glb')),export_format='GLB',use_selection=True,
        export_yup=True,export_vertex_color='ACTIVE',export_materials='EXPORT',export_animations=False,
        export_cameras=False,export_texcoords=False)
    assert 'FINISHED' in result
    for o in objects.values():
        bpy.data.objects.remove(o,do_unlink=True)
    rig.clear()

def hat(k,hair,shade,pt):
    if role==2:
        # Loose locks with an ochre scarf under the chin.
        egg((0,.036,1.699),(.113,.121,.113),'37271f',HAIR,22,12)
        for i in range(41):
            t=i*tau/41
            side=V((cos(t),sin(t),0))
            p=V((0,.056,1.814))
            lock([p,p+.073*side-Z*.008,p+.115*side-Z*.056,
                  p+.124*side-X*.024-Z*(.087+.088*(1.-sin(t))),
                  p+.13*side-X*.046-Z*(.108+.12*(1.-sin(t))+rng.random()*.018)],
                 .023,rng.choice(['251e19','412e22','33271c']),HAIR,7)
        for j in range(4):
            cable([(.132*cos(tau*i/32),.077+.143*sin(tau*i/32),
                1.461+j*.024+.021*sin(tau*i/32+j*.72)) for i in range(33)],.027,'c17c37',0,8)
    elif role==1:
        # An open iron cap with a swept red plait and cheek guards.
        egg((0,.031,1.644),(.11,.107,.136),'8f4529',HAIR,22,12)
        loft([(1.684,.116,.14),(1.701,.129,.15),(1.713,.122,.144),(1.773,.106,.12),
            (1.822,.058,.068),(1.83,.012,.014)],'777d80',2,22,(0,.07,0))
        loop((0,.07,1.699),X,Y,(.129,.15),.009,'c69f66',2,24,6)
        for s in (-1,1):
            box((.108*s,.093,1.643),(.022,.08,.113),'535e61',2,(12,0,0))
            for i in range(8):
                t=i/8
                lock([(s*.095,.135-t*.12,1.714),(s*.116,.11-t*.13,1.647),
                      (s*.109,.12-t*.14,1.583),(s*.126,.07-t*.1,1.503)],
                     .014,rng.choice(['954625','a7471d','75341b']),HAIR,7)
        for i in range(3):
            cable([(.132+.022*cos(j*.64+i*tau/3),-.018+.026*sin(j*.64+i*tau/3)+.011*j,
                    1.589-.011*j) for j in range(31)],.018,['994724','c6642b','78391d'][i],HAIR,8)
    else:
        headwear(k,hair,shade,pt)
        if role==5:
            for i in range(-10,11):
                x=.0075*i
                lock([(x,.173-.47*abs(x),1.593+.002*abs(i)),
                      (x,.209-.38*abs(x),1.542),
                      (x*.79,.219,1.479+.57*abs(x)),
                      (x*.52,.24,1.427+.8*abs(x)+rng.random()*.022)],
                     .014,'958c81',HAIR,7)

def change(geo,start,hue,group=None):
    color=rgb(hue)
    for i in range(start,len(geo.c)):
        c=geo.c[i]
        if group and not group(c):continue
        value=min(1.38,.49+max(c[:3])*4.)
        geo.c[i]=tuple(min(.99,channel*value) for channel in color)+(1.,)

def sword(p,length):
    d=V((.15,.84,.48)).normalized()
    m=d.to_track_quat('Z','Y').to_matrix()
    beam(p-d*.117,p+d*.12,.028,boot,1,8)
    egg(p-d*.12,(.044,.044,.044),brass,2,9,5)
    h=p+d*.103
    beam(h-m@Y*.16,h+m@Y*.16,.023,brass,2,7)
    loft([(0,.017,.05),(.058,.018,.056),(length*.83,.012,.034),(length,.001,.001)],
        'b3bec9',2,4,h,m,smooth=False)
    beam(h+m@X*.018,h+m@X*.013+d*length*.79,.004,'727783',2,5)

def disk(p):
    for t,c,r in [(.0,'473020',.40),(-.035,'387778',.389)]:
        band_x(p+X*t,r,.038,c,1,27)
    loop(p-X*.038,Y,Z,(.40,.40),.023,'c39b56',2,27,6)
    loop(p-X*.056,Y,Z,(.324,.324),.011,'b9bca1',2,27,6)
    egg(p-X*.067,(.115,.159,.159),'747b83',2,15,9)
    for i in range(10):
        q=p-X*.061+(Y*cos(tau*i/10)+Z*sin(tau*i/10))*.36
        rivet(q,brass,.019)

def sheath(s):
    # A marching sword hangs behind the right thigh clear of the leading scout.
    p=V((s*.286,.081,1.016))
    d=V((s*.117,-.69,-.713)).normalized()
    m=d.to_track_quat('Z','Y').to_matrix()
    length=.79 if role<2 else .492
    beam(p-d*.231,p,.026,boot,1,10)
    egg(p-d*.23,(.04,.04,.04),brass,2,9,5)
    beam(p-m@Y*.144,p+m@Y*.144,.018,brass,2,9)
    loft([(.012,.036,.059),(.07,.032,.054),(length-.09,.019,.036),
          (length-.033,.019,.032),(length,.015,.022)],leather,1,9,p,m,shape=.69)
    for t in [.026,.108,length-.052]:
        r=.064 if t<.16 else .042
        beam(p+d*(t-.011),p+d*(t+.011),r,brass,2)
    strap([(s*.176,.037,1.041),p+d*.067,p+d*.174,(s*.201,-.083,1.027)],.033,boot,1,Y)

def weapon(p,s):
    if s>0:
        if role<3:sword(p,.92 if role!=2 else .56)
        return
    if role==0:shield()
    if role==1:disk(p-X*.095)
    if role==2:sword(p,.44)
    if role==3:
        arc=[p+V((0,-.309*t*t,.855*t)) for t in (i/10 for i in range(-10,11))]
        cable(arc,.022,'ae7442',1,9)
        beam(arc[0],arc[-1],.004,'e1c994',0,5)
        for i in (0,5,9,11,15,19):beam(arc[i],arc[i+1],.026,brass,2)
    if role==4:staff()
    if role==5:
        beam(p-Z*.98,p+Z*.73,.031,'65422c',1,11)
        for t in (-.96,-.24,.17,.51,.64):beam(p+Z*t,p+Z*(t+.05),.042,brass,2)
        q=p+Z*.771
        loop(q,X,Z,(.151,.153),.023,brass,2,18)
        egg(q,(.065,.063,.101),'96f6c6',3,12,8)
        for i in (-1,1):
            beam(q+X*.105*i-Z*.105,q+X*.16*i+Z*.24,.021,'bc9a65',2,9,.004)
            cable([q+X*.14*i,q+X*.13*i-Y*.076-Z*.21,q+X*.22*i-Y*.083-Z*.31],.023,'6584aa')

def hero(index):
    global part,on_form,role
    role=index
    k=[0,0,1,1,2,2][role]
    on_form=True
    coat,_=body(k)
    on_form=False
    details(k)
    if role in [1,5]:
        change(part,0,'727879' if role==1 else '485c79',lambda c:c[2]>.012 and c[0]>.03 and c[0]<.16)
    if role==1:
        for i in range(6):
            z=.72+i*.045
            loop((0,0,z),X,Y,(.31-i*.013,.257-i*.016),.012,'677273',2,26,6)
    loft([(1.39,.159,.134),(1.52,.11,.102),(1.61,.086,.084)],'8e6e4a',0,16,(0,.07,0))
    n=len(part.v)
    clasp(wrap(k),1.)
    if role in [1,2,5]:
        change(part,n,{1:'22625e',2:'935f2e',5:'44607d'}[role],
            lambda c: max(c[:3])<.27)
    part=joint('Head',(0,.07,1.504),'Chest')
    face([0,1,0,1,2,0][role])
    if role==5:
        # Grey beard and a pale, weathered hood.
        for f,mi in zip(part.f,part.m):
            if mi in (0,5):
                for i in f:
                    if mi==0 or part.v[i].z<1.676:
                        part.c[i]=tuple(rgb('b8aa85' if mi==0 else 'a59d90'))+(1.,)
    if role<3:
        part=joint('Sheath',(0,0,1.03),'Chest')
        sheath(1)
        if role==2:sheath(-1)
    part=joint('Pack',(0,-.14,1.31),'Chest')
    pack([0,0,0,1,2,2][role])
    for s in (-1,1):
        a=V((s*(.237 if k==0 else .217),.058,1.35))
        b=V((s*.301,-.038,1.071))
        c=V((s*.343,.243,1.071))
        if s<0:
            c=V([(-.321,.152,1.035),(-.358,.18,1.11),(-.332,.217,1.033),
                 (-.388,.328,1.133),(-.449,.392,1.223),(-.431,.365,1.141)][role])
            if role in (3,4,5):b=V((-.331,.082,1.111))
        part=joint('Arm'+lr(s),a,'Chest')
        arm(a,b,c,coat,leather)
        if s<0 or role<3:
            part=joint('Gear'+lr(s),c,'Hand'+lr(s))
            weapon(c,s)
        if s>0:
            part=joint('Pick',c,'HandR')
            d=V((0,.47,.882))
            beam(c-d*.23,c+d*.92,.038,tan,1,10)
            q=c+d*.847
            box(q,(.142,.141,.182),'4d5358',2,(-28,0,0))
            for t in (-1,1):
                beam(q,q+V((0,.341*t,-.19*t))-.077*d,.079,'9fa8ad',2,9,.009)
    export(['radan','ruta','olesh','tala','veya','sava'][role])

for index in range(6):hero(index)

def beast(kind):
    """Hairless cave coursers. Flaring manes protect their necks. Bell carriers
    have vibrating cheek sacs and a paired corona to telegraph ranged attacks."""
    global part
    heavy=kind=='brute'
    bell=kind=='listener'
    hide,light,back,eye={
        'brute':('502f30','976049','321f27','ff9461'),
        'listener':('47514f','998f79','2d3136','9ee980'),
        'hound':('60443e','b47b50','362831','f46a30')}[kind]
    bone='ceb087'
    part=joint('Chest',(0,0,.66))
    deepen=.064 if heavy else 0
    # A continuous ribcage in the sagittal plane, narrower at the waist.
    profile=[(-.659,.035,.038,0,.694),(-.58,.198,.194,0,.719),
        (-.41,.224,.219,0,.723),(-.23,.16,.173,0,.742),(-.061,.142,.197,0,.719),
        (.149,.191,.28+deepen,0,.709),(.332,.235+deepen,.316+deepen,0,.71),
        (.473,.199,.252,0,.774),(.592,.181,.206,0,.853),(.707,.106,.166,0,.87)]
    loft([(y,w,h,u,-z) for y,w,h,u,z in profile],hide,0,14,basis=rot(-90,0,0),shape=.86)
    for i in range(10):
        p=V((0,-.52+i*.112,.877+.122*max(0.,(i-4)/5)+.047*cos(.57*i)))
        egg(p,(.082+.003*i,.113,.055+.006*i),back,1,10,5,(18,0,0))
    for s in (-1,1):
        # Tapered ridges around the neck. These remain legible on a 16 m field.
        for j in range(12):
            i=j%6
            p=V((s*(.179+.03*sin(i*.57)),.504-i*.071,.763+.16*(j//6)+.036*cos(i)))
            length=(.29 if heavy else .155)+.012*i
            d=V((.098*s,-length,.052+.041*(j//6)))
            beam(p,p+d,.082,light if j%3!=1 else back,1,7,.009,False)
        if heavy:
            for i in range(4):
                p=V((s*.19,.511-i*.14,.917))
                beam(p,p+V((s*.175,-.126,.276-i*.035)),.09,bone,1,7,.005)
        if bell:
            egg((s*.192,.536,.81),(.133,.14,.132),'ae5948',1,12,8)
            for i in range(4):
                p=V((s*.223,.542-i*.067,.87))
                q=p+V((s*(.21+.047*i),-.22,.39-i*.045))
                beam(p,q,.061,light,0,8,.014)
                egg(q,(.04,.04,.05),eye,3)
    part=joint('Head',(0,.611,.862),'Chest')
    egg((0,.738,.86),(.173,.243,.192),hide,1,16,9,(-16,0,0))
    egg((0,.825,.858),(.157,.187,.142),light,0,12,7,(-11,0,0))
    egg((0,.945,.794),(.11,.219,.095),hide,0,11,7,(-14,0,0))
    egg((0,1.121,.755),(.086,.065,.062),'221e21',1,10,6)
    egg((0,.952,.692),(.088,.185,.049),'301921',1,11,6,(-13,0,0))
    for s in (-1,1):
        p=V((s*.137,.881,.894))
        egg(p,(.033,.067,.042),back,1,10,6)
        egg(p+V((s*.017,.025,.001)),(.027,.047,.024),eye,3,10,6,(0,0,-s*18))
        beam((s*.083,.717,.977),(s*.214,.596,1.23 if bell else 1.15),.087,back,1,8,.012)
        beam((s*.141,.641,.812),(s*.213,.433,.701),.087,light,1,9,.006)
        for i in range(6):
            p=V((s*(.092-.004*i),.934+i*.032,.753-i*.011))
            beam(p,p+V((s*.009,.019,-.046-(.092 if i==4 else .0))),.017,bone,1,6,.001)
    part=joint('Jaw',(0,.832,.71),'Head')
    egg((0,.948,.666),(.075,.187,.034),light,0,11,5,(-13,0,0))
    for s in (-1,1):
        p=V((s*.066,1.027,.641))
        beam(p,p+V((s*.026,.071,.101)),.025,bone,1,7,.001)
    part=joint('Tail',(0,-.521,.793),'Chest')
    lock([(0,-.498,.77),(0,-.706,.828),(.033,-.941,.661),
        (.082,-1.15,.571),(.101,-1.31,.642)],.081,back,1,9,4,.83,.094)
    for s in (-1,1):
        for fore in [False,True]:
            a,b,c=(V((.141*s,.343,.76)),V((.187*s,.25,.43)),V((.157*s,.404,.119))) if fore else (
                V((.145*s,-.41,.703)),V((.18*s,-.25,.426)),V((.147*s,-.521,.248)))
            name=('Arm' if fore else 'Thigh')+lr(s)
            part=joint(name,a,'Chest' if fore else None)
            width=.115 if fore else .158
            egg(a,(width,width*1.11,width*1.49),hide,0,12,6)
            beam(a,b,width*1.014,hide,0,10,.072,True)
            egg(b,(.079,.077,.081),back,1,10,5)
            part=joint(('Hand' if fore else 'Shin')+lr(s),b,name)
            beam(b,c,.074,hide,0,11,.041)
            if not fore:
                egg(c,(.058,.064,.05),back,1,9,5)
                d=c+V((0,.088,-.147))
                beam(c,d,.047,back,1,9,.034)
                c=d
            egg(c,(.061,.072,.062),hide,0,9,5)
            for i in [-1,0,1]:
                p=V((c.x+.043*i,c.y+.047,.054))
                egg(p,(.029,.079,.047),back,1,8,4)
                beam(p,p+V((0,.097,-.037)),.019,bone,1,6,.003)
    export(kind)

for category in ['hound','listener','brute']:beast(category)
