# gf_understory.py - podlesok Velikogo lesa (08.12.2026): leshchina, podrost sosny i eli, iva u berega.
# Nash algoritm rasseivaniya: kandidaty po setke s jitter, veroyatnost' = baza * kurtiny (shum) * zona,
# isklyucheniya (polyana, tropa, podhod, prohod k vode, stoyanka, koster, stvoly, valuny, brevna, kamery).
# Vysoty - tochnye: P.heights na setke sborki + podsypka stoyanki (gf_camp_smooth). Vyhod: gf_understory.json
import sys, json, math
import numpy as np
sys.path.insert(0, 'C:/Polyana/Blender/scripts')
import great_forest_plan as P
import gf_camp_smooth as CS

OUT = 'C:/Polyana/Export/Terrain/gf_understory.json'
SEED = 2026
CAMP_C = (-3.0, -1.5)
ENTRANCE_AZ = 65.0          # vhod shatra / koster / prohod k vode
APPROACH_AZ = -137.0        # podhod ot tropy
STANDARD = (-1.13, -6.14)
FIRE = (-0.04, 4.84)
CAM_LINES = [((10.0, 7.0), (-3.0, -1.5)), ((8.8, 5.6), (-3.0, -1.5)), ((-10.0, -14.0), (-3.0, -1.5))]
CAM_POINTS = [(10.0, 7.0), (8.8, 5.6), (-10.0, -14.0), (-3.0, -1.5), (1.6, 15.0)]

# vid: (varianty s vesami, masshtab min..max)
KINDS = {
    'hazel':   ([('A', 1), ('B', 2), ('C', 2), ('D', 1)], (0.8, 1.2)),
    'sapling': ([('A', 1), ('B', 1), ('C', 2), ('D', 2)], (0.8, 1.25)),
    'spruce_y': ([('D', 1)], (0.4, 0.9)),
    'willow_b': ([('A', 1)], (0.5, 0.8)),
}

def seg_d(px, py, a, b):
    ax, ay = a; bx, by = b
    vx, vy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy)))
    return math.hypot(px - ax - t * vx, py - ay - t * vy)

def ang_diff(a, b):
    return abs((a - b + 180) % 360 - 180)

