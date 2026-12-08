# Шатёр барона (круглый павильон с одной вершиной) для Полянки — генератор сеток.
# Ткань — три полотна на Chaos Cloth (крыша, стены со входом, полоса с фестонами); каркас — статичные меши.
# Единицы — см, Z вверх, начало координат — центр шатра на земле, вход смотрит в +X.
# Физическая и отрисовочная сетки считаются ОДНИМИ функциями от параметров (угол, высота/скат):
# UV совпадают, точки отрисовки лежат на поверхности физической сетки.
# UV (как в Unreal, V вниз): крыша U=16·θ/2π, V=скат/85; стены U=16·θ/2π, V=10+длина/85.2; полоса U=8·θ/2π, V=20+доля высоты.
import json, math, os, sys
from tent_ground import gz   # поправка по рельефу (TENT_GROUND), без файла = 0
OUT = sys.argv[1] if len(sys.argv) > 1 else 'tent'
os.makedirs(OUT, exist_ok=True)
TAU = 2*math.pi
# ---------- размеры
H_APEX = 355.0        # вершина конуса крыши (ось)
R_EAVE, Z_EAVE = 215.0, 200.0     # край крыши, верх полосы
R_COLLAR = 6.0        # отверстие под стойку у вершины
R_WTOP, Z_WTOP = 195.0, 193.0     # верх стен (на крючках под спицами)
R_WBOT, Z_WBOT = 240.0, -3.0      # низ стен уходит на 3 см в землю (без просвета изнутри)
VH = 42.0             # высота полосы
Z_DOOR = 180.0        # верх разреза входа
LEAF = 52.0           # ширина откинутой полы (по дуге от разреза до «петли»)
PHI_MAX = math.radians(118)       # угол откидывания полы внизу (пола отведена назад вдоль стены)
NWEDGE = 16
POLE_R = 4.5; HUB_Z = 190.0; HUB_R = 15.0; SPOKE_R = 2.2; SPOKE_TIP = 212.0
def roof_z(r): return H_APEX - (H_APEX - Z_EAVE)*r/R_EAVE
SLANT = math.hypot(R_EAVE, H_APEX - Z_EAVE)
S0 = math.hypot(R_COLLAR, H_APEX - roof_z(R_COLLAR))
WALL_L = math.hypot(R_WBOT - R_WTOP, Z_WTOP - Z_WBOT)
WALL_TILE = TAU*217.0/16
# ---------- поверхности
def roof_pt(th, s):          # s — скат от оси (см)
    r = s*R_EAVE/SLANT
    return (r*math.cos(th), r*math.sin(th), roof_z(r))
def roof_uv(th, s): return (16*th/TAU, s/85.0)
def wall_rz(d):              # d — длина от верха стены вниз по образующей
    q = d/WALL_L
    return R_WTOP + (R_WBOT - R_WTOP)*q, Z_WTOP + (Z_WBOT - Z_WTOP)*q
def door_phi(z):
    if z >= Z_DOOR: return 0.0
    q = 1 - z/Z_DOOR
    return PHI_MAX*q**1.25
def wall_pt(th, d):
    """th в [0, 2π]: 0 — левая кромка входа, 2π — правая. Полы у разреза откинуты наружу (поворот вокруг вертикали)."""
    r, z = wall_rz(d)
    p = (r*math.cos(th), r*math.sin(th), z)
    a = th*r if th < math.pi else (TAU - th)*r        # дуга от разреза
    phi = door_phi(z)
    if phi > 0 and a < LEAF:
        sgn = 1 if th < math.pi else -1
        hth = sgn*LEAF/r                               # угол «петли» полы
        hx, hy = r*math.cos(hth), r*math.sin(hth)
        # касательная от петли к разрезу и наружная нормаль в точке петли
        tx, ty = -sgn*(-math.sin(hth)), -sgn*math.cos(hth)
        nx, ny = math.cos(hth), math.sin(hth)
        L = LEAF - a                                    # расстояние от петли вдоль полы
        # плавный переход у петли, чтобы не было излома (полотно мягкое)
        k = min(1.0, L/18.0); k = k*k*(3 - 2*k)
        ang = phi*k
        px = hx + L*(math.cos(ang)*tx + math.sin(ang)*nx)
        py = hy + L*(math.cos(ang)*ty + math.sin(ang)*ny)
        # дуга стены ≈ хорда: подмешать исходную точку там, где поворот мал
        w = k
        p = (p[0]*(1 - w) + px*w, p[1]*(1 - w) + py*w, z)
    return p
