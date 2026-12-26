"""Additional geological features for the fork. Run via strata.py."""
def perch():
    bed,lip,roost=Batch(),Batch(),Batch()
    for j in range(11):
        x=-2.3+j*.46
        y=-.35+.24*sin(j*1.72)
        h=U(1.6,2.4)-.27*abs(x)
        block(bed,x,y,-.35,U(.8,1.4),U(.84,1.39),h,.18*x,3,True,8,signum(x)*.13,.14,0)
    # White hood, lower ledge and clear air between them.
    block(lip,-.17,-.55,2.31,5.75,2.95,1.19,.04,2,True,13,-.058,.16,1)
    block(lip,-.29,-.72,2.16,4.91,2.57,.48,-.044,11,True,11,-.135,.24,2)
    for x in [-2.12,-1.92,1.93,2.14]:
        block(bed,x,-.59,-.34,.9,1.66,3.52,U(-.32,.19),0,True,9,.09,.04,14)
    block(bed,-.2,-.68,1.04,3.21,2.04,.37,.025,1,True,9,.04,.12,2)
    # A branch-like limestone blade for claw clearance.
    block(roost,.0,-1.39,1.214,2.61,.91,.202,.03,0,True,10,.014,.10,11)
    block(roost,.0,-1.66,1.292,1.13,.26,.125,0.,1,False,9,0.,0.,5)
    for i in range(22):
        x=U(-2.22,2.21);y=-1.24+.15*abs(x)
        w=U(.12,.43)
        block(lip,x,y,2.055,w,w*.69,.51,U(-.31,.31),pick([2,5,11]),False,6,.22,.11,1)
    bed.finish('G04_Bracket');lip.finish('G04_WhiteHood');roost.finish('G04_Roost')
def signum(x):return -1. if x<0 else 1.
def taper(batch,x,y,z,w,h,lean,cut,tint,flat=False):
    vs=[];fs=[];ms=[]
    n=10
    phi=U(0,6.)
    rim=[U(.88,1.1) for i in range(n)]
    rings=[(.0,1.21),(.13,1.0),(.32,.68),(.44,.62),(.53,.59),(.57,.61),(.74,.49),(.86,.43),(.95,.39),(1.,.345 if cut else .098)]
    if flat:rings=[(0.,1.),(.13,.96),(.42,.91),(.61,.8),(.81,.66),(.91,.52),(.97,.37),(1.,.16)]
    for j,(f,s) in enumerate(rings):
        for i in range(n):
            angle=phi+tau*i/n
            k=rim[i]*w*.5*s
            u,v=k*cos(angle),k*sin(angle)
            vs.append((x+u+lean*f,y+v*(.65 if flat else .96)+.08*w*f*f,z+h*f+(u*.3+v*.31 if cut and j>len(rings)-3 else .01*h*sin(i)*f)))
            if j:
                p=n*(j-1)+i;q=n*(j-1)+(i+1)%n
                fs.append((p,q,q+n,p+n))
                ms.append(tint if j!=5 else (5 if not flat else 11))
    fs.append(tuple(reversed(range(n))))
    ms.append(4)
    start=(len(rings)-1)*n
    fs.append(tuple(start+i for i in range(n)))
    ms.append(11 if cut else tint)
    batch.add(vs,fs,ms)
def flowstone():
    a,b=Batch(),Batch()
    for j in range(19):
        x=-1.85+j*.202
        swell=.56+.31*cos(j*.72)
        taper(a,x,0.,-.18,U(.78,1.2),.49+swell,-.13,False,pick([1,2,11]),True)
        taper(a,x+.09,-.36,-.16,U(.65,1.02),.39+swell*.68,-.08,False,pick([1,2,11]),True)
        for k in range(5):
            taper(b,x+.041*k,-.51-U(.0,.11),-.1,U(.13,.33),.2+swell*U(.41,.69),-.063,False,pick([1,2,2,11,13]),True)
    a.finish('G05_Travertine');b.finish('G05_Flutes')
def stalagmites():
    a,b=Batch(),Batch()
    for x,y,w,h in [(-.13,.02,1.18,1.89),(-.74,-.13,.71,1.23),(.64,.02,.71,1.44),(-1.32,-.32,.48,.71),(.96,-.41,.63,.94),(.25,-.61,.57,.74)]:
        taper(a,x,y,-.18,w,h,.176*h,True,pick([1,2,12,14]))
        for j in range(5):
            p=U(0.,tau);r=U(.49,.74)*w
            h2=h*U(.18,.48)
            taper(b,x+r*cos(p),y+r*sin(p),-.075,U(.21,.41),h2,h2*.18,j%3!=0,pick([1,2,11,14]))
    a.finish('G06_Truncated');b.finish('G06_Buds')
def burrow():
    # A 29 cm wide lip. The inside of the roof is entirely above 270 mm.
    a,b,c=Batch(),Batch(),Batch()
    for side in (-1,1):
        for j in range(3):
            block(a,side*(.326+.112*j),.015*j,-.05,.256,.43+j*.084,.404-.084*j,.19*side,13,True,8,0.,.05,1)
    vs=[]
    for z,scale_v in [(0.27,1.),(.31,1.024),(.368,.84)]:
        for x,y in [(-.533,-.091),(-.31,-.145),(.25,-.145),(.46,-.08),(.505,.08),(.36,.145),(-.31,.145),(-.55,.09)]:
            vs.append((x*scale_v,y,z if z<.35 else z+U(-.014,.016)))
    fs=[tuple(reversed(range(8)))];ms=[4]
    for j in range(2):
        for k in range(8):
            i=j*8+k;l=j*8+(k+1)%8
            fs.append((i,l,l+8,i+8));ms.append(pick([4,13,0,1]))
    fs.append(tuple(range(16,24)));ms.append(13)
    b.add(vs,fs,ms)
    for i in range(139):
        x=U(-.45,.42);y=U(-.108,.108)
        if abs(x)>.31:y*=.53
        w=U(.025,.107)
        block(c,x,y,.339,w,w*.74,U(.025,.071),U(0,pi),pick([12,12,13,6,1,14]),False,6)
    for i in range(42):
        x=pick([-1,1])*U(.33,.56)
        y=U(-.27,.33)
        w=U(.029,.11)
        block(c,x,y,-.012,w,w*.74,U(.016,.064),U(0,pi),pick([13,6,1,14]),False,6)
    a.finish('B01_Jambs');b.finish('B01_Lip');c.finish('B01_Litter')
builders.update({'G04':perch,'G05':flowstone,'G06':stalagmites,'B01':burrow})
