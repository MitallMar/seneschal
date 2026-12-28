"""Northern gallery, collapsed cistern, shell towers, approaches."""
from stone import *
from kit import rack
X0=-9.2;Y0=21.4
# A grid only for the subterranean vaults. Above ground the curtain doglegs.
def road(y):
    return min(1.63,-.9+.164*y)
def centre(y):
    return -.7+(y-4)*.123 if y<11 else .16+.25*sin((y-11)*.9)
def level(x,y):
    # Buried road, trough across front, steep talus behind and against eastern cave.
    z=road(y)-.148
    z+=.058*sin(.73*x+.26*y)+.115*sin(.51*x-.34*y)+.07*sin(1.6*x)*cos(y*.86)
    z+=.94*clamp((y-24)/6)
    if y<11:
        z-=clamp(1-abs(y-6.1)/3.2)*1.14
    if y>11:
        z-=clamp(1-abs(y-12.5)/2.3)*max(0,1.04-.17*abs(x))*clamp(1-abs(x)/4)*.25
    z+=max(x-8.3,0)*(.19+.43*clamp(1-abs(y-19)/8))*.89
    z+=max(-11-x,0)*(.34+.3*cos(y*.24))
    z+=clamp((y-33)/6)*max(.4,(abs(x-1)-3)*.52)
    z+=.26*sin(x*.93)*sin(y*.57)*clamp((abs(x)-2)/4)
    if 7.<y<32:
        z+=1.45*math.exp(-((x-12.31)**2*.38+(y-18.7)**2*.19))
    return z
def streamx(y):
    return -12.65+.75*sin(.61*y)+.45*sin(1.19*y)-.42*max(y-18,0)
def waterz(y):
    return -1.99+.145*y-.21*clamp((y-11)/6)
def surface(x,y):
    t=level(x,y)
    if y<22:
        a=abs(x-streamx(y))
        t=t*(1-clamp((2.65-a)/1.8))+(waterz(y)-.34+.21*a)*clamp((2.65-a)/1.8)
    return t
def keytone(j,bands):
    return 'band' if j in bands else 'ash'
def bond(x,y,z,a,l,d,h=.46,k='ash',rough=1,scale=.831):
    if l<.14:return
    num=max(1,round(l/scale+u(-.46,.46)))
    w=np.array([u(.71,1.34) for _ in range(num)])
    w=w*l/w.sum()
    i=-l/2
    for v0 in w:
        X,Y=place(x,y,a,i+v0*.5,u(-.009,.009)*rough)
        D=d+u(-.02,.024)*rough;angle=a+u(-.009,.009)*rough
        lean=(u(-.45,.45)*rough,u(-.45,.45)*rough)
        index=len(site.blocks)
        brick(k,X,Y,z,v0-.012,D,h-.012,angle,rough,lean=lean)
        if rack.use(X,Y,z,v0-.012,D,h-.012,angle,k,lean):
            del site.blocks[index]
        i+=v0
def curtain(x,y,base,a,d,h,sections,bands=(),rough=1):
    for j,(lo,hi) in enumerate(sections):
        length=hi-lo
        if length<.19:continue
        X,Y=place(x,y,a,.5*(lo+hi))
        bond(X,Y,base+(j+.5)*h,a,length,d+(.13 if j in bands else 0)+(.15 if j==0 else 0),h,keytone(j,bands),rough)
def arch(x,y,bottom,a,width,spring,thick,depth,blocks=15,span=(0,1),material='voussoir',trim=True,front=-1):
    """Segmented barrel with alternating intrados and oversize crown. Local Y is depth."""
    r=width*.5
    for i in range(blocks):
        if i/blocks<span[0] or (i+1)/blocks>span[1]+.0001:continue
        keystone=blocks//2==i
        r0=r-(.095 if keystone else 0)
        r1=r+thick+(.085 if keystone else 0)
        p=i*pi/blocks+.004;q=(i+1)*pi/blocks-.004
        poly2=[(rr*cos(t),rr*sin(t)) for rr,t in [(r0,p),(r1,p),(r1,q),(r0,q)]]
        prism('band' if keystone else material,x,y,bottom+spring,a,poly2,depth+(.16 if keystone else 0)+u(-.02,.02),u(.81,1.16),min(thick*.11,.018))
        if trim:
            poly3=[(rr*cos(t),rr*sin(t)) for rr,t in [(r1+.005,p),(r1+.115,p),(r1+.115,q),(r1+.005,q)]]
            prism('trim',*place(x,y,a,0,(depth*.5-.045)*front),bottom+spring,a,poly3,.207,u(.80,1.1),.012)