def wall_uv(th, d): return (16*th/TAU, 10 + d/WALL_TILE)
R_VAL, Z_VTOP = R_EAVE - 0.4, Z_EAVE - 0.6   # верх полосы спрятан под кромку крыши (без щели на небо), но не совпадает с её вершинами
def val_pt(th, t):           # t 0 (верх) .. 1 (низ)
    return (R_VAL*math.cos(th), R_VAL*math.sin(th), Z_VTOP - VH*t)
def val_uv(th, t): return (8*th/TAU, 20.002 + 0.996*t)   # без касания целых V: адресация Y у полосы — Wrap
# ---------- меш: позиции (v) и UV (vt) раздельно — на шве UV вершина одна, а UV две.
# Тогда в Unreal физическая вершина 3D одна (номер = номер v), шов есть только в UV.
class M:
    def __init__(s): s.V = []; s.T = []; s.F = []; s.W = []
    def vt(s, p, uv, w=0.0):
        s.V.append(p); s.W.append(w); s.T.append(uv); return (len(s.V) - 1, len(s.T) - 1)
    def uvonly(s, pair, uv):
        s.T.append(uv); return (pair[0], len(s.T) - 1)
    def tri(s, a, b, c): s.F.append((a, b, c))
def wobj(path, parts):
    nm = os.path.basename(path)[:-4]; ov = ot = 0
    with open(path, 'w') as f:
        f.write("mtllib %s.mtl\no %s\n" % (nm, nm))
        for m, _ in parts:
            for p in m.V: f.write("v %.4f %.4f %.4f\n" % p)
        for m, _ in parts:
            for u, v in m.T: f.write("vt %.6f %.6f\n" % (u, 1.0 - v))
        for m, mat in parts:
            f.write("usemtl %s\n" % mat)
            for tr in m.F: f.write("f " + " ".join("%d/%d" % (v+1+ov, t+1+ot) for v, t in tr) + "\n")
            ov += len(m.V); ot += len(m.T)
    open(path[:-4] + '.mtl', 'w').write("".join("newmtl %s\nKd 0.8 0.8 0.8\n" % m for m in sorted({p[1] for p in parts})))
def quads(m, rows, flip=False):
    for j in range(len(rows) - 1):
        A, B = rows[j], rows[j+1]
        for i in range(len(A) - 1):
            a, b, c, d = A[i], A[i+1], B[i+1], B[i]
            t1, t2 = ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d))
            if flip: t1, t2 = t1[::-1], t2[::-1]
            m.tri(*t1); m.tri(*t2)
def ring_closed(m, n, f_pt, f_uv, f_w):
    """Кольцо из n вершин по θ = 2π·i/n и замыкающая (та же вершина, что i=0, но UV при θ=2π)."""
    r = [m.vt(f_pt(TAU*i/n), f_uv(TAU*i/n), f_w) for i in range(n)]
    r.append(m.uvonly(r[0], f_uv(TAU)))
    return r
