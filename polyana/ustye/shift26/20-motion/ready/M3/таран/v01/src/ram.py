"""M3/01 Taran. Quadruped kinematics, 60Hz sampling. Front points toward -Y in Blender."""
from surface import *
from crab import wave,around,xf,smooth,point,hinge,M

def mixbones(a,b,k):
    k=min(1,max(0,k))
    return {a:1-k,b:k}
def distance(t):
    if t<0:return 0
    if t<=1.2:return (5/3)*t*t
    return 2.4+4*(t-1.2)

class Ram:
    def __init__(self,id):
        self.id=id
        self.clips={id+'_Stand':96,id+'_Brace':72,id+'_Ram':96,id+'_Charge':32}
        self.bones={
            'root':(V((0,0,0)),V((0,.25,0)),None),
            'hips':(V((0,.68,1.04)),V((0,.132,1.06)),'root'),
            'chest':(V((0,.132,1.06)),V((0,-.43,1.08)),'hips'),
            'wedge':(V((0,-.43,1.08)),V((0,-1.82,.486)),'chest'),
            'jaw':(V((0,-.728,.775)),V((0,-1.59,.396)),'wedge'),
            'tail':(V((0,1.012,1.203)),V((0,1.26,1.296)),'hips')}
        self.limbs={}
        for s,side in [(-1,'R'),(1,'L')]:
            for front in (True,False):
                k=side+('1' if front else '2')
                a=V((s*.504,-.469,1.08)) if front else V((s*.312,.631,1.058))
                d=V((s*.955,-.90,0)) if front else V((s*.423,.696,0))
                c=d+V((0,.128,.211)) if front else d+V((0,.117,.274))
                l1,l2=(.71,.692) if front else (.675,.626)
                pole=V((s*.87,.64,.20)) if front else V((s*.21,-1,.19))
                b=hinge(a,c,l1,l2,pole)
                parent='chest' if front else 'hips'
                off=0 if (s>0)==front else 8
                self.limbs[k]=(a,b,c,d,pole,off,parent)
                self.bones['upper.'+k]=(a,b,parent)
                self.bones['lower.'+k]=(b,c,'upper.'+k)
                self.bones['foot.'+k]=(c,d,'lower.'+k)
    def markers(self,local):
        return {'foot.'+k:dict(local=local('foot.'+k,d),bind_blender=list(d),
                    ram_air_seconds=[[i/30,(i+8)/30] for i in range(off,48,16)],
                    charge_air_seconds=[[off/30,(off+8)/30]]) for k,(a,b,c,d,pole,off,parent) in self.limbs.items()}
    def translation(self,clip,t):
        if clip.endswith('Ram'):return V((0,-distance(t*1.6),0))
        if clip.endswith('Charge'):return V((0,-4*t*(16/30),0))
        return V((0,0,0))
    def pose(self,clip,t):
        idle=clip.endswith('Stand');brace=clip.endswith('Brace');cruise=clip.endswith('Charge')
        running=not (idle or brace)
        f=48+16*t if cruise else t*48 if running else 0
        effort=smooth(f/25)
        load=0 if idle else wave(t,[(0,0),(.18,-.08),(.66,1),(1,1)]) if brace else 1
        wind=load*(1-smooth(f/13))
        phase=f*tau/16
        breath=.018*sin(t*tau) if idle else 0
        drive=smooth(f/13)
        rise=effort*(.039*sin(phase*2-.48)+.018*cos(phase))
        h=-.046*wind+.03*drive+rise+breath
        sway=effort*.041*sin(phase)
        back=.215*wind-.033*drive
        hips=xf((sway,back,h))@around(self.bones['hips'][0],Q(Y,.039*effort*sin(phase))@Q(Z,.033*effort*cos(phase)))
        pitch=.138*wind+.106*drive+.027*effort*sin(phase*2)
        chest=hips@around(self.bones['chest'][0],Q(X,pitch)@Q(Y,-.068*effort*sin(phase)))
        lower=-.14*(1-load)+.043*wind+.049*drive+.008*effort*cos(phase*2)
        wedge=chest@around(self.bones['wedge'][0],Q(X,lower)@Q(Z,.035*sin(t*tau) if idle else -.022*effort*cos(phase)))
        openmouth=.035*sin(t*pi)**2 if idle else .013*wind+.02*drive
        jaw=wedge@around(self.bones['jaw'][0],Q(X,openmouth))
        tail=hips@around(self.bones['tail'][0],Q(Z,.22*sin(t*tau) if idle else .21*effort*sin(phase))@Q(X,-.19*wind-.31*drive))
        poses={'root':M.Identity(4),'hips':hips,'chest':chest,'wedge':wedge,'jaw':jaw,'tail':tail}
        stance=[]
        for k,(a,b,c,d,pole,off,parent) in self.limbs.items():
            sign=-1 if k.startswith('R') else 1
            r=0;z=0;forward=0
            if running:
                start=off+16*math_floor((f-off)/16)
                world=0
                if start>=0:
                    r=max(0,min(1,(f-start)/8))
                    before=distance((start-4)/30) if start>=16 else 0
                    after=distance((start+12)/30)
                    world=before+(after-before)*smooth(r)
                    z=(.126+.091*effort)*sin(pi*r)**2
                forward=distance(f/30)-world
            if z<1e-6:stance.append(k)
            da=poses[parent]@a
            swing=sin(pi*r)**2
            paw=xf((sign*.025*swing,forward,z))@around(c,Q(X,.21*sin(tau*r)*swing))
            dc=paw@c
            flared=pole+V((sign*.58*wind if k[-1]=='1' else 0,0,-.22*wind))
            db=hinge(da,dc,(a-b).length,(c-b).length,flared)
            poses['upper.'+k]=point(a,b,da,db)
            poses['lower.'+k]=point(b,c,db,dc)
            poses['foot.'+k]=paw
        return poses,stance