def pier(x,y,bottom,rise,w,d,a=0,div=5):
    brick('trim',x,y,bottom+.12,w+.31,d+.28,.24,a,.75)
    brick('voussoir',x,y,bottom+.305,w+.14,d+.12,.13,a,.64)
    h=(rise-.68)/div
    for j in range(div):
        brick('ash',x,y,bottom+.37+(j+.5)*h,w+u(-.012,.03),d,h-.008,a,.61)
    brick('voussoir',x,y,bottom+rise-.23,w+.17,d+.19,.14,a,.74)
    brick('band',x,y,bottom+rise-.08,w+.32,d+.34,.16,a,.59)
def stair(x,y,z,a,n,going,rise,w,openback=False):
    for i in range(n):
        X,Y=place(x,y,a,0,(i+.5)*going)
        ht=rise+.04 if openback else (i+1)*rise+.18
        brick('step',X,Y,z+(i+1)*rise-ht/2,w+u(-.04,.04),going+.025,ht,a,1.03,lean=(0,u(-.42,.42)))
def tower():
    layer('05 Round watch')
    x,y=X0,Y0
    # Breach faces south with a stepped eastern wall and a high rear crescent.
    counts=[31,31,31,31,31,31,31,31,31,31,31,31,31,31,31,31,31,31,31]
    for j,n in enumerate(counts):
        h=.46;z=-.31+(j+.5)*h
        for i in range(n):
            t=(i+(.5 if j%2 else 0))*tau/n
            deg=(degrees(t)+90)%360-90
            top=np.interp(deg,[-90,-65,-41,-8,12,32,55,80,102,132,165,191,218,238,270],
                         [1.32,1.45,2.4,3.55,3.63,3.95,6.18,7.36,8.52,8.45,7.62,6.16,4.14,1.43,1.25])
            if z>top+u(-.36,.34):continue
            if (j in [9,10,11] and (abs(deg-93)<6.6 or abs(deg-157)<6.6)) or (j in [14,15] and abs(deg-128)<6):continue
            belt=j in (7,13)
            r=3.64+(.16 if j<5 else .052 if belt else 0)+u(-.021,.021)
            ring('band' if belt else 'ash',x,y,z,2.67+u(-.025,.022),r,t-(pi/n-.0025),t+(pi/n-.0025),h-.015,u(.72,1.17),u(.012,.036))
    # A missing floor, with the old radial cantilevers and a few flags remaining.
    for j in [0,1]:
        z=4.03+j*2.75
        for i in range(13):
            a=math.radians(42+i*13)
            if j and not 77<=degrees(a)<=162:continue
            if j==0 and i in (0,10):continue
            brick('voussoir',x+2.46*cos(a),y+2.46*sin(a),z,.81,.29,.26,a,.94)
            brick('ash',x+2.61*cos(a),y+2.61*sin(a),z-.21,.57,.26,.18,a,.8)
        for i in range(7):
            t=math.radians((109 if j else 62)+i*8)
            ring('step',x,y,z+.237,u(1.34,2.12),2.71,t,t+.136,.205,u(.76,1.12))
    # Flight follows the inside of the eastern half.
    for j in range(14):
        a=math.radians(-60+j*8.15)
        ring('step',x,y,1.56+j*.19,1.47,2.76,a,a+.158,.231,u(.78,1.16))
        if j<9:ring('ash',x,y,1.46+j*.095,1.6,2.69,a,a+.144,.21+j*.19,u(.60,.88))
    # Torn-off curtain tail
    curtain(-11.98,18.72,.23,-1.89,1.19,.47,[(0,5.25),(0,5.05),(0,4.44),(0,4.11),(0,3.25),(0,2.16),(0,2.55),(0,1.4),(0,.93)],(5,),1.43)
