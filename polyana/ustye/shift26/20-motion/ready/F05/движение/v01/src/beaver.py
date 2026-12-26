"""F05. Adult, removable support and two kits, all meshes independently switchable."""
from surface import *
from crab import wave,around,xf,smooth,point,hinge,M
from mathutils.bvhtree import BVHTree as BVH

class Beaver:
    def __init__(self,id):
        self.id=id
        self.clips={id+'_Wait':48,id+'_Turn':72,id+'_Slap':48}
        self.bones={
            'root':(V((0,0,0)),V((0,.12,0)),None),
            'body':(V((0,.25,.255)),V((0,-.203,.258)),'root'),
            'head':(V((0,-.203,.258)),V((0,-.561,.218)),'body'),
            'tail':(V((0,.494,.212)),V((0,1.09,.035)),'body'),
            'basket':(V((0,.08,.53)),V((0,-.042,.53)),'body')}
        self.limbs={}
        for s,side in [(-1,'R'),(1,'L')]:
            for front in (True,False):
                k=side+('1' if front else '2')
                a=V((s*.139,-.223,.248)) if front else V((s*.178,.267,.283))
                d=V((s*.142,-.28,0)) if front else V((s*.197,.28,0))
                c=d+V((0,.026,.052)) if front else d+V((0,.057,.118))
                l1,l2=(.144,.156) if front else (.201,.202)
                pole=V((.15*s,1,0)) if front else V((.08*s,-1,.1))
                b=hinge(a,c,l1,l2,pole)
                phase=0 if (s>0)==front else 1
                self.limbs[k]=(a,b,c,d,pole,phase)
                self.bones['upper.'+k]=(a,b,'body')
                self.bones['lower.'+k]=(b,c,'upper.'+k)
                self.bones['paw.'+k]=(c,d,'lower.'+k)
            pivot=V((s*.067,.024,.611 if s<0 else .58))
            self.bones['kit.'+side]=(pivot,pivot+V((0,-.067,.03)),'basket')
    def markers(self,local):
        return {'paw.'+k:dict(local=local('paw.'+k,d),bind_blender=list(d),
                              turn_air=[[i/8,(i+1)/8] for i in range(phase,8,2)]) for k,(a,b,c,d,pole,phase) in self.limbs.items()}
    def translation(self,clip,t):return V((0,0,0))
    def pose(self,clip,t):
        idle=clip.endswith('Wait');turn=clip.endswith('Turn');slam=clip.endswith('Slap')
        yaw=0 if idle else pi*.5*smooth(t) if turn else .5*pi
        raise_tail=wave(t,[(0,0),(.18,.13),(.44,.67),(.51,.68),(.62,-.017),(.67,.034),(.75,.007),(1,0)]) if slam else .07*sin(pi*t)**2 if turn else .010*sin(t*tau)
        bob=.003*sin(t*tau) if idle else .006*(sin(4*tau*t)**2) if turn else .004*sin(2*tau*t)
        root=xf((0,0,0),Q(Z,yaw))
        body=root@xf((0,0,bob))
        headturn=(.20*sin(t*tau) if idle else .26*sin(t*pi) if turn else -.29*sin(pi*t))
        head=body@around(self.bones['head'][0],Q(Z,headturn)@Q(X,-.055*sin(t*tau)))
        tail=body@around(self.bones['tail'][0],Q(X,raise_tail))
        poses={'root':root,'body':body,'head':head,'tail':tail,'basket':body}
        stance=[]
        for k,(a,b,c,d,pole,phase) in self.limbs.items():
            ang=yaw
            lift=0
            if turn:
                progress=0
                for i in range(phase,8,2):
                    goal=1 if i>=6 else smooth((i+1.5)/8)
                    progress+=(goal-progress)*smooth(t*8-i)
                    lift+=.045*sin(pi*max(0,min(1,t*8-i)))**2
                ang=pi*.5*progress
            if lift<1e-6:stance.append(k)
            paw=xf((0,0,lift),Q(Z,ang))
            da=body@a;dc=paw@c
            db=hinge(da,dc,(a-b).length,(c-b).length,root.to_3x3()@pole)
            poses['upper.'+k]=point(a,b,da,db)
            poses['lower.'+k]=point(b,c,db,dc)
            poses['paw.'+k]=paw
        for s,side in [(-1,'R'),(1,'L')]:
            k='kit.'+side
            poses[k]=body@around(self.bones[k][0],Q(Z,s*.18*sin(t*tau))@Q(X,.039*sin(2*tau*t)))
        return poses,stance

