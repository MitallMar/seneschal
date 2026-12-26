"""E11 «Спуск». Grip at zero, front normal -Y. Profile traced by landmarks
from the inventory drawing. The reverse, thickness and hardware are new."""
from math import hypot, sin, cos, copysign
from props import Build


def bow(x):
    return -.095+.024*(x/.241)**2


def outline(low):
    # One side, clockwise from the middle of the top rail.
    p = [(0,.255),(.085,.2547),(.139,.255),(.14909,.25367),(.1585,.24978),
         (.16658,.24358),(.22928,.17999),(.23564,.1717),(.239637,.16205),(.241,.1517),
         (.240,.121),(.238,.058),(.233,-.034),(.226,-.093),(.221,-.13),
         (.213,-.167),(.201,-.205),(.184,-.247),(.161,-.288),
         (.134,-.323),(.104,-.356),(.070,-.389),(.046,-.4088),
         (.026,-.426),(.013,-.43296),(0,-.435)]
    if low:
        p = [p[i] for i in [0,2,5,6,9,12,15,17,19,21,23,25]]
    p += [(-x,z) for x,z in reversed(p[1:-1])]
    result=[]
    for i,(x,z) in enumerate(p):
        a,b=p[i-1],p[(i+1)%len(p)]
        ux,uz=x-a[0],z-a[1]
        vx,vz=b[0]-x,b[1]-z
        l,m=hypot(ux,uz),hypot(vx,vz)
        nx,nz=-(uz/l+vz/m),ux/l+vx/m
        scale=2/(nx*(-uz/l)+nz*(ux/l))
        result.append((x,z,nx*scale/2,nz*scale/2))
    return result


def border(b, og):
    # Continuous leather over the end grain and folded over both faces.
    cross=[(.0315,.00075),(.0310,-.0031),(.027,-.0052),
           (.005,-.0058),(0,.0007),(0,.0117),(.0042,.017),
           (.021,.0173),(.0243,.0121),(.008,.0108),(.008,.001)]
    if b.low:
        cross=[(.0305,-.0045),(.0002,-.0049),(.0002,.017),(.026,.016)]
    rings=[]
    for i,(x,z,nx,nz) in enumerate(og):
        ring=[]
        for d,y in cross:
            xx = x-nx*d
            y0 = bow(xx)+y
            wear = .00055*sin(31*x+28*z)*sin(16*z-36*x)
            ring.append((xx,y0+wear,z-nz*d))
        rings.append(ring)
    b.loft('Rawhide · folded edging',rings,
           lambda i,k:'hide' if b.low or k not in (0,8,9,10) else 'strap',
           angle=b.step(53,27),closed=True)
    if b.low:
        return
    for side in (-1,1):
        # A second piece of hide follows the whole corner under the iron. Its
        # short ends overlap the vertical and horizontal strips diagonally.
        ends=[]
        for i in range(2,11):
            x,z,nx,nz = og[i]
            row=[]
            for d,y in [(.031,-.002),(.0309,-.005),(.027,-.0067),
                        (.004,-.007),(-.0009,-.0027),(-.0009,.014),
                        (.002,.0174),(.021,.0188),(.024,.017),(.024,.013),
                        (.005,.011),(.005,.001)]:
                xx=x-nx*d
                zz=z-nz*d
                if i==2:
                    xx += .35*d-.015
                if i==10:
                    zz += .57*d
                row.append((side*xx,bow(xx)+y,zz))
            ends.append(row)
        b.loft('Rawhide · lap '+str(side),ends,'hide',cap='strap',angle=53)