def east():
    layer('06 High guard')
    x,y=9.16,25.64
    foot=2.40;h=.47
    # Outer wall and rear gable. Stair and floor opened up towards viewer.
    curtain(x+2.82,y,foot-1.88,pi/2,1.04,h,
       [(-4.05,3.16)]*6+[(-3.59,3.16),(-3.4,3.16),(-3.5,3.16),(-2.87,3.16),(-2.41,3.16),(-1.6,3.16),(-1.23,3.16),(-1.38,3.16),(-.74,3.16),(-.12,3.16),(.61,3.16),(.43,3.16),(1.17,3.16),(2.09,3.16)],(7,13),1.25)
    for j in range(19):
        # Arrow slit retained in the rear wall.
        lo=-3.21+max(0,j-10)*.32+u(-.19,.19)
        hi=2.30-max(0,j-15)*.59
        if j in [12,13,14]:
            for a,b in [(lo,.06),(.42,hi)]:bond(x+(a+b)*.5,y+2.68,foot-1.41+(j+.5)*h,0,b-a,1.1,h,keytone(j,(6,12)))
        else:bond(x+(lo+hi)*.5,y+2.68,foot-1.41+(j+.5)*h,0,hi-lo,1.1,h,keytone(j,(6,12)),1.28)
    curtain(x-2.67,y,foot-1.41,pi/2,.98,h,[(-2.48,2.17)]*7+[(-2.44,2.17),(-2.01,2.17),(-1.92,2.17),(-1.31,2.17),(-.57,2.17),(.65,2.17),(.53,2.17),(1.42,2.17)],(6,12),1.27)
    # A sheltered lower portal to the left of the stairs.
    x0=x-1.06;y0=y-2.08
    for dx in [-1.235,1.235]:
        pier(x0+dx,y0,foot,1.93,.69,1.12,div=4)
    arch(x0,y0,foot,0,1.82,1.93,.40,1.1,11)
    curtain(x0-1.49,y0,foot+1.93,0,1.08,.44,[(-.16,.19),(-.16,.24),(-.14,.36),(-.15,.84),(-.13,1.48),(-.13,1.74),(-.11,1.05),(-.11,.63)],(),1.1)
    for i in range(4):
        bond(x0,y0+.95,foot+3.46+.41*i,0,2.97-i*.49,1.07,.41,'ash')
    for j in range(6):
        bond(x,y+.35*j,foot+3.39,0,4.84,.348,.24,'step',scale=1.74)
    for i in range(3):
        brick('trim',x-1.81+i*1.72,y-.06,foot+3.1,.29,1.4,.36)
    stair(x+1.41,y-6.02,foot-.52,0,20,.315,.201,1.55)
    curtain(x+2.32,y-4.01,foot-.87,pi/2,.58,.45,[(-2.49,2.39),(-2.55,2.32),(-1.92,2.32),(-1.86,2.32),(-1.42,2.32),(-.58,2.32),(.11,2.32),(.65,2.32),(1.51,2.32)],(4,),1.1)
    for j in range(6):
        for i in range(4):brick('step',x-1.71+1.14*i,y-2.17+j*.77,foot-.21,1.13,.77,.39)
    for i in range(3):bond(x,y-2.38,.69+.48*i,0,5.45,1.06,.48,'ash')
    stair(x-1.06,y-3.84,1.63,0,4,.355,.183,2.12)
    # Surviving return connecting the second line.
    curtain(7.21,29.03,1.25,1.74,1.08,.48,[(0,4.9)]*4+[(0,3.84),(0,3.51),(0,1.91),(0,1.48)],(5,),1.22)