def grain(color,amp=.17):
    return lambda p,j,i:tint(color,1+amp*(sin(183*p.x-94*p.y+135*p.z)+.68*sin(621*p.x+193*p.y+87*p.z)))
def mix(a,b,x):
    return {a:1-x,b:x}
copper='803e21';warm='a85a27';rust='5d3020';dark='42291d';face='c2844f';pale='e7bb7f'
def adult(mesh,animal):
    oval,tube=mesh.oval,mesh.tube
    contour=[(-.598,.041,.19,.228),(-.58,.075,.148,.253),(-.549,.105,.127,.282),
        (-.511,.129,.124,.314),(-.467,.146,.125,.343),(-.422,.163,.126,.369),
        (-.375,.172,.12,.386),(-.318,.177,.106,.406),(-.26,.19,.094,.432),
        (-.21,.2,.086,.454),(-.16,.214,.081,.472),(-.12,.224,.077,.486),
        (-.08,.233,.074,.498),(-.04,.24,.071,.51),(0,.247,.067,.518),
        (.04,.253,.066,.524),(.08,.256,.065,.528),(.12,.258,.066,.53),(.16,.259,.066,.53),
        (.20,.256,.068,.526),(.24,.254,.069,.521),(.28,.251,.07,.513),(.32,.244,.07,.5),
        (.356,.236,.071,.485),(.394,.225,.076,.465),(.439,.205,.083,.433),(.482,.177,.092,.402),
        (.512,.142,.112,.36),(.536,.109,.13,.314),(.548,.076,.16,.272)]
    def torso(p):
        return mix('head','body',smooth((p.y+.35)/.17))
    def coat(p,j,i):
        base=blend(rust,copper,smooth((p.z-.11)/.16))
        base=blend(base,warm,smooth((p.z-.25)/.29)*.7)
        base=blend(base,face,smooth((-p.y-.39)/.14)*smooth((.325-p.z)/.078))
        return grain(base,.24)(p,j,i)
    rings=[]
    for j,(y,w,bot,top) in enumerate(contour):
        row=[]
        for i in range(40):
            a=i*tau/40
            x=w*expo(cos(a),.92)
            z=(top+bot)*.5-(top-bot)*.5*expo(sin(a),.94)
            row.append(V((x,y,z)))
        rings.append(row)
    mesh.loft('coat',torso,coat,(0,-.605,.205),rings,(0,.56,.208),True)
    oval('nose','head',grain('392a22'),(0,-.589,.207),(.054,.021,.033),14,7,p=.77)
    for s,side in [(-1,'R'),(1,'L')]:
        oval('muzzle.'+side,'head',grain(face),(s*.047,-.538,.171),(.071,.058,.046),12,8)
        oval('nostril.'+side,'head','221b19',(s*.025,-.607,.207),(.009,.004,.006),7,4)
        tube('incisor.'+side,'head',grain('d5882d'),(s*.017,-.554,.152),(s*.015,-.572,.105),
             [(.1,.013,.013),(.45,.014,.014),(.92,.013,.01)],8,up=Y,p=.53)
        ear=V((s*.121,-.328,.36));eye=V((s*.106,-.459,.282))
        oval('ear.'+side,'head',grain(rust),ear,(.035,.029,.048),12,8,Q(Z,s*.55))
        oval('concha.'+side,'head',grain('4b271c'),ear+V((s*.011,-.019,.001)),(.021,.015,.035),10,6,Q(Z,s*.55))
        oval('eye_cup.'+side,'head',grain(rust),eye,(.026,.022,.023),10,6)
        oval('eye.'+side,'head','1e1713',eye+V((s*.009,-.011,0)),(.016,.017,.016),12,7)
        oval('eye_glint.'+side,'head','eed6b4',eye+V((s*.014,-.023,.008)),(.0045,.004,.0045),7,4)
        for i in range(3):
            tube('whisker.'+side+str(i),'head','985f36',(s*.086,-.57,.175+i*.008),
                (s*(.169+i*.016),-.598+.018*i,.167+i*.017),[(.2,.0017,.0017),(.64,.001,.001,0,.009)],5)
    for k,(a,b,c,d,pole,phase) in animal.limbs.items():
        front=k[1]=='1';side=k[0];s=-1 if side=='R' else 1
        upper='upper.'+k;lower='lower.'+k;paw='paw.'+k
        def sleeve(p):
            x=(p-a).dot(b-a)/(b-a).length_squared
            if x<.45:return mix('body',upper,.62+.38*smooth((x+.38)/.83))
            return mix(upper,lower,.33*smooth((x-.72)/.6))
        def calf(p):
            x=(p-b).dot(c-b)/(c-b).length_squared
            if x<.42:return mix(upper,lower,.63+.37*smooth((x+.32)/.64))
            return mix(lower,paw,.50*smooth((x-.68)/.62))
        if front:
            oval('shoulder.'+k,{'body':.78,upper:.22},grain(copper),a+V((s*.015,.028,-.032)),(.058,.103,.106),14,9)
        else:
            oval('haunch.'+k,{'body':.76,upper:.24},grain(rust,.25),a+V((s*.012,.039,-.04)),(.085,.179,.172),18,12)
        scale=1 if front else 1.24
        tube(upper,sleeve,grain(rust),a-(b-a)*.22,b+(b-a)*.18,
            [(t,x*scale,y*scale) for t,x,y in [(.11,.037,.054),(.29,.056,.063),(.47,.055,.068),(.65,.048,.056),(.81,.043,.039),(.94,.029,.027)]],12,smooth=True)
        tube(lower,calf,grain(dark),b-.17*(c-b),c+.1*(c-b),[
            (.09,.031,.034),(.25,.041,.041),(.48,.037,.037),(.68,.033,.033),(.87,.026,.026)],10,smooth=True)
        heel=d+V((0,.026 if front else .039,.021))
        tube('heel.'+k,paw,grain(dark),c+V((0,.005,.023)),heel-V((0,.005,.008)),
            [(.12,.026,.024),(.39,.028,.028),(.65,.023,.023),(.89,.021,.02)],10,smooth=True)
        oval('pad.'+k,paw,grain(dark),d+V((0,0,.018)),(.024,.052 if front else .078,.018),12,6,p=.8)
        for i in range(5):
            tip=d+V(((i-2)*.0106,(-.072 if front else -.105)+.005*abs(i-2),.006))
            tube('toe.'+k+str(i),paw,grain(dark),d+V(((i-2)*.006,-.013,.018)),tip,[(.17,.007,.008),(.65,.006,.007),(.89,.005,.004)],6,smooth=True)
            tube('claw.'+k+str(i),paw,'271d18',tip+V((0,.009,.002)),tip-V((0,.009,.004)),[(.17,.004,.005),(.63,.003,.003)],5)
    # A single broad, water-adapted tail instead of a rodent whip.
    profile=[(.507,.054,.197,.062),(.555,.079,.176,.058),(.61,.096,.142,.049),
             (.675,.116,.107,.041),(.744,.132,.087,.036),(.818,.138,.071,.031),
             (.89,.136,.061,.026),(.959,.124,.052,.022),(1.022,.101,.044,.019),(1.065,.064,.037,.015)]
    tail_rings=[]
    for y,w,z,h in profile:
        tail_rings.append([V((w*expo(cos(tau*i/24),.83),y,z-h*expo(sin(tau*i/24),.82))) for i in range(24)])
    def scales(p,j,i):
        return grain(blend('49322c','67473b',.36+.2*cos(3.6*i+1.6*j)),.22)(p,j,i)
    mesh.loft('paddle','tail',scales,(0,.474,.211),tail_rings,(0,1.09,.035),True)


