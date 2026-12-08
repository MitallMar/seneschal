# Пол шатра: циновка-круг и два ковра (статичный меш SM_Tent_Floor). См, Z вверх, центр шатра, вход в +X.
import sys, os, math
OUT = sys.argv[1] if len(sys.argv) > 1 else 'tent'
V = []; T = []; F = []   # F: (mat, [(v,t)...])
from tent_ground import gz   # пол ложится на рельеф (TENT_GROUND), без файла = ровно
def v(p, uv): V.append((p[0], p[1], p[2] + gz(p[0], p[1]))); T.append(uv); return len(V)
def quad(mat, a, b, c, d): F.append((mat, [a, b, c])); F.append((mat, [a, c, d]))
R_FLOOR = 241.0; MAT_TILE = 40.0   # циновка под самую стену (её низ ~240,7 см)
# --- циновка: диск из колец (UV в метрах/плитке)
rings = []
NR = 24; NA = 96
for j in range(NR + 1):
    r = R_FLOOR*j/NR
    rings.append([v((r*math.cos(2*math.pi*i/NA), r*math.sin(2*math.pi*i/NA), 0.25),
                    (r*math.cos(2*math.pi*i/NA)/MAT_TILE, r*math.sin(2*math.pi*i/NA)/MAT_TILE)) for i in range(NA)])
for j in range(NR):
    for i in range(NA):
        a, b = rings[j][i], rings[j][(i + 1) % NA]; c, d = rings[j+1][(i + 1) % NA], rings[j+1][i]
        if j == 0: F.append(('Tent_FloorMat', [a, d, c]))
        else: quad('Tent_FloorMat', a, d, c, b)
# --- подзор: полоса парусины по низу стены, загнута внутрь на пол (закрывает стык пола и стены изнутри)
#     низ на циновке r=228, верх прижат к стене изнутри (стена на высоте 9 см ~ r 237,3)
NS = 192
lip = []
for k, (r, z) in enumerate(((228.0, 0.45), (233.5, 1.2), (236.6, 9.0))):
    lip.append([v((r*math.cos(2*math.pi*i/NS), r*math.sin(2*math.pi*i/NS), z),
                  (16*i/NS, 10 + 0.05*k)) for i in range(NS + 1)])
for j in range(2):
    for i in range(NS):
        quad('Tent_Wall', lip[j][i], lip[j+1][i], lip[j+1][i+1], lip[j][i+1])
# --- ковёр: верх (рисунок), кромка 0.8 см; бахрома — альфа в текстуре, без толщины
def rug(mat, cx, cy, ang, L, Wd, z0, fringe_frac):
    """L — длина вдоль оси ковра с бахромой (V текстуры), Wd — ширина (U). fringe_frac — доля V под бахрому с каждого конца."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def P(u, t, z):   # u 0..1 поперёк, t 0..1 вдоль
        x = (t - 0.5)*L; y = (u - 0.5)*Wd
        return (cx + x*ca - y*sa, cy + x*sa + y*ca, z)
    nu, nt = 8, 16; top = {}
    for i in range(nu + 1):
        for k in range(nt + 1):
            u, t = i/nu, k/nt
            # ворс над циновкой; бахрома лежит ниже, на циновке
            fr = min(t, 1 - t) < fringe_frac
            top[i, k] = v(P(u, t, z0 + (0.35 if fr else 0.9)), (u, t))
    for i in range(nu):
        for k in range(nt):
            quad(mat, top[i, k], top[i, k+1], top[i+1, k+1], top[i+1, k])   # нормаль вверх
    # кромка (толщина ворса) по длинным сторонам
    for i in (0, nu):
        for k in range(nt):
            t0, t1 = k/nt, (k + 1)/nt
            if min(t0, 1 - t1) < fringe_frac - 1e-6: continue
            u = i/nu
            a = v(P(u, t0, z0 + 0.9), (u, t0)); b = v(P(u, t1, z0 + 0.9), (u, t1))
            c = v(P(u, t1, z0 + 0.05), (u, t1)); d = v(P(u, t0, z0 + 0.05), (u, t0))
            quad(mat, a, b, c, d) if i == nu else quad(mat, a, d, c, b)
    corners = [P(u, t, 0) for u in (0, 1) for t in (0, 1)]
    return max(math.hypot(p[0], p[1]) for p in corners)
# ковёр А: поле 160×300 + бахрома 10 см с концов → длина 320, текстура 1024×2048 (бахрома 64 px = 1/32)
ra = rug('Tent_RugA', 20.0, -8.0, 0.0, 320.0, 160.0, 0.0, 64/2048)
# ковёр Б: 110 × (102 + 2×8) см у боковой стены, не заходит на ковёр А; текстура 1024² (бахрома 48 px)
rb = rug('Tent_RugB', -40.0, 140.0, 90.0, 118.0, 110.0, 0.0, 48/1024)
with open(os.path.join(OUT, 'SM_Tent_Floor.obj'), 'w') as f:
    f.write('mtllib SM_Tent_Floor.mtl\no SM_Tent_Floor\n')
    for p in V: f.write('v %.4f %.4f %.4f\n' % p)
    for u, t in T: f.write('vt %.6f %.6f\n' % (u, 1 - t))
    cur = None
    for mat, tri in F:
        if mat != cur: f.write('usemtl %s\n' % mat); cur = mat
        f.write('f ' + ' '.join('%d/%d' % (i, i) for i in tri) + '\n')
open(os.path.join(OUT, 'SM_Tent_Floor.mtl'), 'w').write(''.join('newmtl %s\nKd 0.8 0.8 0.8\n' % m for m in ('Tent_FloorMat', 'Tent_RugA', 'Tent_RugB', 'Tent_Wall')))
print('floor verts', len(V), 'tris', len(F), 'rug corner r', round(ra, 1), round(rb, 1))
