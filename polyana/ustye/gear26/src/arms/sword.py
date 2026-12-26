"""E02 «Кромка». +Z toward tip, -Y is the inventory face, X spans quillons."""
from math import copysign
from props import Build


def blade(b):
    # height, half breadth at edge, thickness of one face, half width of fuller
    stations = [
        (.091, .0378, .0045, .0020), (.098, .0369, .0044, .0030),
        (.104, .0347, .0044, .0057), (.109, .0336, .0043, .0110),
        (.117, .0332, .0042, .0142), (.145, .0328, .0042, .0144),
        (.268, .0309, .0038, .0131), (.493, .0272, .00345, .0105),
        (.630, .0243, .00312, .0088), (.688, .0220, .0029, .0064),
        (.724, .0194, .00285, .0039), (.751, .0155, .00245, .0019),
        (.779, .0089, .0019, .0012), (.808, .00034, .00046, .00015),
    ]
    if b.low:
        stations = [stations[i] for i in [0,4,8,10,12,13]]
    rings = []
    for z, half, deep, gro in stations:
        channel = min(1.,max(0.,(z-.102)/.015),max(0.,(.765-z)/.050))
        if b.low:
            contour = [(0,.69), (gro,1.), (half,.069)]
        else:
            contour = [(0,1.-.39*channel),(.76*gro,1.-.243*channel),
                       (gro,1), (gro+.046*half,.995),(.91*half,.248),(half,.066)]
        right = [(x,-y*deep,z) for x,y in contour]
        left = [(-x,y,z) for x,y,z in reversed(right[1:])]
        front = left + right
        rings.append(front+[(x,-y,z) for x,y,z in reversed(front)])
    n = len(rings[0])//2
    b.loft('Steel · blade and fuller', rings,
           lambda i,k:'edge' if k%n == n-1 else 'blade',cap='edge', angle=21)


def cross_guard(b):
    stations = [(-.090,.0104,.0067),(-.088,.0122,.0089),
                (-.081,.0123,.0089),(-.036,.0137,.0098),(-.022,.0146,.0102),
                (0,.0149,.0107)]
    if b.low:
        stations=[stations[0],stations[1],stations[-1]]
    stations += [(-x,d,h) for x,d,h in reversed(stations[:-1])]
    rings=[]
    for x,d,h in stations:
        c = min(.0019,.23*h)
        sections = [(-d+c,-h),(d-c,-h),(d,-h+c),(d,h-c),
                    (d-c,h),(-d+c,h),(-d,h-c),(-d,-h+c)]
        rings.append([(x,y,.0868+z) for y,z in sections])
    b.loft('Steel · straight quillons', rings,
           lambda i,k:'edge' if k%2==1 or i in (0,len(rings)-2) else 'iron',
           cap='iron', angle=22)
    if not b.low:
        b.spin('Steel · shoulder',(0,0,0),
               [(.0678,.0235,.018),(.069,.0248,.0190),(.074,.0242,.0184),
                (.0785,.0227,.0167)],['iron','edge','iron'],16,(0,0,1),cap='iron')


def ferrules(b):
    for side in (-1,1):
        zv = .0665 if side>0 else -.0664
        rx = .0212 if side>0 else .0197
        ry = .017 if side>0 else .0158
        shape=[(-.0080,.939),(-.0065,1.),(.0065,1.),(.008,.94)]
        slots=['gold','brass','gold']
        if b.low:
            shape=[(-.008,1),(.012 if side>0 else .0095,1)]
            slots=['brass']
        b.spin('Brass · '+('upper' if side>0 else 'lower')+' binding',(0,0,zv),
               [(z,k*rx,k*ry) for z,k in shape],slots,b.step(16,8),(0,0,1),cap='brass',
               angle=b.step(34,63))


def wheel(b):
    center = (0,0,-.109)
    profile = [(-.0148,.0339),(-.0144,.0358),(-.0108,.03875),
               (.0108,.03875),(.0144,.0358),(.0148,.0339)]
    if b.low:
        profile = [(-.014,.0388),(.014,.0388)]
    b.spin('Steel · wheel', center,profile,
           ['iron'] if b.low else ['iron','edge','iron','edge','iron'],
           b.step(28,12),(0,-1,0),cap='iron',angle=34)
    for s in (-1,1):
        if not b.low:
            b.spin('Steel · pin seat '+str(s), (0,.0145*s,-.109),
                   [(-.00065,.0104),(.00032,.0105),(.00084,.0099)],'iron',
                   12,axis=(0,s,0))
        b.stud('Brass · pin '+str(s),(0,.01456*s,-.109),.00955,(0,s,0),True,b.step(16,6))


def make(low, maps):
    b = Build('E02',low,maps)
    blade(b)
    cross_guard(b)
    ferrules(b)
    wheel(b)
    b.grip('Oxblood',.0608,.018,.0145,5)
    return b