def gate():
    layer('07 Inner gate')
    x=1.02;y=32.66;foot=2.31;h=.477
    # Lower jambs are set proud of the curtain. Above the opening fitted spandrels
    # rise in courses, with fractures instead of free floating remnant courses.
    span=3.82;radius=span/2;spring=2.87
    for s in [-1,1]:
        pier(x+s*2.39,y,foot,spring,.92,1.58,div=6)
    arch(x,y,foot,0,span,spring,.53,1.52,19,material='ash')
    for j in range(6):
        a=h*j;b=(j+1)*h-.012
        r=2.55
        left=math.sqrt(max(0,r*r-a*a));right=math.sqrt(max(0,r*r-b*b))
        for s in [-1,1]:
            if j==5 and s>0:continue
            pp=[(s*left,a),(s*3.1,a),(s*3.1,b),(s*right,b)]
            prism('ash',x,y,foot+spring,0,pp,1.31,u(.75,1.19))
    for j in range(16):
        lo=-7.55+max(0,j-5)*.24+max(0,j-10)*.38+u(-.36,.26)
        k=keytone(j,[4,10])
        edge=-2.84 if j<6 else -3.1
        if j==12:edge=-.93
        if j>12:edge=-2.36-(j-13)*.53
        if j in [7,8,9]:
            for a,b in [(lo,-4.58),(-4.24,edge)]:bond(x+(a+b)*.5,y,foot+(j+.5)*h,0,b-a,1.43,h,k,1.4)
        else:bond(x+(lo+edge)/2,y,foot+(j+.5)*h,0,edge-lo,1.43,h,k,1.25)
    for j in range(11):
        lo=2.85 if j<6 else 3.09
        hi=4.18-max(j-8,0)*.26
        bond(x+(lo+hi)*.5,y,foot+(j+.5)*h,0,hi-lo,1.48,h,keytone(j,[4,10]),1.32)
    arch(x+5.88,y,foot,0,3.54,spring,.42,1.08,15,span=(.63,1),material='ash')
    # The portal still has two rings of roof ribs. The back vanishes into scree.
    for j in range(3):
        for s in [-1,1]:
            for i in range(6):
                brick(keytone(i,[4]),x+2.35*s,y+1.63+j*1.52,foot+.245+i*.48,.86,1.505,.467)
        arch(x,y+1.63+j*1.52,foot,0,span,spring,.41,1.505,15,trim=False,material='ash')
    curtain(-6.48,32.89,1.84,pi-.16,1.14,.47,[(-.3,6.53),(-.22,5),(-.12,3.93),(-.42,3.62),(-.31,2.38),(-.36,1.26),(-.35,.96)],(5,),1.5)
    curtain(-8.68,27.8,1.16,.19,1.01,.463,[(0,4.2),(0,4.3),(0,3.4),(0,2.7),(0,1.1),(0,.93)],(),1.15)
    stair(-5.45,25.9,1.58,0,6,.37,.163,2.17)
    for i in range(6):
        for j in range(5):
            if rand.random()<.25:continue
            brick('step',x+(j-2)*.804,y+(i-1)*.674,2.48,.795,.67,.26,0,1.24,lean=(u(-2,2),u(-2,2)))
