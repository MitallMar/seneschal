"""Anatomical landmarks in local metres for the three static heads. Front is +Y."""
from math import exp, atan2
SKIN,HAIR,EYE=4,5,6
mats.extend([make_mat("Skin",.64,0),make_mat("Locks",.8,0),make_mat("Iris",.27,0)])
def blend(a,b,t):
    t=min(1.,max(0.,t))
    return tuple(x+(y-x)*t for x,y in zip(a,b))
def curve(pts,sub=4):
    p=[V(v) for v in pts]
    out=[]
    for i in range(len(p)-1):
        a,b,c,d=p[max(i-1,0)],p[i],p[i+1],p[min(i+2,len(p)-1)]
        for j in range(sub):
            t=j/sub
            out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return out+[p[-1]]
def lock(pts,w,c,mi=HAIR,n=6,sub=3,flat=.64,taper=.065,up=Y):
    p=curve(pts,sub)
    rows=[]
    axis=up.copy()
    for j,q in enumerate(p):
        t=j/(len(p)-1)
        u=(p[min(j+1,len(p)-1)]-p[max(0,j-1)]).normalized()
        if abs(axis.dot(u))>.984:axis=X if abs(u.x)<.9 else Z
        axis=(axis-u*axis.dot(u)).normalized()
        v=u.cross(axis)
        r=w*(.27+.73*sin(t*pi)**.54)*(1-(1.-taper)*t**3.8)
        rows.append([q+r*(axis*cos(tau*i/n)*flat+v*sin(tau*i/n)) for i in range(n)])
    part.add(rows,c,mi)