def planks(b, og):
    p=[(x-.014*nx,z-.014*nz) for x,z,nx,nz in og]
    xmax=max(x for x,z in p)-.00012
    joints=[] if b.low else [-.126,-.052,.056,.129]
    cuts=[-xmax]+joints+[xmax]
    def ends(x):
        hits=[]
        for i,(xa,za) in enumerate(p):
            xb,zb=p[i-1]
            if abs(xb-xa)>.0000001 and min(xa,xb)<=x<=max(xa,xb):
                hits.append(za+(zb-za)*(x-xa)/(xb-xa))
        return min(hits),max(hits)
    for j,(xa,xb) in enumerate(zip(cuts,cuts[1:])):
        gap=.00032
        l=xa+(gap if j else 0)
        r=xb-(gap if j+1<len(cuts)-1 else 0)
        xs=[l,r]
        if not b.low:
            if j:
                xs.append(l+.0021)
            if j+1<len(cuts)-1:
                xs.append(r-.0021)
        for x,z in p:
            if l+.001<x<r-.001 and min(abs(x-t) for t in xs)>.001:
                xs.append(x)
        if b.low:
            xs=[x for x in xs if abs(x)>.06 or abs(x)<.005]
        else:
            xs+=[x for x in (-.175,-.085,.00,.087,.168)
                 if l+.007<x<r-.007 and min(abs(x-t) for t in xs)>.006]
        rings=[]
        for x in sorted(xs):
            za,zb=ends(x)
            bevel=.002 if (x==l and j or x==r and j+1<len(cuts)-1) else 0
            offset=(j%3)*.00031
            f=bow(x)+bevel+offset
            back=bow(x)+.0132-bevel*.49
            rings.append([(x,f,zb),(x,f,za),(x,back,za),(x,back,zb)])
        b.loft('Heartwood · board '+str(j+1),rings,
               lambda i,k:'board' if k in (0,2) else 'strap',cap='shadow',angle=24)
    for j,x in enumerate(joints):
        za,zb=ends(x)
        f=bow(x)+.0035
        rings=[[(x+a,f+d,z) for a,d in ((-.0011,0),(.0011,0),(.0011,.0065),(-.0011,.0065))]
               for z in [za+.003,zb-.003]]
        b.loft('Heartwood · spline '+str(j+1),rings,'shadow',angle=0)


def umbo(b):
    h=b.step(28,12)
    root=(0,-.095,0)
    plate=[(-.0048,.0797),(.0041,.0797),(.0058,.0784),(.0061,.0772)]
    if b.low:
        plate=plate[:2]
    b.spin('Iron · flange',root,plate,['iron','edge','iron'],h,cap='iron',angle=31)
    shell=[(.005,.0608),(.0085,.0600),(.016,.0584),(.024,.0552),
           (.032,.0507),(.040,.0442),(.0468,.0368),(.0521,.0288),(.0562,.0173),(.058,.008)]
    if b.low:
        shell=[(.0026,.0608)]+[shell[i] for i in [4,6,8]]
    b.spin('Iron · umbo',root,shell,'boss',h,cap='boss',angle=b.step(38,59))
    for j,(x,z) in enumerate([(.0686,0),(0,.0686),(-.0686,0),(0,-.0686)]):
        b.stud('Brass · boss pin '+str(j+1),(x,-.101,z),.0077,(0,-1,0),True,b.step(12,5))
        if not b.low and j in (0,2):
            b.stud('Iron · boss pin back '+str(j+1),(x,bow(x)+.013,z),.0056,(0,1,0),False,9)


def bevel_plate(b, label, center, dx, dz, w, h, place, material, rim):
    # mm-scale bevel turned back towards the wood.
    rings=[]
    for y, bevel in ([(0,0),(.0048,0)] if b.low else
                     [(-.0008,.0006),(.0004,0),(.0046,0),(.0058,.00135)]):
        ring=[]
        for a,c in [(-1,-1),(-1,1),(1,1),(1,-1)]:
            p=a*(w*.5-bevel)
            q=c*(h*.5-bevel)
            x=center[0]+dx*p-dz*q
            z=center[1]+dz*p+dx*q
            ring.append((x,place(x,y),z))
        rings.append(ring)
    b.loft(label,rings,lambda i,k: rim if i==2 else material,cap=material,angle=19)