# ---------- сборка одной ткани с плотностью k (1 — физика, 3 — отрисовка)
def build(k):
    R = M(); W = M(); V = M(); info = {}
    # --- крыша: кольца по скату; делений на клин к вершине меньше (12/6/3/1 ×k)
    ns = max(2, round((SLANT - S0)/(6.5/k)))
    rings = []; pin_roof = []
    for q in range(ns + 1):
        s = S0 + (SLANT - S0)*q/ns
        r = s*R_EAVE/SLANT
        per = 12 if r > 107 else 6 if r > 54 else 3 if r > 27 else 1
        fr = max(0.0, min((s - S0)/40.0, (SLANT - s)/25.0, 1.0))
        ring = ring_closed(R, NWEDGE*per*k, lambda th: roof_pt(th, s), lambda th: roof_uv(th, s), fr)
        if s - S0 < 30.0 or SLANT - s < 11.0: pin_roof += [p[0] for p in ring]
        rings.append(ring)
    for q in range(ns):
        A, B = rings[q], rings[q+1]
        na, nb = len(A) - 1, len(B) - 1
        i = j = 0
        while i < na or j < nb:
            if j >= nb or (i < na and (i + 1)/na <= (j + 1)/nb):
                R.tri(A[i], B[j], A[i+1]); i += 1      # нормаль наружу-вверх
            else:
                R.tri(A[i], B[j], B[j+1]); j += 1
    if k > 1:
        # только отрисовка: подогнутая кромка крыши (3 см вниз) прикрывает верх полосы — изнутри не видно неба
        last = rings[-1]; n = len(last) - 1
        hem = ring_closed(R, n, lambda th: ((R_EAVE + 0.7)*math.cos(th), (R_EAVE + 0.7)*math.sin(th), Z_EAVE - 2.8),
                          lambda th: roof_uv(th, SLANT - 0.05), 0.0)
        for i in range(n):
            R.tri(last[i], hem[i], last[i+1]); R.tri(last[i+1], hem[i], hem[i+1])
    info['roof_pin'] = sorted(set(pin_roof))
    # --- стены: лента θ 0..2π; ниже Z_DOOR кромки разреза — разные вершины (вход), выше — одна вершина
    nth = 192*k; nd = max(2, round(WALL_L/(6.8/k)))
    rows = []; pin_wall = []; tie = []
    loops = [TAU*(i + 0.5)/24 for i in range(24)]
    for j in range(nd + 1):
        d = WALL_L*j/nd; r, z = wall_rz(d)
        ft = max(0.0, min(1.0, (Z_WTOP - 12 - z)/90.0))
        if z > Z_EAVE - VH - 8: ft = min(ft, 0.12)
        row = []
        for i in range(nth + 1):
            th = TAU*i/nth
            if i == nth and z >= Z_DOOR - 0.01:
                row.append(W.uvonly(row[0], wall_uv(TAU, d))); continue
            pr = W.vt(wall_pt(th, d), wall_uv(th, d), ft)
            row.append(pr)
            a = min(th, TAU - th)*r
            if Z_WTOP - z < 14.0: pin_wall.append(pr[0])
            # низ прибит по всему кругу (кроме пол входа): между редкими петлями край поднимался и светил
            if z < 12.0 and a > LEAF + 5:
                pin_wall.append(pr[0])
            if z < 15.0 and a < 10.5: tie.append(pr[0])
        rows.append(row)
    quads(W, rows, flip=True)
    info['wall_pin'] = sorted(set(pin_wall + tie))
    # --- полоса с фестонами: кольцо, шов только в UV
    nv = max(2, round(VH/(7.0/k)))
    vrows = []; pin_val = []
    for j in range(nv + 1):
        t = j/nv
        row = ring_closed(V, nth, lambda th: val_pt(th, t), lambda th: val_uv(th, t), 0.12*t)
        if VH*t < 7.5: pin_val += [p[0] for p in row]
        vrows.append(row)
    quads(V, vrows, flip=True)
    info['val_pin'] = sorted(set(pin_val))
    return R, W, V, info
# ---------- физика
R1, W1, V1, inf = build(1)
# Unreal нумерует физические вершины 3D в порядке ПЕРВОГО ПОЯВЛЕНИЯ в треугольниках (проверено 08.12:
# при другом порядке закрепление уезжает). Поэтому сливаем части в один меш и перенумеровываем вершины
# по первому появлению в гранях; номера закреплений — уже в новой нумерации.
off_w = len(R1.V); off_v = off_w + len(W1.V)
pin_old = set(inf['roof_pin']) | {i + off_w for i in inf['wall_pin']} | {i + off_v for i in inf['val_pin']}
allV = R1.V + W1.V + V1.V; allW = R1.W + W1.W + V1.W
order = []; seen = {}
faces = []
for m, mat, ov, ot in ((R1, 'Tent_Roof', 0, 0), (W1, 'Tent_Wall', off_w, len(R1.T)), (V1, 'Tent_Valance', off_v, len(R1.T) + len(W1.T))):
    for tr in m.F:
        ft = []
        for v, t in tr:
            g = v + ov
            if g not in seen: seen[g] = len(order); order.append(g)
            ft.append((seen[g], t + ot))
        faces.append((mat, ft))