def face(k):
    guard=k==0
    age=k==2
    start=len(part.v)
    c=['bd815f','d49771','c79270'][k]
    hair=['463127','482e21','908779'][k]
    darkhair=['291e1a','33201a','615447'][k]
    # Jaw line, cheek planes, orbit, forehead and cranium.
    base=[(1.532,.020,.034,.149),(1.54,.038,.058,.129),(1.555,.057,.076,.114),
          (1.581,.072,.089,.104),(1.603,.078,.096,.098),(1.632,.086,.102,.096),
          (1.654,.086,.104,.094),(1.679,.087,.107,.094),(1.719,.088,.107,.088),
          (1.757,.077,.089,.082),(1.78,.057,.068,.08),(1.794,.028,.034,.079),(1.797,.006,.009,.079)]
    def shape(z):
        i=next((j for j in range(len(base)-1) if base[j+1][0]>=z),len(base)-2)
        a,b=base[i],base[i+1]
        t=max(0,min(1,(z-a[0])/(b[0]-a[0])))
        w,d,y=[a[j]+(b[j]-a[j])*t for j in (1,2,3)]
        w*=1.08 if guard else 1.-(.10 if age else .155)*max(0,min(1,(1.637-z)/.08))
        return w,d,y
    def gaussian(x,z,u,h,w,r):
        return exp(-((x-u)/w)**2-((z-h)/r)**2)
    def relief(x,z):
        a=abs(x)
        def g(*args):return gaussian(a,z,*args)
        y=(.007 if k==1 else .010)*g(.046,1.628,.024,.021)-.008*g(.036,1.652,.026,.014)
        y+=(.010 if guard else .006)*g(.037,1.674+.006*min(1,a/.05),.036,.01)
        y+=.006*g(0,1.655,.014,.026)+.011*g(0,1.583,.037,.023)+(.008 if k==1 else .012)*g(0,1.551,.027,.014)
        y-=.002*g(.004,1.598,.003,.008)
        y+=(.040 if guard else (.034 if age else .027))*g(0,1.615,.014,.015)+.021*g(0,1.636,.010,.028)
        y+=.014*g(.014,1.61,.008,.007)
        y-=(.007 if age else (.001 if k==1 else .003))*g(.024+(1.606-z)*.42,1.588,.006,.023)
        if age:y-=.005*g(.052,1.599,.015,.017)+.003*g(.038,1.639,.026,.003)
        return y
    def surface(x,z):
        w,d,y=shape(z)
        return y+d*max(0,1.-abs(x/w)**2.32)**(1/2.32)+relief(x,z)
    def pt(x,z,extra=0):return V((x,surface(x,z)+extra,z))
    def ink(x,z):
        a=abs(x)
        def g(*args):return gaussian(a,z,*args)
        shade=.56*g(.035,1.655,.027,.016)+.22*g(.034,1.638,.025,.006)+.28*g(.0,1.605,.022,.005)
        shade+=.32*g(0,1.569,.022,.005)+.12*g(.028+(1.602-z)*.38,1.588,.007,.023)
        warmth=.38*g(.052,1.625, .029,.016)+.44*g(0,1.612,.02,.014)+.22*g(.0,1.579,.032,.009)
        pigment=blend(blend(rgb(c),rgb('b05441'),warmth),rgb('603629'),shade)
        if guard:pigment=blend(pigment,rgb('45352d'),max(0,min(.77,(1.589+min(.041,a*.5)-z)*39)))
        return pigment
    rows=[];colors=[]
    for j in range(75):
        z=1.532+.265*j/74
        w,d,y=shape(z);row=[]
        for i in range(100):
            t=tau*i/100
            x=w*cos(t)
            v=surface(x,z) if i<=50 else y+d*sin(t)
            row.append(V((x,v,z)))
            colors.append(ink(x,z) if i<=50 else rgb(c))
        rows.append(row)
    first=len(part.v)
    part.add(rows,c,SKIN)
    part.c[first:]=[tuple(a*rng.uniform(.984,1.016) for a in v)+(1.,) for v in colors]
    # Eyes are convex almond patches with separate rims and irises.
    for s in (-1,1):
        egg((s*.083,.084,1.627),(.017,.024,.035),c,SKIN,12,8,(10,0,0))
        egg((s*.095,.092,1.628),(.006,.013,.022),'9b5744',SKIN)
        lock([(s*.097,.094,1.613),(s*.102,.079,1.642),(s*.094,.091,1.653),(s*.09,.109,1.639)],.004,c,SKIN,7)
        ex=.034*s
        ez=1.655+(.0008 if s==1 else 0)
        def eye(u,v):
            x=ex+s*.015*u
            z=ez+u*.0016+(.0045 if age else .0051)*v*(1-u*u)**.76
            return pt(x,z,.0014+.0043*(1-u*u)*(1-.48*v*v))
        ni=24
        start_eye=len(part.v)
        for j in range(9):
            for i in range(ni+1):
                u=(i/ni*2.-1)*.999
                v=j/4-1
                q=eye(u,v)
                part.v.append(q)
                shade=.47+.16*(1.-abs(u))-.17*v
                part.c.append(tuple(a*shade for a in rgb('d4baa0'))+(1.,))
                a=len(part.v)-1
                if i*j:part.face((a-ni-2,a-1,a,a-ni-1) if s==1 else (a-ni-2,a-ni-1,a,a-1),EYE,True)
        cen=eye(-s*.083,.06)
        for r,dy,color in [(.0068,.0002,'291c14'),(.0056,.00085,['785831','687143','735436'][k]),(.0038,.0014,'190f0c')]:
            egg(cen+Y*dy,(r,.0015,r*.92),color,EYE,14,6,(0,0,s*21))
        egg(cen+Y*.003+X*.0018+Z*.00195,(.00091,.00074,.0009),'fff4d8',EYE,7,4)
        for v in (1,-1):
            lid=[eye(i/10,v) for i in range(-10,11)]
            lock(lid,.003 if v==1 else .0021,'9e5e48' if v==1 else c,SKIN,6,1,.95)
            if v==1:lock([p+Y*.0019-Z*.00095 for p in lid],.00145,'37221b',HAIR,5,1,.85)
        brow=[pt(s*x,z+(.002 if k==1 else 0),.002) for x,z in [(.012,1.669),(.023,1.671),(.046,1.677),(.058,1.677),(.073,1.668)]]
        lock(brow,.0049 if guard else .0034,darkhair,HAIR,8)
        for j in range(11):
            a=.014+j*.0048
            z=1.668+.006*sin(j*.243)+(.002 if k==1 else 0)
            lock([pt(a*s,z,.004),pt((a+.004)*s,z+.005,.0045),pt((a+.012)*s,z+.005,.003)],.00125,hair,HAIR,4,2)
        for zz,off in [(1.638,.006),(1.643,.014)]:
            if age or (guard and off<.01):
                pts=[pt(s*(.012+off+.009*i),zz+.001*(i-2)**2,.0007) for i in range(6)]
                lock(pts,.00073,'a46a52' if age else 'bf8565',SKIN,5)
        egg(pt(.012*s,1.607,.001),(.005,.002,.00185),'613426',SKIN,10,5,(6,0,s*18))
        if age:
            for j in range(3):
                lock([pt(s*(.051+.005*i),1.652+j*.003-.0018*i+.0008*j*i,.00065) for i in range(5)],.00075,'945b47',SKIN,4)
            loop((s*.094,.10,1.599),X,Z,(.009,.013),.002,brass,2,16)
        if k==1:
            for j in range(16):
                x=rng.uniform(.021,.065);z=rng.uniform(1.616,1.634)
                egg(pt(s*x,z,.00035),(.00087,.00057,.00084),'a36343',SKIN,5,3)
    lip=[]
    for i in range(-12,13):
        t=i/12
        z=(1.584 if k==1 else 1.581)+.00085*sin(t*4)**2-(.0016 if age else .0003)*abs(t)**3+(.0006*t)
        lip.append(pt(t*(.023 if k==1 else .026),z,.0032*(1-t*t)+.0004))
    lock([q+Z*.002-Y*.0017 for q in lip],.0042,'985045' if not guard else '8d5140',SKIN,7,1,.88)
    lock([q-Z*.0033-Y*.0017 for q in lip],.0045,'bc6a5a' if k==1 else 'a96653',SKIN,7,1)
    lock([q+Y*.001 for q in lip],.0011,'6f3a30',SKIN,6,1)
    if age or guard:
        for i in range(3):
            lock([pt(x,1.69+i*.007+.002*cos(102*x+i),.0004) for x in [-.052+n*.013 for n in range(9)]],.00067,'b07a60',SKIN,5)
    loft([(1.392,.10,.079),(1.496,.07,.07),(1.574,.061,.061),(1.615,.063,.071)],c,SKIN,24,(0,.082,0))
    headwear(k,hair,darkhair,pt)
    # Pivoting just the head leaves the base of the neck seated.
    pivot=V((0,.082,1.54))
    mat=rot([4,1,7][k],[-3,3,2][k],[3,-7,8][k])
    for j in range(start,len(part.v)):
        p=part.v[j]
        part.v[j]=p.lerp(pivot+mat@(p-pivot),max(0.,min(1.,(p.z-1.446)/.085)))

