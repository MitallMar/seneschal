# gf_view_fill.py — гуще лес в кадре разворота (ролик 1, 09.12.2026).
# Когда герой у котелка оборачивается к болоту (курс 65°), за деревьями дальнего берега на уровне глаз
# светилось небо: лес в 1–2 ряда стволов, а за ~60 м пусто. Здесь:
#   near  — 6 ольх/ив у нашей кромки, 8–20 м от точки взгляда, НЕ по оси (рамка кадра);
#   snag  — 3 сухие сосны в мелкой воде, 10–22 м;
#   under — подлесок на дальнем берегу и за краем участка (молодая ель, лещина, ива), шаг ~1,8 м, сектор ±42°;
#   mist  — дальняя дымка GF_BogMist_Far плотнее.
# Коридор пролёта (gf_flight, ниже 8 м над землёй) не занимаем. Всё — GF_VF_*, папка Forest/ViewFill, слой DL_Forest.
#
#   import gf_view_fill as VF
#   VF.plan()      — посчитать точки и напечатать сводку (ничего не ставит)
#   VF.build()     — поставить (перед этим удаляет прежние GF_VF_)
#   VF.mist(1.6)   — дальняя дымка ×1.6 (от исходной; mist(1.0) — вернуть)
#   VF.clear()
import math, random, json, os
import unreal

PREFIX = 'GF_VF_'
FOLDER = 'Forest/ViewFill'
LIB = '/Game/Megaplant_Library/'
SPR = LIB + 'Tree_Norway_Spruce/Tree_Norway_Spruce_01/Tree_Norway_Spruce_01_'
ALDER = LIB + 'Tree_Black_Alder/Tree_Black_Alder_01/Tree_Black_Alder_01_'
WILLOW = LIB + 'Tree_Goat_Willow/Tree_Goat_Willow_01/Tree_Goat_Willow_01_'
HAZEL = LIB + 'Tree_Common_Hazel/Tree_Common_Hazel_01/Tree_Common_Hazel_01_'
DEAD = LIB + 'Tree_Dead_Pine/Tree_Dead_Pine_01/Tree_Dead_Pine_'
WATER_Z = -125.0
PLATFORM_Z = WATER_Z + 60.0
PLOT = 4000.0
AXIS = 65.0                         # куда смотрит герой после разворота (от шатра к костру и дальше)
EXISTING = ('GF_T_', 'GF_FS_', 'GF_U_', 'GF_Pine_', 'GF_B_snag', 'GF_D_')
MIST_BAK = 'C:/Polyana/Unreal/Polyana/Saved/Scripts/_mist_far_backup.json'

GROUPS = [
    # имя, кол-во, r0, r1 (см от точки взгляда), |отклонение от оси| мин..макс (°), где, шаг (см), сетки, масштаб, наклон
    dict(kind='near', n=6, r=(800, 2000), d=(12, 50), where='land', step=300,
         meshes=[ALDER + 'A', ALDER + 'B', ALDER + 'C', WILLOW + 'A'], s=(0.9, 1.2), tilt=3),
    dict(kind='snag', n=3, r=(1000, 2200), d=(8, 40), where='shallow', step=350,
         meshes=[DEAD + 'A', DEAD + 'B', DEAD + 'C'], s=(0.7, 1.0), tilt=8),
    dict(kind='under', n=170, r=(2200, 4800), d=(0, 42), where='far', step=180,
         meshes=[SPR + 'C', SPR + 'D', HAZEL + 'B', HAZEL + 'C', HAZEL + 'D', WILLOW + 'A'], s=(0.8, 1.15), tilt=2),
]


def clear():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    n = 0
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith(PREFIX):
            eas.destroy_actor(a); n += 1
    return n


def _corridor():
    """XY точки пролёта, где камера ниже 8 м над землёй (туда не сажаем)."""
    import gf_flight as FL
    g, _, _ = FL._terrain_ground()
    fr, info = FL.trajectory(g, FL._pot())
    pts = [(f['x'], f['y']) for f in fr if f['t'] <= FL.T_ARRIVE and f['z'] - max(g(f['x'], f['y']), WATER_Z) < 800]
    V = info['V']
    return g, pts[::3], V