allT = R1.T + W1.T + V1.T
assert len(order) == len(allV)
with open(os.path.join(OUT, 'SM_Tent_ClothSim.obj'), 'w') as f:
    f.write("mtllib SM_Tent_ClothSim.mtl\no SM_Tent_ClothSim\n")
    for g in order: f.write("v %.4f %.4f %.4f\n" % allV[g])
    for u, v in allT: f.write("vt %.6f %.6f\n" % (u, 1.0 - v))
    cur = None
    for mat, ft in faces:
        if mat != cur: f.write("usemtl %s\n" % mat); cur = mat
        f.write("f " + " ".join("%d/%d" % (v + 1, t + 1) for v, t in ft) + "\n")
open(os.path.join(OUT, 'SM_Tent_ClothSim.mtl'), 'w').write("".join("newmtl %s\nKd 0.8 0.8 0.8\n" % m for m in ('Tent_Roof', 'Tent_Valance', 'Tent_Wall')))
pin = sorted(seen[g] for g in pin_old)
weights = [0.0 if g in pin_old else allW[g] for g in order]
# «лёгкие» части (быстрее отзываются на ветер, по замыслу художника): полоса с фестонами и полы входа.
# Выделение TabSel → карта TabDensity: в Mass/Bending Low — парусина, High — лёгкие части.
def _is_leaf(g):
    x, y, z = allV[g]; r = math.hypot(x, y); th = math.atan2(y, x) % TAU
    return z < Z_DOOR - 2 and min(th, TAU - th)*r < LEAF + 2
hem = sorted(seen[g] for g in list(range(off_v, len(allV))) + [g for g in range(off_w, off_v) if _is_leaf(g)] if g not in pin_old)
json.dump({'pin': pin, 'hem': hem, 'nverts': len(order), 'free': [round(w, 3) for w in weights]},
          open(os.path.join(OUT, 'tent_sim_idx.json'), 'w'))
json.dump({'pin': pin, 'hem': hem}, open(os.path.join(OUT, 'tent_cloth_cfg.json'), 'w'))
# Метки для переноса закреплений ПО ПОЛОЖЕНИЮ (узел Selection, TransferCollection, Use3DSimMesh).
# Unreal перенумеровывает вершины ткани при импорте (выкройки по UV, сшивка, очистка), поэтому номера
# вершин в узлах не годятся. Метка — треугольники физической сетки, все вершины которых закреплены
# (те же координаты), и отдельно — нижняя полоса подшива.
def write_marker(path, tri_ok):
    used = {}; vv = []; ff = []
    for mat, ft in faces:
        if not tri_ok([v for v, _ in ft]): continue
        idx = []
        for v, t in ft:
            if v not in used: used[v] = len(vv); vv.append((v, t))
            idx.append(used[v])
        ff.append(idx)
    nm = os.path.basename(path)[:-4]
    with open(path, 'w') as f:
        f.write("o %s\n" % nm)
        for v, t in vv: f.write("v %.4f %.4f %.4f\n" % allV[order[v]])
        for v, t in vv: f.write("vt %.6f %.6f\n" % (allT[t][0], 1.0 - allT[t][1]))
        f.write("usemtl Tent_Marker\n")
        for a, b, c in ff: f.write("f %d/%d %d/%d %d/%d\n" % (a+1, a+1, b+1, b+1, c+1, c+1))
    return len(vv), len(ff)
