# gf_deadwood.py - valezhnik Velikogo lesa (08.12.2026): brevna plana iz kuskov skana Fallen Log, kuchi hvorosta.
import sys, json, math
import numpy as np
sys.path.insert(0, 'C:/Polyana/Blender/scripts')
import great_forest_plan as P
import gf_camp_smooth as CS
OUT = 'C:/Polyana/Export/Terrain/gf_deadwood.json'
LOG_LEN, LOG_W, LOG_H = 1.65, 0.75, 0.286      # skan Fallen Log rjjw2 (m)
STRETCH = 2.0                                   # rastyazhka vdol' stvola
HEAP = 4.2                                      # kucha hvorosta Fallen Pine Branches (m)

def build(seed=31):
    rng = np.random.default_rng(seed)
    plan = json.load(open('C:/Polyana/Export/Terrain/great_forest_plan.json', encoding='utf-8'))
    rocks = json.load(open('C:/Polyana/Export/Terrain/gf_rocks.json', encoding='utf-8'))['rocks']
    items = []
    for li, (p, q, dia) in enumerate(P.LOGS):
        L = math.hypot(q[0] - p[0], q[1] - p[1]); ang = math.atan2(q[1] - p[1], q[0] - p[0])
        s = dia / LOG_W; seg = LOG_LEN * STRETCH * s * 0.92          # nahlest 8 %
        n = max(1, math.ceil(L / seg))
        for k in range(n):
            t = (k + 0.5) / n
            x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
            items.append(dict(kind='log', x=x, y=y, yaw=math.degrees(ang) + float(rng.uniform(-5, 5)),
                              roll=float(rng.uniform(-25, 25)), sx=STRETCH * s, s=s, sink=0.35 * LOG_H * s, name='log%d_%d' % (li, k)))
        # kucha hvorosta u vershiny
        items.append(dict(kind='heap', x=q[0] + 1.2 * math.cos(ang), y=q[1] + 1.2 * math.sin(ang), yaw=math.degrees(ang) + 90,
                          roll=0.0, sx=0.8, s=0.8, sink=0.05, name='heap_log%d' % li))
    # eshchyo kuchi v lesu
    trees = plan['trees']
    tries = 0
    while sum(1 for o in items if o['kind'] == 'heap') < 6 and tries < 5000:
        tries += 1
        x, y = rng.uniform(-36, 36, 2)
        if P.in_clearing(x, y, 0.3) or y > float(P.shore_y(np.array(x))) - 4:
            continue
        if abs(y - float(P.path_y(np.array(x)))) < 3.0 or math.hypot(x + 3, y + 1.5) < 14:
            continue
        if any(math.hypot(x - t['x'], y - t['y']) < t['d'] / 2 + 2.6 for t in trees):
            continue
        if any(math.hypot(x - r['x'], y - r['y']) < r['r'] + 2.5 for r in rocks):
            continue
        if any(math.hypot(x - o['x'], y - o['y']) < 10 for o in items if o['kind'] == 'heap'):
            continue
        items.append(dict(kind='heap', x=float(x), y=float(y), yaw=float(rng.uniform(0, 360)), roll=0.0,
                          sx=float(rng.uniform(0.6, 0.9)), s=0.0, sink=0.05, name='heap_%d' % tries))
        items[-1]['s'] = items[-1]['sx']
    xs = np.array([[o['x'] for o in items]]); ys = np.array([[o['y'] for o in items]])
    z = CS.ground_on(xs, ys).ravel()
    for o, zz in zip(items, z):
        o['z'] = round(float(zz), 4)
    json.dump(dict(note='m plan axes; log mesh x = vdol stvola', items=items), open(OUT, 'w', encoding='utf-8'), indent=0)
    return items