def _points():
    g, corr, V = _corridor()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    taken = [(a.get_actor_location().x, a.get_actor_location().y) for a in eas.get_all_level_actors()
             if a.get_actor_label().startswith(EXISTING)]
    rng = random.Random(9091)
    items, report = [], {}
    for G in GROUPS:
        got, tries = 0, 0
        while got < G['n'] and tries < 40000:
            tries += 1
            r = math.sqrt(rng.uniform(G['r'][0] ** 2, G['r'][1] ** 2))      # равномерно по площади
            dev = rng.uniform(G['d'][0], G['d'][1]) * rng.choice((-1, 1))
            a = math.radians(AXIS + dev)
            x, y = V[0] + r * math.cos(a), V[1] + r * math.sin(a)
            beyond = abs(x) > PLOT - 30 or y > PLOT - 30
            if beyond and (abs(x) > PLOT + 2100 or y > PLOT + 2100):
                continue                                              # за подложкой — пусто
            z = PLATFORM_Z if beyond else g(x, y)
            if G['where'] == 'land' and not (z > WATER_Z + 15 and not beyond):
                continue
            if G['where'] == 'shallow' and not (WATER_Z - 60 < z < WATER_Z - 8):
                continue
            if G['where'] == 'far' and not beyond and z < WATER_Z + 10:
                continue
            if any((x - px) ** 2 + (y - py) ** 2 < 350 ** 2 for px, py in corr):
                continue
            near = G['step'] if G['kind'] == 'under' else 250
            if any((x - px) ** 2 + (y - py) ** 2 < near ** 2 for px, py in taken):
                continue
            s = rng.uniform(*G['s'])
            t, td = rng.uniform(0, G['tilt']), rng.uniform(0, 2 * math.pi)
            sink = 20.0 if G['kind'] == 'snag' else 8.0 * s
            items.append(dict(kind=G['kind'], mesh=rng.choice(G['meshes']), x=x, y=y, z=z - sink,
                              yaw=rng.uniform(0, 360), pitch=t * math.cos(td), roll=t * math.sin(td), s=s))
            taken.append((x, y)); got += 1
        report[G['kind']] = (got, G['n'], tries)
    return items, report


def plan():
    items, report = _points()
    print('view fill plan:', report)
    for k in ('near', 'snag'):
        print(k, [(round(i['x']), round(i['y']), round(i['z']), i['mesh'].split('_')[-1]) for i in items if i['kind'] == k])
    return items


def build():
    clear()
    items, report = _points()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cache, made = {}, []
    for k, o in enumerate(items):
        if o['mesh'] not in cache:
            cache[o['mesh']] = unreal.load_asset(o['mesh'])
        if cache[o['mesh']] is None:
            continue
        a = eas.spawn_actor_from_object(cache[o['mesh']], unreal.Vector(o['x'], o['y'], o['z']),
                                        unreal.Rotator(roll=o['roll'], pitch=o['pitch'], yaw=o['yaw']))
        a.set_actor_scale3d(unreal.Vector(o['s'], o['s'], o['s']))
        a.set_actor_label('%s%s_%03d' % (PREFIX, o['kind'], k))
        a.set_folder_path('%s/%s' % (FOLDER, o['kind']))
        made.append(a)
    dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
    dla = unreal.load_asset('/Game/Polyana/DataLayers/DL_Forest')
    for d in dls.get_all_data_layers():
        if d.get_asset() == dla:
            dls.add_actors_to_data_layer(made, d)
    missing = [m for m, v in cache.items() if v is None]
    print('view fill built:', report, 'actors', len(made), 'missing meshes', missing)
    return len(made)


def mist(k=1.6):
    """Дальняя дымка GF_BogMist_Far: ×k от исходной (исходная сохраняется при первом вызове)."""
    a = next((x for x in unreal.EditorLevelLibrary.get_all_level_actors() if x.get_actor_label() == 'GF_BogMist_Far'), None)
    if not a:
        return 'no GF_BogMist_Far'
    c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
    if os.path.exists(MIST_BAK):
        b = json.load(open(MIST_BAK))
    else:
        b = dict(radial=c.get_editor_property('radial_fog_extinction'), height=c.get_editor_property('height_fog_extinction'))
        json.dump(b, open(MIST_BAK, 'w'))
    a.modify()
    c.set_radial_fog_extinction(b['radial'] * k)
    c.set_height_fog_extinction(b['height'] * k)
    return 'far mist x%.2f (base %s)' % (k, b)