def crypt():
    layer('08 Buried gallery')
    floor=-3.02;spring=2.4;top=1.63
    # Ventilated, two levels below the northern terrace. Set backs expose the arches.
    for iy in range(14):
        bond(0,14.4+iy*1.13,floor-.13,0,13.3,1.115,.24,'pave',1.25,1.28)
    for j in range(10):
        for x in [-6.26,6.26]:
            bond(x,21.59,floor+.24+.47*j,pi/2,15.95,.87,.47,keytone(j,[3]),1.06,1.26)
        for l,r in [(-6.3,1.06),(2.65,6.25)]:
            bond((l+r)*.5,28.76,floor+.24+.47*j,0,r-l,.69,.47,keytone(j,[3]),.98)
        bond(0,14.15,floor+.24+.47*j,0,12.58,.78,.47,'ash',1.39)
    arch(1.86,28.76,floor,0,1.59,1.56,.38,.84,11,trim=False)
    for j in range(5):bond(1.87,28.76,.04+j*.36,0,1.9,.76,.35,'ash')
    for j in range(3):
        x=-5.85+j*3.92;y=22.66 if j<2 else 26.38
        for side in [0,1]:
            if side==0 and j==1:continue
            pier(x+side*3.92,y,floor,spring,.72,.78,div=5)
        arch(x+1.96,y,floor,0,3.23,spring,.37,.87,15,material='voussoir')
        # Fitted shoulders to carry the flat flags, not a hollow set of ribs.
        for side in [-1,1]:
            for step in range(4):
                z=step*.49;dz=z+.474
                a=math.sqrt(max(0,2**2-z*z));b=math.sqrt(max(0,2**2-dz*dz))
                pts=[(side*a,z),(side*2.058,z),(side*2.058,dz),(side*b,dz)]
                prism('ash',x+1.96,y,floor+spring,0,pts,.696,u(.77,1.05),.009)
        for q in range(1,8 if j<2 else 4):
            arch(x+1.96,y+q*.846,floor,0,3.23,spring,.36,.846,11,material='ash',trim=False)
            if j<2 and q in [3,6]:
                pier(x,y+q*.846,floor,spring,.69,.73,div=4)
        # Exposed pavement. Notched outer edge and a few slipped slabs.
        for row in range(9 if j<2 else 4):
            for col in range(4):
                if not row and ((j==1 and col in (2,3)) or (j==0 and col==1)):continue
                xx=x+.49+.98*col
                yy=y+.06+row*.817
                brick('pave',xx,yy,top-.125+u(-.04,.046),.975,.807,.354,0,1.6,lean=(u(-1.3,2.8),u(-2.2,2)))
    arch(1.99,24.53,floor,pi/2,3.06,spring,.39,.78,13,material='ash')
    # A broken arcade towards the approach.
    for xx in [-5.81,-1.9]:
        arch(xx,20.72,floor,pi/2,3.12,spring,.39,.74,13,span=(0,.31),material='ash')
    for j in range(4):
        bond(-5.62,18.86,floor+.23+j*.465,pi/2,7.92,.59,.465,'ash')
    # Stair descends from eastern edge to cistern. Each tread has a buried back.
    for j in range(24):
        x=4.48;y=15.04+.397*j;z=top-.193*j
        brick('step',x,y,z-.14,2.06,.405,.278,0,.91,lean=(0,u(-1.3,1.3)))
        if z>floor+.37:box('ash',x,y,(floor+z-.24)/2,1.95,.395,z-.24-floor,.015,t=.76)
        if j%2==0 and j<20:
            h=z-floor+.32+u(-.12,.31)
            brick('trim',3.24,y+.19,floor+h/2,.44,.814,h,0,1.52)
    # Framework under the broken terrace at the sides.
    for xx,yy,z,l,w,d in [(-4.58,15.8,1.47,2.72,3.21,.47),(1.38,15.1,1.56,2.56,2.28,.49),
                          (-2.32,14.9,1.34,1.59,2.02,.52),(-.19,15.23,1.16,1.91,2.31,.43),
                          (2.19,16.91,.73,1.29,1.72,.38),(-4.12,17.74,.65,1.78,1.85,.40),
                          (-5.49,19.93,.89,1.36,2.4,.51)]:
        brick('pave',xx,yy,z-.17,l,w,d,u(-.22,.19),2.6,lean=(u(-27,-9),u(-10,16)))
    # Deeper rooms are dark but accessible from the staircase.
    for x in [-3.57,.14,4.81]:
        brick('pave',x,25.97,1.17,2.73,2.57,.32,.11,1.5)
    # Spandrel failures: large rotated fragments at the floor of the collapse.
    for x,y,z,rx,ry in [(-4.2,18.1,-2.31,30,-15),(-1.14,16.87,-1.41,52,5),(.42,17.96,-2.43,-12,-14),(-3.87,19.52,-2.38,24,17)]:
        brick('pave',x,y,z,u(1.51,2.27),u(1.59,2.85),.41,u(-.44,.37),2.1,lean=(rx,ry))