def headwear(k,hair,shade,pt):
    if k==0:
        # Wind-swept sideburns and short two-tone beard.
        egg((0,.026,1.638),(.105,.092,.116),shade,HAIR,22,12)
        for s in (-1,1):
            for i in range(19):
                a=i*.008
                x=.095*(1.-max(0.,(.05-a)*6))+.005*sin(45*a)
                z=1.558+rng.uniform(-.021,.025)+a*.13
                pts=[(s*(x-.025),a,1.72),(s*x,a-.017,1.653),(s*(x+.006),a-.026,1.617),
                     (s*x,a-.058,z+.024),(s*(x+.016),a-.064,z)]
                lock(pts,.012,rng.choice([hair,'503523','36251c',shade]),HAIR,6)
            for i in range(40):
                t=i/40
                x=(.002+.088*t)*s
                z=1.565+.066*t**2+rng.uniform(-.004,.003)
                p=pt(x,z,.001)
                end=1.50+.06*t*t+rng.uniform(-.010,.011)
                lock([p,p+V((.004*s,.005,-.014)),(x*.97,.212-.086*t*t,end+.023),
                     (x*.88+.004*sin(i),.197-.084*t*t,end)],rng.uniform(.0065,.011),rng.choice([hair,'64442e','543522','493026',shade]),HAIR,6)
            for i in range(14):
                r=i/14
                lock([pt(s*(.001+.011*r),1.602-.006*r,.002),pt(s*(.016+.014*r),1.594-.005*r,.009),
                      pt(s*(.032+.01*r),1.583-.01*r,.013),(s*(.041+.01*r),.198-.012*r,1.558-.016*r)],
                     .0049,rng.choice([hair,shade,'604328']),HAIR,5)
        # Hammered brim with irregular edge, patched riveted straps.
        def shell(t,j):
            z,w,h=profile[j]
            return V((w*cos(t),.077+h*sin(t),z+.007*sin(t)+.004*cos(3*t+.47)+.002*sin(8*t)))
        profile=[(1.674,.180,.194),(1.682,.183,.196),(1.709,.142,.156),(1.714,.123,.14),
            (1.743,.119,.133),(1.775,.109,.123),(1.807,.089,.10),(1.831,.057,.063),(1.844,.022,.023),(1.846,.004,.004)]
        part.add([[shell(tau*i/48,j) for i in range(48)] for j in range(len(profile))],'777875',2,True,[.43,.68,.99,.80,.78,1.,1.,.92,.89,.76])
        for j,r,co in [(0,.0045,'665747'),(3,.006,'342d27'),(4,.003,'b19775')]:
            cable([shell(i*tau/48,j) for i in range(49)],r,co,2,7)
        for a in range(4):
            t=pi*.5*a+.11
            cable([shell(t,j) for j in range(3,10)],.006,'93836a',2,7)
        for i in range(18):
            p=shell(tau*i/18,3).lerp(shell(tau*i/18,4),.55)
            rivet(p,'c19c62',.0046)
        egg((0,.077,1.851),(.015,.015,.008),iron,2,12,5)
        for i in range(7):
            t=1.79+i*.053
            cable([shell(t,j)+Y*.0025 for j in (3,4,5)],.0046,'a08555',2,5)
        for t in (1.8,2.095):
            for j in (3,5):rivet(shell(t,j)+Y*.006,'e1c28d',.004)
    if k==1:
        # Shaped, open hood, dark lining, running repair, wind-folded crown.
        egg((0,.075,1.689),(.101,.113,.113),shade,HAIR,22,13)
        for s in (-1,1):
            for i in range(12):
                a=i/12
                lock([(s*.02,.158,1.773),(s*(.041+.028*a),.184,1.728-.032*a),(s*(.078+.011*a),.141,1.677-.014*a),
                      (s*(.078+.02*a),.139,1.591+.016*a),(s*(.075+.013*a),.167,1.545+.04*a)],
                      .007,rng.choice(['503320','674429',hair,shade]),HAIR,5)
        def hood(t,r):
            s,c=sin(t),cos(t)
            opening=.118+.042*max(0,-s)
            w=opening+.052*sin(pi*r)**.85-.027*r
            z=1.625+s*(.135+.064*sin(pi*r)+.035*r)-.045*r+.01*cos(4*t+r)+.005*sin(7*t+2*r)
            y=.221-.054*abs(c)-.041*max(0,-s)-.39*r+.019*cos(3*t+r*2)+.042*max(0,s)
            return V((c*w+.013*sin(3*r+t)+.008*cos(6*t),y,z))
        N=56
        # In XZ tangents the forward normal is -Y so rings go toward the back.
        rr=[[hood(i*tau/N,j/16) for i in range(N)] for j in range(17)]
        part.add(rr,'67613c',0,True,caps=False)
        part.add([[p+V((-p.x*.05,.0,(1.625-p.z)*.074)) for p in row] for row in rr[::-1]],'382f20',0,True,caps=False)
        back=rr[-1]
        part.add([back,[p.lerp(V((0,-.179,1.587)),.41)-Y*.019 for p in back],[p.lerp(V((0,-.202,1.583)),.98) for p in back]],'645c38',0,True,caps=False)
        cable(rr[0]+[rr[0][0]],.007,'837447',0,7)
        for i in range(13):
            x=.008*i
            lock([(-.062,.138,1.733),(-.035+.45*x,.179,1.754-.006*sin(i)),(.032+.23*x,.196,1.728-x*.16),(.071,.164,1.701-x*.37)],.009,rng.choice([hair,'70452c','523622']),HAIR,5)
        for j in range(N):
            t=tau*j/N
            beam(hood(t,.006)+Y*.008,hood(t+.044,.013)+Y*.009,.0018,'d2ab6a',0,5)
        for t in (.86,2.37,3.54):
            cable([hood(t+.012*sin(j),j/16)+Z*.003 for j in range(17)],.003,'8c7446',0,6)
        # Single over-shoulder plait.
        for l in range(3):
            pts=[]
            for j in range(36):
                t=j/35
                a=t*7*pi+l*tau/3
                pts.append((.096+.068*t+.014*cos(a),.12+.187*sin(t*1.52)+.013*sin(a),1.621-.345*t))
            cable(pts,.014,['513222','694431','41251b'][l],HAIR,7)
        beam((.164,.304,1.26),(.164,.305,1.288),.026,'84633d',1,12)
        for i in range(7):lock([(.164,.305,1.27),(.165+.009*cos(i),.321,1.247),(.175+.02*sin(i),.317,1.203+.012*cos(i))],.009,hair)
    if k==2:
        # Parted silver hair with an asymmetric knot behind the left ear.
        egg((0,.062,1.697),(.100,.124,.114),'83776b',HAIR,28,16)
        for i in range(28):
            x=(i-14)*.0042
            lock([(x*.35,.173,1.735),(x*.67,.123,1.789+(.012*cos(i*2.7))),(x,.044,1.815-.21*abs(x)),(x,-.062,1.771),(x*.67,-.132,1.681)],.009,rng.choice(['aca395','897c6d','988f83']),HAIR,6)
        egg((-.021,-.078,1.652),(.095,.091,.092),'6f665d',HAIR,20,12)
        for s in (-1,1):
            for i in range(36):
                t=max(0,min(1,i/35+rng.uniform(-.026,.026)))
                z=1.731-.103*t**1.45+.006*cos(i*1.3)
                x=sin(t*1.43)*.084
                q=pt(x*s,z,-.004)
                pts=[q,(s*(x+.015+.007*cos(i)),q.y-.014,z+.026+.011*sin(i)),(s*(.029+.072*t+.007*sin(i)),.085,1.809-.116*t+.012*cos(i*.91)),
                     (s*(.036+.071*t+.01*cos(i)),.006,1.79-.136*t+.009*sin(2*i)),(s*(.055+.033*t),-.065,1.735-.116*t),
                     (-.018+s*.039,-.118,1.684-.054*t)]
                co=rng.choice(['94897d','b0a799','7f766c','c8c0af','81766b'])
                lock(pts,.0105,co,HAIR,7,5,.82)
                fine=[V(p)+V((s*.005,.005,.009)) for p in pts]
                lock(fine, .0014,'d4c6b0',HAIR,5)
            for i in range(13):
                t=i/13+.08*sin(i*1.6)
                lock([(s*.076,.137,1.729),(s*(.082+.017*t),.128,1.685),(s*(.09+.011*t),.138,1.654-.044*t),
                      (s*(.081+.033*t),.135-.103*t,1.609-.032*t),(s*(.082+.034*t+.014*sin(i)),.144-.138*t,1.56-.036*t+.018*cos(i))],
                     .0056,rng.choice([hair,'d3c4ac','aea495','867865']),HAIR,5)
        for j in range(27):
            t=tau*j/27
            v=V((cos(t),0,sin(t)))
            cent=V((-.021,-.078,1.652))
            lock([cent+v*.061+Y*.066,cent+v*(.092+.01*sin(j))+Y*.013,cent+v*.094-Y*.042,cent+v*.055-Y*.078+X*.028,cent-Y*.095+X*.038+Z*.018],
                 .012,rng.choice(['a3978d','7f7268','b3a896','968879']),HAIR,6)
        loop((-.021,-.069,1.652),X,Z,(.101,.104),.006,'a27842',2,28,6)
