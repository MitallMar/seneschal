# gf_bog_props.py - valezhnik i sukhostoy bolota (08.12.2026): nash algoritm -> gf_bog_props.json (obshchiy razmeshchatel' gf_props_place.py)
import sys, json, math
import numpy as np
sys.path.insert(0, 'C:/Polyana/Blender/scripts')
import great_forest_plan as P
import gf_camp_smooth as CS
OUT = 'C:/Polyana/Export/Terrain/gf_bog_props.json'
MP = '/Game/Megaplant_Library/Tree_Dead_Pine/Tree_Dead_Pine_01/Tree_Dead_Pine_'
M3 = '/Game/Fab/Megascans/3D/'
DEADTREE = M3 + 'Dead_Tree_qjovi/High/qjovi_tier_1/StaticMeshes/qjovi_tier_1'          # 4.4 m
ROOT = M3 + 'Dead_Tree_Root_phyr1/High/phyr1_tier_1/StaticMeshes/phyr1_tier_1'           # 0.52 m
STUMP = M3 + 'Broken_Stump_rkswd/High/rkswd_tier_1/StaticMeshes/rkswd_tier_1'            # 0.9 m
BR = M3 + 'Dead_Branches_qjuwd/High/qjuwd_tier_1/StaticMeshes/qjuwd_LOD0_TIER1_00'      # 0..5, 8-40 sm
LOG = M3 + 'Fallen_Log_rjjw2/High/rjjw2_tier_1/StaticMeshes/rjjw2_tier_1'               # 1.65 x 0.75 x 0.29 m
W = P.WATER_Z

