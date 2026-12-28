import bpy, math

S = 0.001
col = bpy.context.collection

def solid(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x*S, y*S, z*S) for x, y, z in verts], [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)

def lathe(name, prof, seg=32, ang=0.0):
    V, F = [], []
    n = len(prof)
    for r, z in prof:
        for j in range(seg):
            a = ang + 2*math.pi*j/seg
            V.append((r*math.cos(a), r*math.sin(a), z))
    for k in range(n-1):
        for j in range(seg):
            a = k*seg + j
            b = k*seg + (j+1) % seg
            F.append((a, b, b+seg, a+seg))
    F.append(tuple(reversed(range(seg))))
    F.append(tuple((n-1)*seg + j for j in range(seg)))
    solid(name, V, F)

def prism_y(name, poly, y0, y1):
    n = len(poly)
    V = [(x, y0, z) for x, z in poly] + [(x, y1, z) for x, z in poly]
    F = [tuple(range(n)), tuple(n+i for i in reversed(range(n)))]
    for i in range(n):
        j = (i+1) % n
        F.append((i, n+i, n+j, j))
    solid(name, V, F)

def stud_y(name, x, z, r, y0, y1, seg=16):
    p = [(x + r*math.cos(2*math.pi*i/seg),
          z + r*math.sin(2*math.pi*i/seg)) for i in range(seg)]
    prism_y(name, p, y0, y1)

def dshape(w, h, n):
    return [(w*math.cos(math.pi*i/n), 377.0 + h*math.sin(math.pi*i/n))
            for i in range(n+1)]

def oval_ring(name, a, b, r, yc, zc, N=40, M=12):
    V, F = [], []
    for i in range(N):
        th = 2*math.pi*i/N
        cx = a*math.cos(th)
        cz = zc + b*math.sin(th)
        nx = b*math.cos(th)
        nz = a*math.sin(th)
        L = math.hypot(nx, nz)
        nx, nz = nx/L, nz/L
        for j in range(M):
            ph = 2*math.pi*j/M
            V.append((cx + r*math.sin(ph)*nx,
                      yc + r*math.cos(ph),
                      cz + r*math.sin(ph)*nz))
    for i in range(N):
        for j in range(M):
            F.append((i*M+j, ((i+1) % N)*M+j,
                      ((i+1) % N)*M+(j+1) % M, i*M+(j+1) % M))
    solid(name, V, F)

# Blade
W, C, T, E = 166.0, 100.0, 23.0, 1.5
z0, z1, zc, zt = 393.0, 2020.0, 2130.0, 2200.0
wc = W*(zt-zc)/(zt-z1)

def b_ring(z, c):
    return [(-W, -E, z), (-c, -T, z), (c, -T, z), (W, -E, z),
            (W, E, z), (c, T, z), (-c, T, z), (-W, E, z)]

V = b_ring(z0, C) + b_ring(z1, C) + [
    (-wc, -E, zc), (0, -T, zc), (wc, -E, zc),
    (wc, E, zc), (0, T, zc), (-wc, E, zc), (0, 0, zt)]
F = [(7, 6, 5, 4, 3, 2, 1, 0)]
for i in range(8):
    F.append((i, (i+1) % 8, 8 + (i+1) % 8, 8+i))
F += [(9, 10, 17), (13, 14, 20),
      (8, 9, 17), (8, 17, 16), (10, 11, 18), (10, 18, 17),
      (12, 13, 20), (12, 20, 19), (14, 15, 21), (14, 21, 20),
      (11, 12, 19, 18), (15, 8, 16, 21)]
for i in range(6):
    F.append((16+i, 16 + (i+1) % 6, 22))
solid("Blade", V, F)

# Guard cheeks and concentric reliefs
d = dshape(105.0, 101.0, 24)
prism_y("GuardCheekFront", d, -37.0, -22.0)
prism_y("GuardCheekBack", d, 22.0, 37.0)
r = dshape(71.4, 68.7, 20)
prism_y("GuardReliefFront", r, -42.0, -36.5)
prism_y("GuardReliefBack", r, 36.5, 42.0)

# Guard loop and mounting stud
oval_ring("RingGuardLoop", 12.6, 28.6, 3.4, -47.5, 427.0)
stud_y("StudLoopMount", 0.0, 455.6, 4.2, -53.0, -36.0, 20)

# Guard rivets
stud_y("StudGuardFrontA", 88.0, 407.0, 3.6, -43.5, -36.0)
stud_y("StudGuardFrontB", -88.0, 407.0, 3.6, -43.5, -36.0)
stud_y("StudGuardBackA", 88.0, 407.0, 3.6, 36.0, 43.5)
stud_y("StudGuardBackB", -88.0, 407.0, 3.6, 36.0, 43.5)

# Grip core and ferrules
lathe("GripLeather", [(18.4, 76.0), (18.4, 381.0)])
lathe("GripFerruleLower", [
    (17.0, 58.0), (22.5, 60.0), (25.4, 64.0), (25.8, 68.5),
    (23.2, 72.5), (21.2, 76.0), (20.7, 80.0), (21.0, 86.0)])
lathe("GripFerruleUpper", [
    (20.8, 362.0), (21.2, 366.0), (22.4, 370.0), (24.3, 374.5),
    (25.4, 378.0), (25.6, 381.0), (24.8, 384.0), (23.0, 387.0),
    (20.5, 390.0), (18.0, 393.0), (17.0, 394.0)])

# 12 diagonal overlapping wrap turns
seg = 32
for i in range(12):
    zb = 81.0 + i*23.8
    zt2 = zb + 26.0
    ri = 18.1
    ro = 20.30 + 0.025*i
    tilt = 0.26
    V, F = [], []
    for j in range(seg):
        a = 2*math.pi*j/seg
        xi, yi = ri*math.cos(a), ri*math.sin(a)
        xo, yo = ro*math.cos(a), ro*math.sin(a)
        V += [(xi, yi, zb + tilt*xi), (xo, yo, zb + tilt*xo),
              (xo, yo, zt2 + tilt*xo), (xi, yi, zt2 + tilt*xi)]
    for j in range(seg):
        b = 4*j
        b2 = 4*((j+1) % seg)
        F += [(b+1, b2+1, b2+2, b+2), (b, b+3, b2+3, b2),
              (b, b2, b2+1, b+1), (b+3, b+2, b2+2, b2+3)]
    solid("WrapTurn%02d" % (i+1), V, F)

# Faceted octagonal pommel
ca = math.cos(math.pi/8)
pp = [(54.0, 0.0), (62.0, 3.0), (78.0, 7.5), (82.5, 12.0),
      (83.0, 20.0), (78.0, 29.0), (66.0, 36.0), (55.0, 41.0),
      (41.0, 48.0), (36.0, 55.0), (33.0, 63.0), (30.0, 67.0)]
lathe("Pommel", [(af/(2*ca), z) for af, z in pp], 8, math.pi/8)