pinset = set(pin); hemset = set(hem)
print('marker pins', write_marker(os.path.join(OUT, 'SM_Tent_PinMarker.obj'), lambda vs: all(v in pinset for v in vs)))
print('marker light', write_marker(os.path.join(OUT, 'SM_Tent_HemMarker.obj'), lambda vs: all(v in hemset or v in pinset for v in vs) and any(v in hemset for v in vs)))
# «Свободные» части меток (значение 0 при переносе): треугольники без единой закреплённой вершины.
# Без них перенос по ближайшей точке отмечает всю ткань (метка целиком = 1).
print('marker free', write_marker(os.path.join(OUT, 'SM_Tent_FreeMarker.obj'), lambda vs: not any(v in pinset for v in vs)))
print('marker nohem', write_marker(os.path.join(OUT, 'SM_Tent_NoHemMarker.obj'), lambda vs: not any(v in hemset for v in vs)))
print('sim verts', len(order), 'tris', len(faces), 'pin', len(pin), 'hem', len(hem),
      'roof/wall/val', len(R1.V), len(W1.V), len(V1.V))
# ---------- отрисовка
R3, W3, V3, _ = build(3)
wobj(os.path.join(OUT, 'SM_Tent_ClothRender.obj'), [(R3, 'Tent_Roof'), (W3, 'Tent_Wall'), (V3, 'Tent_Valance')])
print('render verts', len(R3.V) + len(W3.V) + len(V3.V), 'tris', len(R3.F) + len(W3.F) + len(V3.F))
# ---------- каркас (статичный)
def tube(m, pts, rad, seg=12, cap=True, vscale=60.0):
    rings = []; acc = 0.0
    for i, p in enumerate(pts):
        if i: acc += math.dist(p, pts[i-1])
        a = [pts[min(i+1, len(pts)-1)][k] - pts[max(i-1, 0)][k] for k in range(3)]
        L = math.sqrt(sum(x*x for x in a)); a = [x/L for x in a]
        ref = (0, 0, 1) if abs(a[2]) < 0.9 else (1, 0, 0)
        n1 = [a[1]*ref[2]-a[2]*ref[1], a[2]*ref[0]-a[0]*ref[2], a[0]*ref[1]-a[1]*ref[0]]
        l1 = math.sqrt(sum(x*x for x in n1)); n1 = [x/l1 for x in n1]
        n2 = [a[1]*n1[2]-a[2]*n1[1], a[2]*n1[0]-a[0]*n1[2], a[0]*n1[1]-a[1]*n1[0]]
        rr = rad[i] if isinstance(rad, (list, tuple)) else rad
        ring = []
        for s in range(seg + 1):
            an = TAU*s/seg
            ring.append(m.vt(tuple(p[k] + rr*(math.cos(an)*n1[k] + math.sin(an)*n2[k]) for k in range(3)),
                            (s/seg, acc/vscale)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for s in range(seg):
            a, b, c, d = rings[i][s], rings[i][s+1], rings[i+1][s+1], rings[i+1][s]
            m.tri(a, b, c); m.tri(a, c, d)
    if cap:
        for end, ring, sg in ((pts[0], rings[0], -1), (pts[-1], rings[-1], 1)):
            c = m.vt(tuple(end), (0.5, 0.5))
            for s in range(seg):
                m.tri(ring[s], c, ring[s+1]) if sg > 0 else m.tri(ring[s+1], c, ring[s])
def ball(m, c, r, nu=16, nv=10):
    rows = []
    for j in range(nv + 1):
        ph = math.pi*j/nv
        rows.append([m.vt((c[0] + r*math.sin(ph)*math.cos(TAU*i/nu), c[1] + r*math.sin(ph)*math.sin(TAU*i/nu),
                          c[2] + r*math.cos(ph)), (i/nu, j/nv)) for i in range(nu + 1)])
    for j in range(nv):
        for i in range(nu):
            a, b, c_, d = rows[j][i], rows[j][i+1], rows[j+1][i+1], rows[j+1][i]
            m.tri(a, c_, b); m.tri(a, d, c_)
WOOD = M(); ROPE = M(); DARK = M()
tube(WOOD, [(0, 0, -5), (0, 0, 120), (0, 0, 240), (0, 0, H_APEX + 3)], POLE_R, 14, vscale=120.0)
ball(WOOD, (0, 0, H_APEX + 9), 7.5)
tube(WOOD, [(0, 0, HUB_Z - 5), (0, 0, HUB_Z + 5)], HUB_R, 24)
# спицы: от ступицы к карманам под краем крыши (на швах клиньев)
TIP_Z = roof_z(SPOKE_TIP) - SPOKE_R - 0.8
spokes = []
for w in range(NWEDGE):
    th = TAU*w/NWEDGE
    c, s = math.cos(th), math.sin(th)
    a = (HUB_R*0.8*c, HUB_R*0.8*s, HUB_Z + 1); b = (SPOKE_TIP*c, SPOKE_TIP*s, TIP_Z)
    tube(WOOD, [a, ((a[0]+b[0])/2, (a[1]+b[1])/2, (a[2]+b[2])/2), b], [SPOKE_R*1.15, SPOKE_R, SPOKE_R*0.85], 8, vscale=80.0)
    spokes.append(b)
# оттяжки от края крыши к кольям, колья
def stake(m, x, y, h=28, rr=2.2, lean=(0, 0)):
    g = gz(x, y)
    tube(m, [(x - lean[0]*0.3, y - lean[1]*0.3, -14 + g), (x, y, g), (x + lean[0], y + lean[1], h - 14 + g)],
         [rr*0.5, rr, rr], 8, vscale=30.0)
R_STAKE = 430.0
for w in range(NWEDGE):
    th = TAU*(w + 0.5)/NWEDGE          # оттяжки — между спицами, у середины клина (не через вход)
    c, s = math.cos(th), math.sin(th)
    top = (R_EAVE*c, R_EAVE*s, Z_EAVE + 0.5); bot = (R_STAKE*c, R_STAKE*s, 10.0 + gz(R_STAKE*c, R_STAKE*s))
    sag = [(top[k]*(1-q) + bot[k]*q - (0, 0, 6*math.sin(math.pi*q))[k]) for q in (0, 0.25, 0.5, 0.75, 1) for k in range(3)]
    pts = [tuple(sag[i*3:i*3+3]) for i in range(5)]
    tube(ROPE, pts, 0.55, 6, cap=False, vscale=10.0)
    stake(DARK, R_STAKE*c + 2*c, R_STAKE*s + 2*s, lean=(4*c, 4*s))
# петли низа стены и колышки
for L0 in [TAU*(i + 0.5)/24 for i in range(24)]:
    if min(L0, TAU - L0)*R_WBOT < LEAF + 5: continue
    c, s = math.cos(L0), math.sin(L0)
    a = (R_WBOT*c, R_WBOT*s, 4.0 + gz(R_WBOT*c, R_WBOT*s)); b = ((R_WBOT + 14)*c, (R_WBOT + 14)*s, 6.0 + gz((R_WBOT + 14)*c, (R_WBOT + 14)*s))
    tube(ROPE, [a, b], 0.45, 6, cap=False, vscale=10.0)
    stake(DARK, b[0] + 1.5*c, b[1] + 1.5*s, h=20, rr=1.6, lean=(2*c, 2*s))
# подвязки пол: колышек у нижнего угла каждой полы
for th in (1e-4, TAU - 1e-4):
    p = wall_pt(th, WALL_L - 2)
    rr = math.hypot(p[0], p[1]); c, s = p[0]/rr, p[1]/rr
    b = (p[0] + 14*c, p[1] + 14*s, 6.0 + gz(p[0] + 14*c, p[1] + 14*s))
    tube(ROPE, [(p[0], p[1], 6.0 + gz(p[0], p[1])), b], 0.45, 6, cap=False, vscale=10.0)
    stake(DARK, b[0] + 1.5*c, b[1] + 1.5*s, h=20, rr=1.6, lean=(2*c, 2*s))
wobj(os.path.join(OUT, 'SM_Tent_Frame.obj'), [(WOOD, 'Tent_Wood'), (DARK, 'Tent_Stake'), (ROPE, 'Std_Rope')])
print('frame verts', len(WOOD.V) + len(DARK.V) + len(ROPE.V), 'spoke tip z', round(TIP_Z, 1))