def build(seed=77):
    rng = np.random.default_rng(seed)
    b = P.BOULDER; a = P.ACCESS; xm = (a['x0'] + a['x1']) / 2
    def ok(x, y, pts, dmin):
        if math.hypot(x - b['x'], y - b['y']) < 3.5: return False
        if abs(x - xm) < 4.0 and y < a['y_water'] + 4.0: return False      # pered spuskom - chisto
        return all(math.hypot(x - p[0], y - p[1]) >= dmin for p in pts)
    items, pts = [], []
    # 1) sukhostoy v glubine: d_shore > 5 m, dal'she gushche
    tries = 0
    while sum(1 for o in items if o['kind'] == 'snag') < 26 and tries < 20000:
        tries += 1
        x = rng.uniform(-39, 39); y = rng.uniform(12, 40)
        sy = float(P.shore_y(np.array(x))); d = y - sy
        if d < 5.0 or rng.uniform() > 0.35 + 0.65 * min(1, (d - 5) / 18): continue
        if not ok(x, y, pts, 4.5): continue
        pts.append((x, y))
        u = rng.uniform()
        if u < 0.55:
            v = rng.choice(['C', 'D', 'D', 'E', 'E']); s = float(rng.uniform(0.5, 0.85))
            items.append(dict(kind='snag', mesh=MP + v, x=x, y=y, sink=0.4, s=[s, s, s], tilt=float(rng.uniform(0, 7))))
        else:
            s = float(rng.uniform(1.1, 2.3))
            items.append(dict(kind='snag', mesh=DEADTREE, x=x, y=y, sink=0.35 * s, s=[s, s, s], tilt=float(rng.uniform(0, 9))))
    # 2) koryagi i pni: melkovod'e 0.3..8 m ot ureza i urez
    tries = 0
    while sum(1 for o in items if o['kind'] in ('root', 'stump')) < 26 and tries < 20000:
        tries += 1
        x = rng.uniform(-39, 39)
        sy = float(P.shore_y(np.array(x))); y = sy + rng.uniform(-0.8, 8.0)
        if not ok(x, y, pts, 2.2): continue
        pts.append((x, y))
        if rng.uniform() < 0.6:
            s = float(rng.uniform(2.5, 5.0))
            items.append(dict(kind='root', mesh=ROOT, x=x, y=y, sink=0.12 * s, s=[s, s, s], tilt=float(rng.uniform(8, 35))))
        else:
            s = float(rng.uniform(0.9, 1.6))
            items.append(dict(kind='stump', mesh=STUMP, x=x, y=y, sink=0.12 * s, s=[s, s, s], tilt=float(rng.uniform(0, 12))))
    # 3) vetki na vode (v ryaske i u berega) - na urovne vody
    for k in range(45):
        for _ in range(200):
            x = rng.uniform(-39, 39); sy = float(P.shore_y(np.array(x))); y = sy + rng.uniform(0.3, 7.0)
            if ok(x, y, [], 0): break
        s = float(rng.uniform(3.0, 6.0))
        items.append(dict(kind='branch', mesh=BR + str(int(rng.integers(0, 6))), x=x, y=y, zabs=W - 0.015, s=[s, s, s], tilt=0.0))
    # 4) zatoplennye stvoly: ot berega v vodu, kuskami Fallen Log (kak gf_deadwood)
    nlog = 0; tries = 0
    while nlog < 3 and tries < 5000:
        tries += 1
        x0 = rng.uniform(-36, 36); sy = float(P.shore_y(np.array(x0))); y0 = sy - rng.uniform(0.5, 1.5)
        if not ok(x0, y0, pts, 3.0): continue
        ang = math.radians(90 + rng.uniform(-40, 40)); L = rng.uniform(6.0, 9.0); dia = rng.uniform(0.45, 0.6)
        x1, y1 = x0 + L * math.cos(ang), y0 + L * math.sin(ang)
        if math.hypot(x1 - b['x'], y1 - b['y']) < 5 or (abs((x0 + x1) / 2 - xm) < 6 and y0 < a['y_water'] + 4): continue
        s = dia / 0.75; seg = 1.65 * 2.0 * s * 0.92; n = max(1, math.ceil(L / seg))
        for k in range(n):
            t = (k + 0.5) / n
            items.append(dict(kind='log', mesh=LOG, x=x0 + (x1 - x0) * t, y=y0 + (y1 - y0) * t, s=[2.0 * s, s, s],
                              yaw=math.degrees(ang) + float(rng.uniform(-6, 6)), roll=float(rng.uniform(-30, 30)),
                              logh=0.286 * s, name='wlog%d_%d' % (nlog, k)))
        pts.append(((x0 + x1) / 2, (y0 + y1) / 2)); nlog += 1
    xs = np.array([[o['x'] for o in items]]); ys = np.array([[o['y'] for o in items]])
    zg = CS.ground_on(xs, ys).ravel()
    for o, z in zip(items, zg):
        z = float(z)
        if o['kind'] == 'branch':
            o['z'] = o.pop('zabs') if z < W - 0.05 else z + 0.01
        elif o['kind'] == 'log':
            o['z'] = max(z - 0.3 * o['logh'], W - 0.6 * o['logh'])      # na dne ili napolovinu v vode
        else:
            o['z'] = z - o['sink']
        if 'yaw' not in o:
            o['yaw'] = float(rng.uniform(0, 360)); tdir = rng.uniform(0, 2 * math.pi)
            o['pitch'] = o['tilt'] * math.cos(tdir); o['roll'] = o['tilt'] * math.sin(tdir)
        else:
            o['pitch'] = 0.0
        o['zg'] = round(z, 3)
    # naklon kuskov brevna po sosedyam (bereg -> voda)
    for o in items:
        if o['kind'] != 'log': continue
        same = [q for q in items if q['kind'] == 'log' and q['name'].split('_')[0] == o['name'].split('_')[0]]
        i = same.index(o); a0, b0 = same[max(0, i - 1)], same[min(len(same) - 1, i + 1)]
        d = math.hypot(b0['x'] - a0['x'], b0['y'] - a0['y'])
        o['pitch'] = math.degrees(math.atan2(b0['z'] - a0['z'], d)) if d > 0 else 0.0
    json.dump(dict(note='m, plan axes; z = osnovanie; s = masshtab XYZ', items=items), open(OUT, 'w', encoding='utf-8'), indent=0)
    return items