from math import floor as math_floor


def sculpt(mesh,animal):
    oval,tube=mesh.oval,mesh.tube
    shoulder='523f35';ruck='4c3933';hide='4c3931';shade='302325';base='40312c';dark='291d1b'
    def pigment(c,amount=.18):
        def sample(p,j,i):
            k=.58*sin(61*p.x+42*p.y-85*p.z)+.49*cos(39*p.y+9*p.x-22*p.z)+.51*sin(21*p.z-5*p.x+6*p.y)+.72*sin(8*p.x-7*p.y+5*p.z)
            return tint(c,max(.2,1+k*amount))
        return sample
    # Narrow waist, pronounced rear vault, irregular folds at the shoulders.
    def torso_w(p):return mixbones('chest','hips',smooth((p.y+.17)/.54))
    def torso_c(p,j,i):
        tone=blend(base,shoulder,smooth((p.z-.48)/.92))
        if j in (3,6,9,13,16,19,21):tone=tint(tone,.79)
        return pigment(tone,.29)(p,j,i)
    profile=[
        (-.814,.28,.761,1.176),(-.744,.445,.606,1.321),(-.617,.593,.527,1.457),(-.557,.617,.526,1.514),
        (-.471,.699,.483,1.546),(-.377,.729,.492,1.561),(-.316,.666,.53,1.547),
        (-.281,.675,.518,1.548),(-.185,.647,.526,1.568),(-.115,.579,.561,1.547),
        (-.062,.581,.551,1.53),(.02,.526,.566,1.534),(.088,.495,.602,1.529),
        (.171,.450,.648,1.506),(.246,.459,.653,1.525),(.365,.449,.665,1.558),
        (.461,.485,.627,1.59),(.526,.534,.603,1.646),(.62,.532,.605,1.691),
        (.703,.514,.629,1.713),(.783,.49,.632,1.719),(.855,.427,.675,1.674),
        (.901,.415,.68,1.639),(.972,.352,.73,1.572),(1.024,.28,.81,1.51),
        (1.061,.193,.956,1.44),(1.087,.125,1.075,1.354)]
    rings=[]
    for j,(y,w,bot,top) in enumerate(profile):
        ring=[]
        for i in range(32):
            a=tau*i/32
            k=1+.016*cos(8*a+.41*j)+.014*cos(a*3+1.62*j)
            x=w*expo(cos(a),.90)*k
            z=(top+bot)*.5-(top-bot)*.5*expo(sin(a),.94)*(1+.013*cos(6*a-.34*j))
            y0=y+.014*sin(3*a+j*.61)+.022*cos(a*2)
            ring.append(V((x,y0,z)))
        rings.append(ring)
    mesh.loft('hide',torso_w,torso_c,(0,-.856,.964),rings,(0,1.115,1.23),True)
    tube('tail','tail',pigment(hide,.24),(0,.93,1.184),(0,1.26,1.296),
        [(.09,.097,.102),(.25,.135,.127),(.39,.118,.106,0,-.006),(.57,.085,.098,0,-.016),
         (.67,.073,.078,0,-.021),(.84,.058,.063,0,-.015),(.94,.032,.039,0,-.012)],13,p=.92,smooth=True)
    # Continuous head-keel with a single abraded mineral plate.
    ctrl=[(-1.846,.139,.416,.489),(-1.811,.145,.422,.529),(-1.768,.161,.432,.566),
          (-1.677,.193,.452,.639),(-1.573,.234,.481,.741),(-1.458,.275,.51,.846),(-1.341,.322,.538,.951),
          (-1.236,.356,.553,1.046),(-1.128,.405,.566,1.133),(-1.012,.464,.579,1.227),(-.9,.516,.598,1.306),
          (-.799,.567,.631,1.394),(-.708,.604,.666,1.464),(-.614,.628,.731,1.517),
          (-.521,.629,.803,1.561),(-.462,.596,.928,1.579),(-.367,.527,1.056,1.588),
          (-.256,.454,1.167,1.583),(-.166,.315,1.26,1.552),(-.116,.156,1.322,1.523)]
    wedge=[]
    for j,(y,w,bot,top) in enumerate(ctrl):
        cross=[]
        for k in range(32):
            a=tau*k/32
            x=w*expo(cos(a),.76)
            ridge=1+.015*sin(k*2.7+j*.94)+.009*cos(j*2.68-k*.3)
            z=(bot+top)*.5-(top-bot)*.5*expo(sin(a),.68)
            if k>=16:
                z-=.075*(x/w)**2*min(1,j/6)
                z+=.022*cos(19*x/w+.67*sin(j*.47))*min(1,j/6)
            cross.append(V((x*ridge,y+.005*sin(4*k+j),z)))
        wedge.append(cross)
    def ivory(p,j,i):
        col='d9b795' if i>=16 else '825d43'
        if i in (0,15,16,17,30,31):col='bd926e'
        if i in (20,21,26):col='bb8e65'
        if j<=1:col='f5dfba' if i>=16 else '9b7354'
        if j>12:col=blend(col,shoulder,smooth((j-12)/7))
        return pigment(col,.27)(p,j,i)
    mesh.loft('chisel','wedge',ivory,(0,-1.86,.451),wedge,(0,-.084,1.405),False)
    tube('mouth','wedge',pigment(dark),(0,-1.79,.416),(0,-.539,.696),
         [(.09,.152,.025),(.21,.235,.047),(.46,.305,.068),(.71,.406,.094),(.93,.402,.138)],14,p=.7,smooth=True)
    tube('jaw','jaw',pigment('67493a'),(0,-1.728,.406),(0,-.567,.756),
         [(.13,.185,.034),(.25,.215,.059,0,-.022),(.44,.268,.078,0,-.048),
          (.6,.309,.098,0,-.029),(.78,.363,.128),(.94,.231,.153)],14,p=.69,smooth=True)
    for k,(a,b,c,d,pole,off,parent) in animal.limbs.items():
        front=k[-1]=='1';sign=-1 if k[0]=='R' else 1
        upper='upper.'+k;lower='lower.'+k;paw='foot.'+k
        def sleeve(p):
            x=(p-a).dot(b-a)/(b-a).length_squared
            if x<.45:return mixbones(parent,upper,.52+.48*smooth((x+.38)/.83))
            return mixbones(upper,lower,.36*smooth((x-.65)/.74))
        def calf(p):
            x=(p-b).dot(c-b)/(c-b).length_squared
            if x<.42:return mixbones(upper,lower,.57+.43*smooth((x+.38)/.82))
            return mixbones(lower,paw,.48*smooth((x-.58)/.72))
        def muscle(p,j,i):
            col=blend(base,shoulder,smooth((p.z-.25)/.8))
            return pigment(tint(col,.66 if j in [3,6,9,11] else 1.03),.22)(p,j,i)
        if front:
            center=a+V((sign*.109,.038,-.012))
            oval('deltoid.'+k,{parent:.72,upper:.28},pigment(shoulder,.27),center,(.367,.517,.452),18,13,Q(Y,.20*sign)@Q(X,-.24),p=.88)
            top=[(.056,.179,.217),(.17,.335,.322),(.29,.375,.346),(.35,.349,.32),
                 (.396,.358,.333),(.49,.339,.349),(.64,.352,.31),(.712,.321,.274),(.763,.33,.287),
                 (.847,.274,.26),(.913,.21,.206),(.97,.138,.152)]
            low=[(.074,.155,.137),(.162,.233,.22),(.26,.26,.25),(.35,.231,.238),(.47,.245,.242),
                 (.56,.214,.208),(.69,.192,.19),(.73,.184,.174),(.78,.194,.181),(.835,.177,.16),(.887,.179,.175),(.958,.132,.135)]
            tube(upper,sleeve,muscle,a-(b-a)*.30,b+(b-a)*.34,top,16,p=.86,smooth=True)
            tube(lower,calf,muscle,b-(c-b)*.28,c+(c-b)*.16,low,15,p=.88,smooth=True)
        else:
            oval('rump.'+k,{parent:.77,upper:.23},pigment(ruck,.23),a+V((sign*.071,.057,.018)),(.229,.349,.46),16,11,Q(X,-.21),p=.96)
            tube(upper,sleeve,muscle,a-(b-a)*.30,b+(b-a)*.2,
                 [(.08,.14,.16),(.19,.209,.242),(.31,.22,.262),(.46,.213,.264),(.61,.195,.214),(.72,.154,.168),(.84,.132,.135),(.949,.091,.087)],13,p=.9,smooth=True)
            tube(lower,calf,muscle,b-(c-b)*.23,c+(c-b)*.15,
                 [(.083,.068,.071),(.174,.132,.135),(.261,.141,.133),(.386,.121,.126),(.53,.113,.108),(.7,.083,.093),(.816,.089,.092),(.939,.062,.068)],12,smooth=True)
        w=.228 if front else .145
        h=.137 if front else .092
        oval('palm.'+k,paw,pigment(hide),d+V((0,.027,h)),(w,.205 if front else .145,h),14,8,p=.76)
        tube('carpus.'+k,paw,muscle,c+V((0,.024,.094)),d+V((0,.018,.062)),
             [(.102,.55*w,.53*w),(.24,.79*w,.74*w),(.37,.737*w,.675*w),(.54,.734*w,.691*w),
              (.67,.75*w,.7*w),(.87,.64*w,.61*w)],10,smooth=True)
        n=4 if front else 3
        for j in range(n):
            pos=(j-(n-1)*.5)/((n-1)*.5)
            rx=.067 if front else .056
            center=d+V((w*.85*pos,-(.158 if front else .102)+.052*pos*pos,rx*1.17))
            oval('toe.'+k+str(j),paw,pigment('604b3f',.2),center,(rx,.132 if front else .098,rx*1.17),10,7,Q(Z,.22*pos),p=.77)
            nail=center+V((.018*pos,-(.098 if front else .071),-.017))
            oval('pad.'+k+str(j),paw,pigment('463732'),nail,(rx*.68,.043,.041),8,5,p=.7,smooth=False)