def roadwork():
    layer('01 Causeway')
    slope=degrees(atan2(.164,1))
    for j in range(24):
        y=-1.52+.734*j
        x=centre(y)
        n=4 if j%2 else 5
        for i in range(n):
            if j>16 and rand.random()<.19:continue
            w=(3.47/n)
            X=x+(i-(n-1)*.5)*w
            brick('pave',X,y,road(y)-.067+u(-.021,.021),w-.009,.738,.24,u(-.015,.015),1.27,lean=(slope if y<15 else 0,u(-1.11,1.11)))
        if j<15:
            for a in [-1,1]:
                brick('trim',x+1.91*a,y,road(y)-.023,.337,.731,.313,u(-.026,.026),1.26,lean=(slope,u(-2,2)))
    # Culvert across old ditch. Road above on laid sleepers of dressed rock.
    for x in [-1.62,0,1.62]:
        arch(x,5.75,-2.16,pi/2,2.18,.52,.33,1.58,13,material='ash',trim=False)
    for x in [-2.64,2.64]:
        for j in range(4):
            brick('ash',x,8.35,-1.02+.43*j,1.31,1.39,.42,0,.9)
        brick('band',x,8.35,.547,1.53,1.62,.21,0,1.32)
        # Square gate socket with a sunken, circular bronze-lined pivot.
        site.part('voussoir','box(1.32,1.38,0.36) | cut(cyl(0.254,0.53,segs=24,z0=-0.26))',(x,8.35,.79))
        for i in range(14):
            ring('metal',x,8.35,.968,.228,.273,i*tau/14,(i+1)*tau/14,.042,.86,.004)
        site.part('dark','cyl(0.25,0.042,segs=24,z0=0)',(x,8.35,.638))
    layer('02 Broken curtain')
    for side in [-1,1]:
        a=0 if side==1 else pi
        curtain(3.21*side,8.41,-1.83,a,1.19,.436,
            [(0,9.12),(0,9.01),(0,9.14),(0,8.27),(0,7.86),(0,6.71),(3.41,5.4)],(3,),1.44)
    layer('03 Bastions')
    for side in [-1,1]:
        # A pair of broken angled gun platforms with little of the rear surviving.
        pts=[(3.19,13.42),(4.36,11.50),(7.41,10.07),(10.42,11.68),(11.77,14.42)]
        for idx,((x,y),(xx,yy)) in enumerate(zip(pts,pts[1:])):
            a=atan2(yy-y,side*(xx-x));l=hypot(xx-x,yy-y)
            n=[5,6,6,4][idx]-(1 if side>0 and idx in (0,1,3) else 0)
            sections=[(-.13,l+.06)]*(n-1)+[(.15+u(0,.63),l-.08)]
            if side==1 and idx==2:sections.extend([(.31,l-1.11)])
            curtain(x*side,y,-.33,a,1.16,.453,sections,(2,),1.53)
        curtain(7.5*side,13.95,.43,.06,1.0,.37,[(-2.79,2.16),(-1.74,2.56),(-1.49,.38)],(),1.46)
    # A lintel detached from the gate. Triple parallel fillets recur on the rear jambs.
    layer('04 Relics')
    x,y,z=4.51,4.5,-.182
    a=.52
    brick('band',x,y,z,3.01,.83,.62,a,2.38,lean=(2,-9))
    for s in [-1,0,1]:
        X,Y=place(x,y,a,-.048,s*.177)
        box('trim',X,Y,z+.324,2.79,.084,.085,.014,(2,-9,degrees(a)),.63)
    for i in range(2):
        for j in range(4):
            brick('ash',-4.9+j*.696,4.47+i*.62,-.51+u(-.11,.1),.68,.61,.41,.122,1.36,lean=(u(-9,9),u(-11,11)))
def construct():
    rand.seed(seed)
    roadwork();tower();east();gate();crypt()
    site.compile()
if __name__=='__main__':construct()
