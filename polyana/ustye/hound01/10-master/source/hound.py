"""M2-1. Parametric cage, in millimetres. Blender 5.2, see README."""
from math import sin, cos, pi, tau, exp, sqrt, radians
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
out = Path(args[0]).resolve()
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
palette = dict(Skin='77484a', SkinDark='452d31', Nose='312126', Mouth='4b2224',
               Tongue='ab5251', Tooth='f1d6ac', Claw='d1ac7d', EyeBlack='170f11',
               Iris='fc921b', Glint='fff8cc', HornGold='e49d4c', HornLight='ebbe7c',
               HornDark='bb7437', RidgeSkin='865456', Pad='4e3338', Lip='3c2226',
               EarInside='482a30', Gum='8e403d', Fang='ffe2b7', Brow='e8a052')
mats = {}
for k,v in palette.items():
    m = bpy.data.materials.new(k)
    rgb = [(int(v[i:i+2],16)/255)**2.2 for i in (0,2,4)]
    m.diffuse_color = (*rgb,1)
    m.roughness = .33 if k in ('Nose','Tooth','Fang','EyeBlack','Iris','Glint') else .61
    mats[k]=m

def sp(x,p=1):
    return abs(x)**p * (1 if x >= 0 else -1)

def bump(x,x0,s):
    return exp(-((x-x0)/s)**2)

def cross(n,p=1):
    return [(sp(sin(i*tau/n),p),-sp(cos(i*tau/n),p)) for i in range(n)]

def mirror_half(a):
    return a+[(-x,y) for x,y in a[-2:0:-1]]

class Mesh:
    def __init__(self,name):
        self.name=name
        self.v=[]; self.f=[]; self.uv=[]; self.mat=[]
    def add(self,rings,material):
        n = len(rings[0]); end=len(rings)-1
        start=len(self.v)
        assert all(len(r)==n for r in rings)
        for r in rings: self.v.extend(r)
        # Index-space UV conveys direction to the shader. Caps are independent disks.
        def face(ids,coords,i,j):
            self.f.append(tuple(start+k for k in ids))
            self.uv.extend(coords)
            self.mat.append(material(i,j) if callable(material) else material)
        for i in range(end):
            for j in range(n):
                a=i*n+j; b=i*n+(j+1)%n
                u,v=j/n,i/end
                U,V=(j+1)/n,(i+1)/end
                face((a,b,b+n,a+n),[(u,v),(U,v),(U,V),(u,V)],i,j)
        for i in (0,end):
            ids=list(range(n))
            if i==0: ids.reverse()
            rad=.08
            face([i*n+j for j in ids],[(.5+rad*sin(tau*j/n),(1.2 if i else -.2)+rad*cos(tau*j/n)) for j in ids],i,0)
    def finish(self):
        data = bpy.data.meshes.new(self.name)
        data.from_pydata((np.array(self.v)*.001).tolist(),[],self.f)
        data.update()
        o=bpy.data.objects.new(self.name,data)
        sc.collection.objects.link(o)
        ix={name:i for i,name in enumerate(dict.fromkeys(self.mat))}
        for name in ix: data.materials.append(mats[name])
        data.polygons.foreach_set('material_index',np.array([ix[k] for k in self.mat],dtype='i'))
        data.polygons.foreach_set('use_smooth',np.ones(len(self.mat),dtype=bool))
        uv = data.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv',np.asarray(self.uv,dtype='f').ravel())
        import bmesh
        bm=bmesh.new(); bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(data); bm.free()
        data.update()
        if self.name.startswith(('Paw','Fore','Hind')):
            vg = o.vertex_groups.new(name='Sole')
            vg.add([v.index for v in data.vertices if abs(v.co.z)<.000001],1,'REPLACE')
        print(self.name, 'tri',sum(len(p.vertices)-2 for p in data.polygons),flush=True)
        return o

