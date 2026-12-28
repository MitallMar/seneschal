from math import pi, sin, cos, sqrt

def q(v):
    if abs(v) < 5e-7:
        v = 0.0
    s = f"{v:.6f}".rstrip('0').rstrip('.')
    if s in ('', '-0'):
        s = '0'
    return s if '.' in s else s + '.0'

def pstr(pts):
    return '[' + ','.join(f'({q(x)},{q(y)})' for x, y in pts) + ']'

def emit(name, rings, *tr):
    arr = '[' + ','.join(f'({q(z)},{pstr(p)})' for z, p in rings) + ']'
    tail = ''.join(' | ' + t for t in tr)
    print(f'{name} = loft({arr}){tail} | flat()')

def rot(x, y, z):
    return f'rot({q(x)},{q(y)},{q(z)})'

def mv(x, y, z):
    return f'move({q(x)},{q(y)},{q(z)})'

def circle(r, n=24, cx=0.0, cy=0.0):
    return [(cx + r*cos(2*pi*k/n), cy + r*sin(2*pi*k/n)) for k in range(n)]

def octa(hw):
    R = hw / cos(pi/8)
    return [(R*cos(pi/8 + pi/4*k), R*sin(pi/8 + pi/4*k)) for k in range(8)]

def dprof(rx, ry, n=24 if globals().get("polish") else 8):
    return [(-rx, 0.0), (rx, 0.0)] + [
        (rx*cos(pi*k/n), ry*sin(pi*k/n)) for k in range(1, n)
    ]

def bprof(w, c, t, e):
    return [(-w,-e), (-c,-t), (c,-t), (w,-e),
            (w,e), (c,t), (-c,t), (-w,e)]

print('units("m")')

# One-piece blade: dark central slab ends at z=2.070, silver facets run to the tiny point cap.
br = [
    (0.393, 0.166,    0.100,  0.023,    0.0015),
    (2.020, 0.166,    0.100,  0.023,    0.0015),
    (2.070, 0.119889, 0.0001, 0.023,    0.0015),
    (2.110, 0.083,    0.0001, 0.016046, 0.001085),
    (2.160, 0.036889, 0.0001, 0.007354, 0.000565),
    (2.200, 0.0003,   0.0001, 0.0004,   0.00015),
]
if globals().get('polish'):
    br=br[:2]+[(2.128,.06640,.00024,.023,.0015),
              (2.200,.00030,.00016,.00024,.00010)]
emit('BladeSlab', [(z, bprof(w, c, t, e)) for z, w, c, t, e in br])

# D-shaped guard cheeks and raised concentric reliefs.
d1 = dprof(0.105, 0.101)
d2 = dprof(0.068, 0.0655)
emit('GuardCheekFront', [(0.0, d1), (0.018, d1)], rot(90,0,0), mv(0,-0.022,0.377))
emit('GuardCheekBack',  [(0.0, d1), (0.018, d1)], rot(90,0,0), mv(0, 0.040,0.377))
emit('GuardReliefFront',[(0.0, d2), (0.007, d2)], rot(90,0,0), mv(0,-0.040,0.377))
emit('GuardReliefBack', [(0.0, d2), (0.007, d2)], rot(90,0,0), mv(0, 0.047,0.377))

# Guard rivets: shaft and peened head, front and back.
pin = [
    (0.0,   circle(0.0030, 12)),
    (0.0045,circle(0.0030, 12)),
    (0.0055,circle(0.0046, 12)),
    (0.0060,circle(0.0040, 12)),
]
for nm, x, side, ang in [
    ('StudGuardF1',-0.043,-1, 90), ('StudGuardF2', 0.043,-1, 90),
    ('StudGuardB1',-0.043, 1,-90), ('StudGuardB2', 0.043, 1,-90),
]:
    y = -0.045 if side < 0 else 0.045
    emit(nm, pin, rot(ang,0,0), mv(x, y, 0.392))

# Oval wire loop: 32 x 64 mm outside, 7 mm wire, built as two closed half-arches.
zc = 0.4275
a, b = 0.0125, 0.032
yc, wr = -0.0535, 0.0035
for sgn, nm in [(-1, 'RingLoopLeft'), (1, 'RingLoopRight')]:
    rings = []
    for i in range(15):
        t = -1.0 + 2.0*i/14.0
        cx = sgn * a * sqrt(max(0.0, 1.0 - t*t))
        rings.append((zc + b*t, circle(wr, 16, cx, yc)))
    emit(nm, rings)

# Loop mounting studs through the loop's top and bottom returns.
mount = [
    (0.0,  circle(0.0030, 12)),
    (0.011,circle(0.0030, 12)),
    (0.012,circle(0.0050, 12)),
    (0.014,circle(0.0045, 12)),
]
emit('StudLoopTop',    mount, rot(90,0,0), mv(0,-0.045, zc + b))
emit('StudLoopBottom', mount, rot(90,0,0), mv(0,-0.045, zc - b))

# Leather grip core.
emit('GripCore', [(0.076, circle(0.0185, 24)), (0.381, circle(0.0185, 24))])

# Shaped, flared ferrules at both ends of the grip.
lf = [
    (0.074,0.0250), (0.079,0.0272), (0.086,0.0245),
    (0.097,0.0238), (0.106,0.0252), (0.114,0.0266),
]
emit('GripFerruleLower', [(z, circle(r, 24)) for z, r in lf])
uf = [
    (0.346,0.0266), (0.354,0.0245), (0.365,0.0235),
    (0.374,0.0248), (0.381,0.0276), (0.386,0.0262),
]
emit('GripFerruleUpper', [(z, circle(r, 24)) for z, r in uf])

# Twelve tightly overlapping, diagonally sloped raised wrap turns.
al = 6.0 * pi / 180.0
h = 0.0235
wrr = [
    (0.0,   circle(0.0190, 24)),
    (0.0025,circle(0.0205, 24)),
    (0.0210,circle(0.0205, 24)),
    (0.0235,circle(0.0190, 24)),
]
mx, mz = -0.5*h*sin(al), -0.5*h*cos(al)
for i in range(12):
    zz = 0.116 + i*0.0208
    emit(f'WrapTurn{i+1:02d}', wrr, rot(0,6,0), mv(mx, 0.0, zz + mz))

# Faceted octagonal pommel: neck, flare, squat 83 mm jewel, stepped chamfered base.
pw = [
    (0.000,0.0260), (0.005,0.0330), (0.012,0.0415), (0.049,0.0415),
    (0.060,0.0370), (0.066,0.0300), (0.074,0.0230), (0.094,0.0230),
]
emit('PommelJewel', [(z, octa(hw)) for z, hw in pw])