def build():
    rng = np.random.default_rng(SEED)
    plan = json.load(open('C:/Polyana/Export/Terrain/great_forest_plan.json', encoding='utf-8'))
    trees = plan['trees']
    rocks = json.load(open('C:/Polyana/Export/Terrain/gf_rocks.json', encoding='utf-8'))['rocks']
    # kandidaty: setka 1.6 m s jitter
    step = 1.6
    g = np.arange(-P.EXTENT + 0.8, P.EXTENT, step)
    GX, GY = np.meshgrid(g, g)
    X = (GX + rng.uniform(-0.7, 0.7, GX.shape)).ravel()
    Y = (GY + rng.uniform(-0.7, 0.7, GY.shape)).ravel()
    # kurtiny i zony
    clump = P.vnoise(X.reshape(-1, 1), Y.reshape(-1, 1), 7.0, 1.0, SEED + 1).ravel()      # -1..1
    clump2 = P.vnoise(X.reshape(-1, 1), Y.reshape(-1, 1), 3.0, 1.0, SEED + 2).ravel()
    out = []
    for i in range(X.size):
        x, y = float(X[i]), float(Y[i])
        sy = float(P.shore_y(np.array(x)))
        if y > sy - 0.3:
            continue                                   # voda
        rc = math.hypot(x - CAMP_C[0], y - CAMP_C[1])
        az = math.degrees(math.atan2(y - CAMP_C[1], x - CAMP_C[0]))
        edge = max(abs(x), abs(y))
        # zona
        camp_ring = rc < 10.5
        in_cl = P.in_clearing(x, y)
        if camp_ring:
            if rc < 6.2 or rc > 9.5:
                continue
            if ang_diff(az, ENTRANCE_AZ) < 55 or ang_diff(az, APPROACH_AZ) < 28:
                continue
            p = 0.55
        elif in_cl:
            p = 0.04                                   # polyana - pochti pusto
        else:
            p = 0.20 + 0.25 * max(0.0, (edge - 26.0) / 14.0)   # k krayu mira gushche (zakryt' kraj)
        p *= 0.35 + 0.9 * max(0.0, clump[i] * 0.5 + 0.5) ** 1.5
        if rng.uniform() > p:
            continue
        # isklyucheniya
        if abs(y - float(P.path_y(np.array(x)))) < 1.4:
            continue
        if any(seg_d(x, y, P.APPROACH[k], P.APPROACH[k + 1]) < 1.6 for k in range(len(P.APPROACH) - 1)):
            continue
        a = P.ACCESS
        if a['x0'] - 1.8 < x < a['x1'] + 1.8 and a['y_top'] - 3.0 < y < a['y_water'] + 2.0:
            continue
        if math.hypot(x - FIRE[0], y - FIRE[1]) < 3.0 or math.hypot(x - STANDARD[0], y - STANDARD[1]) < 1.8:
            continue
        if any(math.hypot(x - t['x'], y - t['y']) < t['d'] / 2 + 0.9 for t in trees):
            continue
        if any(math.hypot(x - r['x'], y - r['y']) < r['r'] + 0.7 for r in rocks):
            continue
        if any(seg_d(x, y, p0, q0) < dia / 2 + 0.6 for p0, q0, dia in P.LOGS):
            continue
        if any(seg_d(x, y, a0, b0) < 1.6 for a0, b0 in CAM_LINES) or any(math.hypot(x - cx, y - cy) < 2.5 for cx, cy in CAM_POINTS):
            continue
        # vid
        if y > sy - 4.0:
            kind = 'willow_b' if rng.uniform() < 0.45 else 'hazel'
        elif camp_ring:
            kind = 'hazel' if rng.uniform() < 0.6 else 'sapling'
        else:
            u = rng.uniform()
            kind = 'sapling' if u < (0.40 + 0.15 * clump2[i]) else ('hazel' if u < 0.75 else 'spruce_y')
        vars_, (s0, s1) = KINDS[kind]
        names = [v for v, w in vars_]; ws = np.array([w for v, w in vars_], float)
        if camp_ring:                                   # u kromki - nizkoe, ne zakryvat' shater
            if kind == 'hazel':
                names, ws = ['B', 'C', 'D'], np.array([1, 2, 1.0])
            else:
                names, ws = ['C', 'D'], np.array([1, 1.0])
        v = str(rng.choice(names, p=ws / ws.sum()))
        out.append(dict(x=round(x, 3), y=round(y, 3), kind=kind, var=v, s=round(float(rng.uniform(s0, s1)), 3),
                        yaw=round(float(rng.uniform(0, 360)), 1), tilt=round(float(rng.uniform(-3, 3)), 1),
                        ring=bool(camp_ring)))
    # vysoty: zemlya sborki + podsypka stoyanki
    xs = np.array([o['x'] for o in out]); ys = np.array([o['y'] for o in out])
    z = CS.ground_on(xs.reshape(-1, 1), ys.reshape(-1, 1)).ravel()
    _, _, _, delta, _ = CS.compute()
    half, px = CS.HALF, CS.PX
    for k, o in enumerate(out):
        j = int((o['x'] - CS.CX + half) / px); i = int((o['y'] - CS.CY + half) / px)
        dz = float(delta[i, j]) if 0 <= i < delta.shape[0] and 0 <= j < delta.shape[1] else 0.0
        o['z'] = round(float(z[k]) + dz, 4)
    json.dump(dict(note='m, plan axes; Unreal cm = m*100', items=out), open(OUT, 'w', encoding='utf-8'), indent=0)
    return out
