# gf_trees.py — габариты деревьев «Великого леса» для проверки пути камеры (у деревьев нет коллизии, лучи их не ловят).
# 09.12.2026.
#
#   import gf_trees as TR
#   T = TR.trees()                      — список деревьев из уровня (по габаритам акторов)
#   TR.dump()                           — деревья + сетка высот земли → C:/Polyana/Export/_scripts/gf_trees_data.json
#   TR.check(frames, T, margin=60)      — где путь камеры задевает стволы и кроны (чистая математика, без unreal)
#
# Модель дерева: ствол — вертикальный цилиндр радиуса r_trunk от основания до верхушки;
# крона — эллиптический цилиндр по габариту (×0,9) от base + CROWN*H до верхушки. CROWN — доля высоты без кроны.
import json, math

PREFIXES = ('GF_T_', 'GF_U_', 'GF_Pine_', 'GF_FS_', 'GF_VF_', 'GF_B_snag', 'GF_B_stump')
CROWN = [  # (часть имени, доля высоты без кроны, множитель радиуса кроны)
    ('pine_giant', 0.50, 0.9), ('pine_mid', 0.45, 0.9), ('pine_young', 0.25, 0.9), ('GF_Pine_', 0.50, 0.9),
    ('spruce_y', 0.05, 0.9), ('spruce', 0.08, 0.9), ('birch', 0.30, 0.9), ('alder', 0.20, 0.9),
    ('willow', 0.10, 0.9), ('hazel', 0.0, 0.9), ('sapling', 0.0, 0.9), ('snag', 0.55, 0.5), ('stump', 0.0, 0.6),
    ('GF_FS_bank', 0.15, 0.9), ('GF_FS_outer', 0.30, 0.9), ('GF_VF_', 0.10, 0.9),
]
SKIP = ('Platform',)
DATA = 'C:/Polyana/Export/_scripts/gf_trees_data.json'


def _kind(label):
    for k, c, rm in CROWN:
        if k in label:
            return c, rm
    return 0.2, 0.9


def trees():
    import unreal
    out = []
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        lb = a.get_actor_label()
        if not lb.startswith(PREFIXES) or any(s in lb for s in SKIP):
            continue
        if a.get_class().get_name() not in ('SkeletalMeshActor', 'StaticMeshActor'):
            continue
        o, e = a.get_actor_bounds(False)
        if e.z <= 0:
            continue
        p = a.get_actor_location()
        c, rm = _kind(lb)
        base, top = o.z - e.z, o.z + e.z
        H = top - base
        out.append(dict(n=lb, x=p.x, y=p.y, cx=o.x, cy=o.y, rx=e.x * rm, ry=e.y * rm, base=base, top=top,
                        c0=base + c * H, rt=25.0 + 0.004 * H))
    return out


def check(frames, T, margin=60.0, t_max=None, every=1):
    """frames: [dict(t, x, y, z)]. Возвращает список задеваний (t, имя, 'trunk'|'crown', запас см; < 0 — внутри)."""
    hits = []
    for fr in frames[::every]:
        if t_max is not None and fr['t'] > t_max:
            break
        x, y, z = fr['x'], fr['y'], fr['z']
        for tr in T:
            if not (tr['base'] - margin <= z <= tr['top'] + margin):
                continue
            d = math.hypot(x - tr['x'], y - tr['y'])
            if z <= tr['top'] and d < tr['rt'] + margin:
                hits.append((round(fr['t'], 2), tr['n'], 'trunk', round(d - tr['rt'])))
                continue
            if z >= tr['c0'] - margin:
                rx, ry = tr['rx'] + margin, tr['ry'] + margin
                q = ((x - tr['cx']) / max(rx, 1)) ** 2 + ((y - tr['cy']) / max(ry, 1)) ** 2
                if q < 1.0:
                    hits.append((round(fr['t'], 2), tr['n'], 'crown', round((math.sqrt(q) - 1) * min(rx, ry))))
    return hits


def summary(hits):
    """{дерево: (первый t, последний t, худший запас)}"""
    s = {}
    for t, n, k, m in hits:
        a = s.get(n)
        s[n] = (t, t, m, k) if a is None else (a[0], t, min(a[2], m), a[3] if a[2] <= m else k)
    return s


def dump(step=200.0, half=4600.0, path=DATA):
    """Деревья и высоты земли (Mesh Terrain лучом, вода −125) — для расчёта пути в облаке."""
    import gf_flight as FL
    g, _, _ = FL._terrain_ground()
    n = int(half * 2 / step) + 1
    grid = [[round(max(g(-half + i * step, -half + j * step), FL.WATER_Z), 1) for j in range(n)] for i in range(n)]
    data = dict(trees=trees(), ground=dict(x0=-half, y0=-half, step=step, n=n, z=grid), pot=FL._pot())
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    print('trees', len(data['trees']), 'grid', n, 'x', n, '->', path)
    return path