def fixings(b):
    for side in (-1,1):
        cx,cz=side*.1867,.199
        dx,dz=.689*side,-.725
        bevel_plate(b,'Iron · corner '+str(side),(cx,cz),dx,dz,.095,.023,
                    lambda x,y:bow(x)-b.step(.0067,.0025)-y,'iron','edge')
        if not b.low:
            for j,pos in enumerate((-.034,.034)):
                x,z=cx+pos*dx,cz+pos*dz
                b.stud('Iron · clip '+str(side)+'-'+str(j),
                       (x,bow(x)-.0122,z),.00675, (.826*x,-1,0), n=10)
                b.stud('Iron · clip back '+str(side)+'-'+str(j),
                       (x,bow(x)+.0186,z),.005,(-.826*x,1,0), n=8)
    if not b.low:
        for i,(x,z) in enumerate([(0,.239),(0,-.416),(.217,-.043),(-.217,-.043)]):
            b.stud('Iron · edging '+str(i),(x,bow(x)-.0055,z),.0076,(.826*x,-1,0))
            b.stud('Iron · edging back '+str(i),(x,bow(x)+.0165,z),.006,(-.826*x,1,0), n=10)


def bridge(b):
    for side in (-1,1):
        if not b.low:
            bevel_plate(b,'Iron · mounting plate '+str(side), (0,.099*side),1,0,.066,.044,
                        lambda x,y:bow(x)+.0132+y,'iron','edge')
            for k in (-1,1):
                b.stud('Iron · back rivet '+str(side)+'-'+str(k),(.023*k,-.076,.099*side),
                       .0057,(0,1,0),n=10)
        path=[(-.084,.097,.014,0),(-.07,.097,.0128,0),
              (-.018,.097,.0108,0),(-.008,.094,.0105,.32),
              (-.002,.087,.0112,1.12),(0,.075,.0118,1.571)]
        if b.low:
            path=[path[i] for i in (0,2,4,5)]
        rings=[]
        for y,z,r,angle in path:
            if b.low:
                cross=[(-1,-1),(1,-1),(1,1),(-1,1)]
            else:
                cross=[(-.82,-1),(.82,-1),(1,-.78),(1,.78),(.82,1),(-.82,1),(-1,.78),(-1,-.78)]
            rings.append([(r*u,y+.008*v*sin(angle),side*(z+.008*v*cos(angle))) for u,v in cross])
        b.loft('Iron · folded bracket '+str(side),rings,
               lambda i,k:'edge' if k%2 and not b.low else 'iron',cap='iron',angle=29)
        if not b.low:
            b.spin('Iron · grip ferrule '+str(side),(0,0,.076*side),
                   [(-.005,.0165,.0153),(-.004,.0173,.0162),(.005,.0171,.0156),(.007,.0156,.0145)],
                   ['edge','iron','edge'],16,(0,0,1),cap='iron')
    b.grip('Grip',.0768,.0165,.015,6)


def sling(b):
    rings=[]
    count=b.step(12,6)
    for i in range(count+1):
        t=i/count*2.-1.
        x=.141*t
        z=-.165-.061*(1-t*t)
        y=bow(x)+.014+.027*(1.-t*t)**1.3
        nx=-.82*t
        length=hypot(nx,1)
        if b.low:
            section=[(-1,-1),(1,-1),(1,1),(-1,1)]
        else:
            section=[(-.96,-1),(.96,-1),(1,-.62),(1,.62),(.96,1),(-.96,1),(-1,.62),(-1,-.62)]
        rings.append([(x+.014*nx*u/length,y+.0024*v,z+.014*u/length) for u,v in section])
    b.loft('Leather · carrying strap',rings,
           lambda i,k:'lip' if k%2 and not b.low else 'strap',cap='strap',angle=35)
    if not b.low:
        for side in (-1,1):
            x=.134*side
            b.stud('Brass · sling rivet '+str(side),(x,bow(x)+.017,-.169),.0055,(0,1,0),True,n=10)
            dx=.8*side
            dz=.6
            bevel_plate(b,'Leather · sling loop '+str(side),(.108*side,-.19),dx,dz,.013,.032,
                        lambda x,y:bow(x)+.022+y,'leather','lip')


def make(low, maps):
    b = Build('E11',low,maps)
    profile=outline(low)
    planks(b,profile)
    border(b,profile)
    umbo(b)
    fixings(b)
    bridge(b)
    sling(b)
    return b