def loft(m,rows,mat='Skin',n=16,p=1,s=1,axis='y',shape=None,fn=None):
    """Rows: x,y,z center; x radius; minor radius; optional rotation about longitudinal axis."""
    rings=[]
    for i,row in enumerate(rows):
        x,y,z,w,h,*extra=row
        a=radians(extra[0] if extra else 0)
        ring=[]
        for j,(u,v) in enumerate(shape or cross(n,p)):
            U=u*w*cos(a)-v*h*sin(a)
            V=u*w*sin(a)+v*h*cos(a)
            if axis=='y': q=x+U,y,z+V
            elif axis=='z': q=x+U,y+V,z
            elif axis=='x': q=x,y+U,z+V
            if fn: q=fn(i,j,u,v,*q)
            ring.append((q[0]*s,q[1],q[2]))
        rings.append(ring)
    m.add(rings,mat)

def axial(m,rows,mat='Skin',**kw):
    loft(m,[(0,y,(b+t)/2,w,(t-b)/2) for y,w,b,t in rows],mat,**kw)

def mix(a,b,t):
    return a+(b-a)*t

def ease(a,b,x):
    t=max(0,min(1,(x-a)/(b-a)))
    return t*t*(3-2*t)

cheeks=[]
def dome(y,z):
    # Lateral extent of the cheek under the eyelid.
    result=[]
    for ring in cheeks:
        if ring[0][1]<730: continue
        yz=np.array(ring[:len(ring)//2+1])
        result.append((yz[0,1],np.interp(z,yz[:,2],yz[:,0])))
    xs,ys=zip(*result)
    return float(np.interp(y,xs,ys))

def body():
    m=Mesh('Body')
    rows=[
        (-1160,1.8,1047,1051),(-1157,3.8,1044,1052),(-1145,7,1032,1047),(-1115,12,1015,1040),
        (-1070,15,993,1024),(-1015,18,968,1005),(-960,22,942,986),
        (-898,26,915,966),(-835,30,893,952),(-770,35,866,940),
        (-717,40,843,930),(-663,46,822,922),(-616,53,798,915),
        (-582,64,773,916),(-559,84,731,924),(-533,111,674,938),
        (-497,133,639,953),(-445,147,620,965),(-397,148,621,970),
        (-341,144,632,969),(-284,128,647,959),(-224,115,657,949),
        (-166,107,661,943),(-112,107,657,943),(-57,115,643,949),
        (-5,130,617,959),(58,149,571,978),(119,174,525,997),
        (176,188,491,1012),(233,198,469,1026),(276,202,460,1035),
        (318,195,460,1040),(363,192,467,1038),(411,179,487,1030),
        (454,166,517,1018),(502,155,552,1006),(545,145,593,990),
        (590,132,632,975),(632,125,647,954),(663,120,654,937),
        (690,115,656,925),(715,114,657,917),(735,116,658,915),
        (750,119,657,918),(766,121,657,918),(780,120,663,916),
        (794,115,675,912),(808,111,694,905),(820,107,711,898),
        (832,103,726,893),(844,99,733,886),(852,96,735,881),
        (860,92,735,874),(868,89,733,867),(876,86,730,860),
        (884,82,727,851),(892,79,724,842),(900,76,721,835),
        (910,74,717,827),(922,72,712,820),(937,71,706,814),
        (957,69,698,806),(971,68,693,801),(986,67,687,798),
        (1000,66,682,793),(1013,65,677,789),(1025,62,675,784),
        (1037,57,675,779),(1049,49,680,777),(1060,41,684,774),
        (1068,34,692,762),(1073,25,704,750),(1076,14,712,743)]
    # A continuous path from tail through neck and face, with denser eye/lip flow.
    profile=mirror_half([(0,-1),(.23,-.997),(.46,-.985),(.62,-.955),(.75,-.911),
            (.811,-.846),(.84,-.787),(.865,-.728),(.945,-.574),(.994,-.379),
            (1,-.221),(.976,-.054),(.946,.064),(.921,.162),(.887,.259),(.836,.382),
            (.744,.56),(.632,.738),(.488,.862),(.263,.975),(0,1)])
    regular=cross(len(profile),.961)
    cheeks.clear()
    for i,(y,w,bot,top) in enumerate(rows):
        f=ease(659,819,y)
        ring=[]
        for (u,v),(us,vs) in zip(regular,profile):
            u=mix(u,us,f); v=mix(v,vs,f)
            z=mix(bot,top,.5+.5*v)
            x=u*w
            sign=1 if u>=0 else -1
            r=0
            # Chest keel and pectoral groove
            r+=17*bump(v,.49,.39)*bump(y,320,290)-14*bump(v,-.54,.42)*bump(y,359,237)
            r+=8*bump(y,122+v*80,48)*bump(v,-.17,.54)
            r+=7*bump(y,29+v*121,52)*bump(v,-.31,.45)
            r-=6*bump(y,-73+v*91,50)*bump(v,-.30,.42)
            r+=4*bump(y,-148,131)*bump(v,.32+.0009*(y+140),.17)
            # M. cleidocephalicus and throat tension
            r+=13*bump(y,533,169)*bump(z,743+.42*(y-500),58)
            r-=7*bump(y,556,145)*bump(z,686+.42*(y-500),32)
            r+=7*bump(y,573,112)*bump(z,844+.24*(y-500),47)
            r-=6*bump(y,702,56)*bump(v,-.32,.48)
            # Jaw hinge, cheekbone, snarl crease and orbital fossa
            r+=14.8*bump(y,784,40)*bump(z,739+.44*(y-784),49)
            r-=4.6*bump(y,821,39)*bump(z,731+.50*(y-821),15)
            r+=10.8*bump(y,824,41)*bump(z,785-.18*(y-821),22)
            r-=13*bump(y,867,34)*bump(z,813-.27*(y-867),16)
            r+=6.9*bump(y,870,41)*bump(z,832-.34*(y-867),15)
            r+=3.8*bump(y,892,31)*bump(z,799-.54*(y-867),22)
            r-=4.2*bump(y,934,49)*bump(v,.19,.28)
            r+=3.1*bump(y,981,52)*bump(v,-.41,.33)
            r+=3*bump(y,1018,25)*bump(v,-.68,.22)
            x+=r*u
            z-=5*bump(u,0,.14)*bump(v,-1,.18)*bump(y,405,97)
            z-=4*bump(u,0,.18)*bump(v,1,.2)*bump(y,914,115)
            # Lower rim surrounds the canine root and darkens inside.
            z-=4*bump(v,-.92,.17)*bump(y,1022,30)
            z+=12*bump(v,-1,.045)*bump(y,935,133)*bump(u,0,.55)
            x-=sign*4*bump(v,-.6,.6)*bump(y,1070,11)*bump(abs(u),.4,.33)
            ring.append((x,y,z))
        cheeks.append(ring)
    def shade(i,j):
        d=min(j,len(profile)-1-j)
        return ('Mouth' if d<3 else 'Lip') if rows[i][0]>=820 and d<5 else 'Skin'
    m.add(cheeks,shade)
    m.finish()
    m=Mesh('Ridge')
    shape=mirror_half([(0,-1.47),(.39,-.96),(.79,-.56),(.98,-.19),(1,.05),
                       (.95,.19),(.73,.38),(.26,.66),(.07,1.08),(0,1.10)])
    # Alternating roots and blunt backward points; profile follows the arch of the loins.
    for k,(y,z,w,L,a) in enumerate([(235,1024,59,100,-3),(143,1002,62,107,6),(49,976,54,102,3),
            (-39,953,51,110,-6),(-128,938,47,105,-4),(-216,947,44,101,2),
            (-303,960,52,100,6),(-389,970,49,94,1),(-468,952,43,91,-5),(-535,921,36,77,6)]):
        slope=.22 if k<4 else -.119 if k<8 else .38
        rows=[(sin(k*3.4)*3,y-t*L,z-t*L*slope+dz,w*fac,h,a) for t,dz,fac,h in
            [(-.39,-12,.34,11),(-.295,-7,.69,20),(-.16,-2,.77,24),(.08,4,.93,27),
             (.28,11,1,25),(.34,14,.96,24),(.41,16,.87,22),(.64,23,.44,16),(.74,27,.22,10),(.82,33,.05,3)]]
        def facet(i,j,u,v,X,Y,Z):
            q=ease(0,7,i)
            Z+=q*(6*sin(k*2.7+.3)+3.6*bump(u,0,.2)*v)
            X+=q*3.1*sin(k*4.8)
            X-=q*bump(i,5,.9)*bump(u,1 if k%2 else -1,.31)*(6 if k in (3,6) else 2)*sp(u)
            return X,Y,Z
        loft(m,rows,'RidgeSkin',shape=shape,fn=facet)
    m.finish()

def limb(s,side,front):
    if front:
        rows=[(137,285,984,22,38),(137,300,955,52,80),(143,322,914,75,116),
              (153,351,860,87,146),(164,377,802,95,167),(169,397,752,101,167),
              (174,399,700,99,160),(178,384,655,94,152),(180,356,611,87,146),
              (177,319,570,80,138),(174,290,538,73,125),(172,264,509,65,112),
              (170,254,479,60,101),(169,252,455,56,89),(168,258,429,55,78),
              (168,274,396,54,76),(166,297,355,51,70),(165,321,317,46,61),
              (163,347,274,39,52),(161,373,233,35,41),(159,392,198,35,37),
              (158,404,178,38,38),(158,407,163,40,39),(158,407,145,39,38),
              (158,411,119,38,38),(158,419,93,42,45),(158,431,67,48,54),
              (158,439,46,44,55),(158,444,28,30,36)]
        name='Fore'
    else:
        rows=[(67,-396,953,19,51),(84,-396,940,36,83),(101,-396,913,62,107),(119,-401,875,83,133),
              (126,-398,835,98,153),(131,-388,790,107,166),(134,-377,743,114,176),
              (137,-361,699,115,177),(141,-339,652,111,173),(147,-312,604,101,163),
              (152,-286,563,91,148),(154,-273,530,82,132),(155,-277,502,73,119),
              (154,-299,472,67,119),(154,-326,448,61,124),(153,-366,423,56,118),
              (152,-403,394,50,106),(152,-449,365,44,86),(151,-493,338,39,69),
              (151,-518,315,38,60),(151,-530,300,39,54),(151,-533,282,40,49),
              (150,-531,264,36,43),(150,-524,240,32,36),(150,-513,207,31,34),
              (150,-503,177,30,33),(150,-491,140,31,35),(150,-481,113,36,40),
              (150,-472,87,42,43),(150,-462,62,47,51),(150,-454,31,31,37)]
        name='Hind'
    m=Mesh(name+side)
    # Palm joins the carpus without a seam. The central pad meets the ground.
    x,y=(158,438) if front else (150,-463)
    ar=1 if front else .94
    rows=rows[:-3]+[(x,y+dy,z,w*ar,h) for dy,z,w,h in
        [(-12,82,48,48),(-5,70,53,54),(1,58,59,61),(3,43,61,64),
         (3,30,57,59),(1,18,53,51),(-1,11,48,43),(-3,4,43,38),
         (-3,0,36,32),(-3,0,23,21)]]
    def shape(i,j,u,v,X,Y,Z):
        # The largest volumes have long oblique axes. Narrow channels between
        # them run into the scapular spine, the ulna and the Achilles tendon.
        z=Z
        if front:
            a=.57-1.42*(z-645)/320
            r=13*bump(v,a,.36)*bump(z,747,129)
            r+=9*bump(v,a+.48,.24)*bump(z,673,149)
            r-=10*bump(v,a+.28,.18)*bump(z,705,104)
            r+=9*bump(v,-.37+(z-653)*.002,.38)*bump(z,640,113)
            r-=9*bump(v,-.72,.23)*bump(z,701,105)
            r-=4*bump(v,.25,.25)*bump(z,527,34)
            r+=8*bump(v,.46+(z-385)*.001,.34)*bump(z,392,92)
            r-=4.3*bump(v,.07,.19)*bump(z,374,88)
            r+=5.5*bump(v,-.34,.32)*bump(z,410,73)
            r+=3.8*bump(v,.54,.27)*bump(z,220,86)
            r-=3.2*bump(v,-.41,.2)*bump(z,270,77)
            r+=3.1*bump(v,-.27,.28)*bump(z,169,18)
            Y+=v*(19*bump(v,-1,.29)*bump(z,462,28)-21*bump(v,1,.4)*bump(z,483,44))
            Y+=v*(8*bump(z,635,119)*bump(v,-1,.24)+9*bump(z,709,55)*bump(v,1,.39))
            Y+=v*(-9*bump(z,291,80)+8*bump(z,159,17))
        else:
            a=.42-(z-646)*.002
            r=11*bump(v,a,.33)*bump(z,664,151)
            r-=13*bump(v,a-.44,.21)*bump(z,672,153)
            r+=12*bump(v,a-.80,.34)*bump(z,699,131)
            r+=6*bump(v,.62,.22)*bump(z,527,57)
            r-=7*bump(v,.75,.19)*bump(z,666,90)
            r+=7*bump(v,-.68,.22)*bump(z,463,69)
            r-=4*bump(v,-.35,.17)*bump(z,422,56)
            r+=7*bump(v,.23,.42)*bump(z,417,56)
            r+=3*bump(v,-.42,.25)*bump(z,246,94)
            r-=3*bump(v,-.11,.22)*bump(z,203,62)
            r+=4*bump(v,.56,.27)*bump(z,234,98)
            Y+=v*(11*bump(v,1,.34)*bump(z,517,32)+9*bump(z,768,67)*bump(v,-1,.35))
            Y+=v*(-27*bump(z,454,44)-11*bump(z,358,37)+8*bump(z,311,18))
            Y+=v*(-4*bump(z,187,59))
        X+=r*max(0,u)+.27*r*min(0,u)
        X-=bump(z,915 if front else 890,69)*bump(u,-.24,.94)*20
        X+=8.7*bump(z,472 if front else 507,45)*bump(u,-.76,.46)
        if z<135:
            # Three extensor bundles lead into three independently shaped digits.
            Y+=5.8*bump(z,86,37)*bump(v,1,.38)*cos(3*pi*u)
            Y+=7.7*bump(z,7,10)*bump(v,-1,.4)*(bump(u,0,.33)-.6)
            X+=u*4*bump(z,54,24)
        return X,Y,Z
    def shade(i,j):
        z=rows[i][2]
        return 'Pad' if z<=18 else 'Skin'
    loft(m,rows,shade,n=28,p=.936,s=s,axis='z',fn=shape)
    m.finish()
    paw=Mesh('Paw'+name+side)
    def floor(i,j,u,v,X,Y,Z):
        return X,Y,max(0,Z)
    for k in (-1,0,1):
        cx=x+k*(42 if front else 39)
        cy=y-(17 if k>0 else 10 if k<0 else 0)-(0 if front else 3)
        loft(paw,[(cx+shift*k,cy+dy,z,w*ar,h) for dy,z,w,h,shift in
            [(-12,65,11,17,-16),(5,57,18,23,-9),(23,49,21,28,-5),(40,47,23,32,-1),
             (52,44,25,36,1),(67,38,26,34,2),(79,35,23,31,3),(87,34,22,25,3),
             (94,34,17,19,3),(96,35,11,13,3)]],
             'SkinDark',s=s,n=14,p=.87,fn=floor)
        loft(paw,[(cx+2*k,cy+dy,z,w*ar,h) for dy,z,w,h in
             [(25,13,8,7),(38,12,16,11),(54,11,22,15),(69,11,22,14),
              (79,13,18,11),(84,15,12,7)]],'Pad',s=s,n=12,p=.75,fn=floor)
        loft(paw,[(cx+(2+dx)*k,cy+dy,z,w*ar,h) for dy,z,w,h,dx in
             [(79,37,11,13,0),(90,36,15,17,0),(97,35,14,16,0),(106,31,12,13,1),
              (115,24,8,10,2),(122,14,4,6,3),(126,5,1,1,4)]],
             'Claw',s=s,n=10,p=.87)
    paw.finish()

def blades(s,side):
    m=Mesh('Plate'+side)
    # Keratin crest with a concave underside and an offset, slightly chipped keel.
    shape=[(-.98,-.10),(-.83,-.27),(-.62,-.54),(-.33,-.77),(.04,-1.34),
           (.38,-.74),(.70,-.31),(.92,-.13),(1,-.05),(1,.016),
           (.93,.13),(.81,.196),(.62,.31),(.34,.62),(.21,.89),(.18,1.08),
           (.14,1.10),(.08,.98),(-.31,.53),(-.71,.32),(-.9,.15),(-1,.03)]
    blades=[
      ('HornGold',[(117,636,899,2,2,41),(120,618,904,12,11,43),
         (120,571,918,35,27,42),(118,529,938,50,37,42),(116,502,952,57,41,40),
         (117,482,963,57,49,39),(118,464,982,63,51,39),(118,454,997,73,53,39),
         (119,447,1001,74,52,39),(121,439,1005,73,50,38),(129,391,1024,73,45,34),
         (139,358,1034,72,41,32),(143,347,1038,71,41,31),(147,334,1041,70,39,29),
         (149,296,1051,65,33,26),(153,243,1065,56,30,22),(155,208,1073,45,24,21),
         (151,169,1081,30,17,18),(144,137,1087,17,10,17),(134,103,1093,5,4,16),(132,93,1094,1,1,16)]),
      ('HornLight',[(213,507,841,2,2,69),(215,482,854,21,15,67),(216,456,865,32,28,66),
         (217,422,889,44,41,65),(221,398,901,52,43,64),(226,368,913,56,42,63),
         (229,347,924,59,39,60),(234,318,935,58,35,58),(239,288,948,52,32,56),
         (242,262,955,53,26,54),(244,241,960,53,24,51),(245,227,963,54,24,49),
         (243,209,969,49,22,47),(241,174,980,42,20,45),(241,141,987,33,16,42),
         (238,108,994,20,11,41),(235,79,1000,9,6,38),(232,58,1003,1,1,37)]),
      ('HornDark',[(194,590,752,2,2,73),(197,571,760,12,8,74),(208,532,778,30,24,78),
         (219,495,787,42,34,81),(231,455,803,52,39,82),(239,427,813,58,43,83),
         (243,411,814,65,44,83),(246,405,815,71,42,84),(249,398,817,70,42,84),
         (257,345,835,64,40,83),(260,304,846,59,32,82),(256,273,855,53,25,81),
         (250,252,858,50,21,82),(246,239,863,43,19,80),(239,222,867,41,16,78),
         (232,196,875,33,14,76),(224,157,888,18,11,74),(215,107,900,1,1,73)])]
    for k,(mat,rows) in enumerate(blades):
        def facets(i,j,u,v,x,y,z):
            c=.21*sin(.015*y+1.6*k)
            # Uneven lamina and bevel. One notch per exposed edge, deeper on the right.
            xl,yl,zl,w,h,a=rows[i]
            angle=radians(-a)
            notch=(12 if s==1 else 6)*bump(y,[347,227,239][k],8)
            notch+=4*bump(y,409-k*31,12)
            U=(c*w*.43*bump(u,.18,.42))-notch*bump(u,1,.25)
            V=-min(h*.32,7)*bump(u,-.41,.4)*bump(v,.41,.42)
            V+=.12*h*sin(y*.034+.36*k)*bump(u,.17,.19)
            V+=.095*h*bump(u,.17,.14)*bump(v,1,.28)
            if k==2:
                # The free edge stands proud through the forward swing of the humerus.
                x+=bump(y,506,105)*35+9*bump(y,375,130)
                U*=.9
                V-=bump(y,454,89)*bump(v,-1.34,.47)*41
            if k==1:
                x+=bump(y,389,163)*14
                V-=bump(y,361,98)*bump(v,-1.34,.39)*26
            if k==0:
                x+=14*bump(y,600,81)
                z+=11*ease(343,93,y)**2
                V-=bump(y,432,122)*bump(v,-1.34,.48)*21
            return x+U*cos(angle)-V*sin(angle),y,z+U*sin(angle)+V*cos(angle)
        loft(m,[(x,y,z,w,h,-a) for x,y,z,w,h,a in rows],mat,shape=shape,s=s,fn=facets)
    m.finish()
    m=Mesh('Ear'+side)
    shape=[(-1,0),(-.8,-.52),(-.32,-.90),(.31,-1),(.72,-.8),(.96,-.41),
           (1,-.14),(.83,.03),(.4,-.14),(.16,.06),(.19,.42),(.51,.81),
           (.54,.96),(.29,1.08),(-.39,.96),(-.76,.58)]
    loft(m,[(67,815,851,7,9),(72,807,851,14,20),(79,797,854,21,30),(88,779,865,27,40),(91,757,884,30,46),
            (93,727,900,31,49),(97,683,929,27,44),(99,638,960,22,35),
            (104,598,990,15,25),(106,548,1022,8,11),(108,514,1042,2,2)],
          lambda i,j:'EarInside' if 7<=j<=11 and i>1 else ('SkinDark' if i>0 else 'Skin'),s=s,shape=shape)
    m.finish()

def nose(h):
    # Convex nasal plane, folded lateral alae with recessed apertures.
    shape=mirror_half([(0,-.96),(.22,-.91),(.42,-.75),(.67,-.63),(.89,-.42),
         (.985,-.16),(1,.19),(.95,.58),(.79,.81),(.56,.94),(.31,.98),(0,.93)])
    rows=[(0,1036,751,27,25),(0,1046,749,41,31),(0,1055,748,46,34),
          (0,1064,748,46,33),(0,1073,747,43,32),(0,1078,747,38,30),
          (0,1081,747,32,28),(0,1083,747,27,26),(0,1085,747,22,22),
          (0,1087,747,17,18),(0,1088,747,12,14),(0,1089,747,7,9),(0,1090,747,2,4)]
    def shape_nose(i,j,u,v,x,y,z):
        y+=.18*(z-747)*ease(1040,1060,y)
        y-=4.6*bump(x,0,3.8)*ease(754,735,z)
        y-=6.9*bump(abs(x),21,9)*bump(z,747,8)*ease(1065,1078,y)
        return x,min(y,1090),z
    loft(h,rows,'Nose',shape=shape,fn=shape_nose)
    for s in (-1,1):
        # Paisley shaped crease between lateral wing and central cartilage.
        loft(h,[(40,1066,751,1,1),(33,1075,752,4,4),(27,1080,750,5,7),
                (23,1081,747,5,9),(20,1081,744,5,9),(18,1082,741,5,7),(14,1085,738,1,1)],
             'EyeBlack',s=s,n=10,axis='x')
        loft(h,[(40,1064,755,1,1),(34,1072,757,4,4),(27,1080,758,4,5),
                (19,1085,756,4,5),(14,1087,752,3,5),(11,1087,745,2,4),(10,1087,741,1,1)],
             'Nose',s=s,n=10,axis='x')

def sockets(h,s):
    # The compressed upper eyelid runs in front of the orbital fold.
    lid=[(823,830,829,1),(831,829,826,4),(838,828,820,5),(846,824,811,7),
         (854,821,805,8),(862,818,801,8),(869,814,800,7),(876,811,799,6),
         (883,806,800,5),(891,801,798,3),(895,798,797,1)]
    for upper in (True,False):
        rows=[]
        for y,zt,zb,r in lid:
            z=zt+.59*r if upper else zb-.85*r
            x=dome(y,z)
            rows.append((x-.66*r,y,z,1.50*r,1.15*r))
        loft(h,rows,'Skin' if upper else 'SkinDark',s=s,n=10)
    rows=[]
    for y,zt,zb,r in lid:
        z=.5*(zt+zb)
        # Exposed eye surface is slightly shallower than both lids.
        x=dome(y,z)
        rows.append((x-.6,y,z,1.07*r,r*.36+.5*(zt-zb)))
    loft(h,rows,'EyeBlack',s=s,n=14,p=.87)
    def eye_x(y,z):
        Y=[q[1] for q in rows]
        x,cz,w,h=[float(np.interp(y,Y,[q[j] for q in rows])) for j in (0,2,3,4)]
        return x+w*sqrt(max(.00,1-((z-cz)/h)**2))
    def iris(mat,y0,ry,z0,rz,offset):
        def conv(i,j,u,v,x,y,z):
            return eye_x(y,z)+x+offset,y,z
        loft(h,[(t*1.35,y0,z0,r*ry,r*rz) for t,r in
                [(-.98,.4),(-.69,.84),(0,1),(.72,.72),(.95,.33),(.999,.08)]],
             mat,s=s,n=14,axis='x',fn=conv)
    iris('Iris',866,10.4,810,9.3,.51)
    iris('EyeBlack',869,4.6,811,7.8,1.76)
    iris('Glint',864.2,2.1,814,2.1,2.44)
    # Low brow tabs dip toward the apex of the muzzle.
    shape=[(-1,-.2),(-.61,-.77),(.35,-.84),(.94,-.44),(1,-.02),
           (.88,.32),(.39,.75),(.08,1),(-.69,.57),(-.98,.13)]
    loft(h,[(27,935,819,4,4,-21),(33,928,826,16,8,-21),(37,916,831,25,11,-22),
        (40,890,847,34,14,-26),(44,867,864,39,16,-31),
        (50,840,884,39,17,-31),(52,835,887,40,17,-30),(52,829,888,32,15,-26),
        (54,807,901,16,11,-24),(53,780,917,1.8,1.8,-19)],
        'Brow',s=s,shape=shape)

def face():
    h=Mesh('Head'); a=Mesh('Jaw')
    nose(h)
    axial(a,[(700,20,696,742),(727,45,674,755),(750,60,659,764),(775,73,650,767),(793,81,646,763),(808,85,644,753),(821,83,644,744),
             (838,76,642,732),(852,69,641,719),(869,63,640,710),(885,58,638,702),(905,54,635,694),(921,50,631,687),(944,43,624,677),(962,39,618,668),
             (983,35,612,660),(1003,34,607,656),(1017,34,603,654),(1031,33,602,651),(1041,30,608,648),(1050,23,617,646),(1055,12,625,639)],
          lambda i,j:'Mouth' if 7<=j<=12 else ('Lip' if 5<=j<=14 else 'Skin'),n=20,p=.78)
    axial(a,[(784,53,695,743),(807,58,691,754),(825,53,686,746),(844,44,682,727),(862,38,681,717),(894,33,678,704),
             (945,29,658,681),(986,24,641,665),(1023,16,638,657),(1033,9,641,651)],'Tongue',n=14,p=.8)
    for s in (-1,1):
        loft(h,[(43,1026,704,16,19),(45,1025,688,17,22),(46,1024,679,17,23),
                (47,1021,661,15,20),(48,1014,638,12,16),(46,1002,614,9,11),
                (46,988,593,5,6),(46,976,581,1,1)],'Fang',n=14,s=s,axis='z')
        for k in range(5):
            y=883+30*k; z=698-14*k; x=43-5*k
            r=(9,10,8,8,9)[k]
            loft(a,[(x,y,z-4,r,r*1.3),(x,y,z+6,r*.92,r),(x,y-3,z+13,r*.65,r*.75),(x,y-9,z+r*2.7,.9,1)],'Tooth',axis='z',s=s,n=8)
        for k in range(3):
            y=904+29*k; z=731-13*k; x=45-3*k
            loft(h,[(x,y,z,9,12),(x,y,z-14,8,10),(x,y-7,z-29,1,2)],'Tooth',axis='z',s=s,n=8)
        for k in (0,1,2):
            x=4+8*k; y=1053-1.6*k; z=691-1*k
            loft(h,[(x,y,z,5,6),(x,y,z-9,5,6),(x,y,z-17,2,3)],'Tooth',axis='z',s=s,n=8)
            loft(a,[(x,y-14,z-51,5,6),(x,y-13,z-42,5,6),(x,y-10,z-35+k*3,2,3)],'Tooth',axis='z',s=s,n=8)
        sockets(h,s)
    h.finish(); a.finish()

body()
for sign,side in [(-1,'.L'),(1,'.R')]:
    limb(sign,side,True); limb(sign,side,False); blades(sign,side)
face()
print('TOTAL',sum(len(o.data.loop_triangles) for o in sc.objects))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Hound.blend'),compress=True)