def extras(surf,rig,out):
    base=surf.patches[0]
    tree=BVH.FromPolygons(surf.pts,surf.polys[:base['face_end']])
    def top(x,y):
        hit=tree.ray_cast(V((x,y,.85)),V((0,0,-1)),1)[0]
        if hit is None:raise ValueError((x,y))
        return hit.z
    for s,side in [(-1,'R'),(1,'L')]:
        hair=Surface('F05_Ridge_'+side)
        for k in range(13):
            y=-.119+k*.032
            x=s*(.171+.004*sin(3*k))
            z=top(x,y)
            ht=.048+.031*sin(pi*(k+.75)/13.5)+.011*sin(k*2.7)
            hair.tube('bristle'+str(k),'body',grain(warm if k%3 else copper,.33),
                      (x,y,z-.018),(x+s*.009,y+.066+.01*sin(k*1.6),z+ht),
                      [(.17,.028,.022),(.45,.027,.024),(.72,.016,.014),(.94,.003,.004)],7,smooth=True)
            hair.tube('crest'+str(k),'body',grain(copper,.29),
                      (x+s*.014,y,z-.028),(x+s*.022,y+.061,z+.84*ht),
                      [(.15,.023,.019),(.48,.024,.021),(.83,.007,.008)],6,smooth=True)
            y1=y+.014
            hair.tube('fibre'+str(k),'body',grain('a44e20' if k%2 else rust,.3),
                      (x+s*.002,y1,z-.01),(x+s*.016,y1+.065,z+ht*.93),
                      [(.22,.017,.02),(.53,.012,.016),(.83,.005,.006)],5,smooth=True)
        hair.build(rig,out)
    bridge=Surface('F05_Bridge')
    # Alternate warp and weft over a flexible curved base fitted to the actual back.
    def bark(label,x,y,w,lim,longitudinal,col):
        def place(t,lift,z):
            a=x+lift if longitudinal else t
            b=t+.08 if longitudinal else y+lift
            height=top(a,b)+.00765+(.0041 if longitudinal else -.0041)*cos(pi*a/.033)*cos(pi*(b-.08)/.033)
            return V((a,b,height+z))
        count=int(2*lim/.022)+1
        strips=[]
        for i in range(count):
            dist=-lim+2*lim*i/(count-1)
            row=[]
            for j in range(6):
                angle=tau*j/6
                row.append(place(dist,w*expo(cos(angle),.64),(-1 if longitudinal else 1)*.0037*expo(sin(angle),.48)))
            strips.append(row)
        bridge.loft(label,'basket',grain(col,.20),place(-lim-.004,0,0),strips,place(lim+.004,0,0),False)
    for i in range(-4,5):
        edge=.215*(1-(abs(i)*.033/.155)**3)**(1/3)
        bark('reed.'+str(i),i*.033,.08,.0148,edge,True,'a57648' if i%2 else 'b7874f')
    for j in range(-6,7):
        edge=.149*(1-(abs(j)*.033/.222)**3)**(1/3)
        bark('weft.'+str(j),0,.08+.033*j,.014,edge,False,'95623a' if j%2 else 'ca9c64')
    for arm in range(2):
        def outline(t):
            phi=t*tau
            return V((.151*expo(cos(phi),.69),.08+.222*expo(sin(phi),.69),0))
        def loop(t):
            p=outline(t)
            ray=(outline(t+.002)-outline(t-.002)).normalized()
            width=Z.cross(ray)
            k=t*tau*18+arm*pi
            mid=p+width*(.006*cos(k))
            mid.z=top(mid.x,mid.y)+.024+.007*sin(k)
            return mid,width
        rolls=[]
        for j in range(108):
            mid,w=loop(j/108)
            rolls.append([mid+.0075*(w*cos(tau*i/5)+Z*sin(tau*i/5)) for i in range(5)])
        bridge.loft('braid.'+str(arm),'basket',grain('805734' if arm else 'b18750'),loop(-.5/108)[0],rolls,loop(107.5/108)[0],True)
    for i,(x,y) in enumerate([(-.13,-.056),(.124,-.07),(.105,.248),(-.082,.27),(-.012,-.11)]):
        bridge.oval('moss'+str(i),'basket',grain('697039',.28),(x,y,top(x,y)+.028),(.023,.031,.014),8,5,Q(Z,i*.7),p=.8,smooth=False)
    bridge.build(rig,out)
    contact=BVH.FromPolygons(bridge.pts,bridge.polys)
    def strand(x,y):
        hit=contact.ray_cast(V((x,y,.9)),V((0,0,-1)),1)[0]
        if hit is None:return top(x,y)+.008
        return hit.z
    def support(kit,first,slack):
        shift=min(p.z-strand(p.x,p.y) for p in kit.pts[first:])
        for p in kit.pts[first:]:p.z-=shift+slack
        return -shift-slack
    for s,side in [(-1,'R'),(1,'L')]:
        kit=Surface('F05_Kit_'+side)
        x=s*.066
        z=.535
        hold=s<0
        main='basket'
        head='kit.'+side
        chest=V((x,.086,z+(.062 if hold else .047)))
        coat='91401e' if hold else '7e3819'
        kit.oval('kit_coat',main,grain(coat,.26),chest,(.061,.103,.071 if hold else .056),16,10,Q(X,-.23 if hold else -.07))
        dz=support(kit,0,.00060)
        chest.z+=dz
        h=V((x,.016 if hold else .001,z+dz+(.126 if hold else .071)))
        kit.oval('kit_face',head,grain(warm,.24),h,(.055,.061,.053),14,9)
        kit.oval('kit_nose',head,grain(dark),h+V((0,-.065,-.006)),(.012,.009,.008),9,5,p=.7)
        for sign in [-1,1]:
            tag='L' if sign>0 else 'R'
            kit.oval('kit_muzzle.'+tag,head,grain(face),h+V((sign*.014,-.052,-.015)),(.022,.016,.015),9,5)
            kit.oval('kit_eye.'+tag,head,'231612',h+V((sign*.03,-.05,.011)),(.0065,.007,.0065),8,5)
            kit.oval('kit_highlight.'+tag,head,'efd59d',h+V((sign*.031,-.055,.014)),(.0017,.0017,.002),6,4)
            kit.oval('kit_tooth.'+tag,head,'dc9837',h+V((sign*.004,-.055,-.032)),(.0035,.004,.006),7,4,p=.6)
            ext=h+V((sign*.038,.008,.039))
            kit.oval('kit_ear.'+tag,head,grain(coat),ext,(.015,.009,.017),9,6)
            kit.oval('kit_pinna.'+tag,head,'582719',ext+V((0,-.007,.002)),(.009,.004,.012),7,5)
            xpad=x+sign*.031
            mark=len(kit.pts)
            kit.oval('kit_paw.'+tag,main,grain(rust),(xpad,-.002,z+.025),(.013,.03,.013),10,6)
            pad_drop=support(kit,mark,.0005)
            pad=V((xpad,-.002,z+.025+pad_drop))
            kit.tube('kit_arm.'+tag,main,grain(coat),chest+V((sign*.025,-.03,.001)),pad,
                     [(.17,.015,.017),(.43,.016,.018),(.76,.013,.012),(.94,.009,.011)],8,smooth=True)
        mark=len(kit.pts)
        kit.tube('kit_paddle',main,grain(dark),(x,.146,z+.043),(x+s*(.018 if hold else .053),.223 if hold else .205,z-.009),
                 [(.14,.016,.015),(.4,.026,.014),(.69,.031,.01),(.94,.017,.007)],9,smooth=True)
        support(kit,mark,.00045)
        kit.build(rig,out)
