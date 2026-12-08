
"""Рассев лужка: build(seed, size_cm). Акторы в папке Luzhok: Luzhok_Grass (HISM на каждый пучок) и
Luzhok_Romashki (InstancedSkinnedMesh на каждый вариант, ветер DWD_Polyana_Wind). Повторный вызов пересоздаёт."""
import unreal, random, math
Z0 = -0.5
GR = '/Game/Polyana/Flora/Grass/'
RV = '/Game/Polyana/Flora/Romashka/PVE/Variants/Export/SK_Romashka_'
WIND = '/Game/Polyana/Flora/Wind/DWD_Polyana_Wind'
LAWN = {'T01': 1.2, 'T02': 1.2, 'T03': 1.2, 'T04': 1.4, 'T05': 1.4, 'T06': 1.4, 'T07': 0.9, 'T08': 0.9, 'T15': 0.35}
TALL = {'T09': 1.0, 'T10': 1.0, 'T11': 1.2, 'T12': 1.2, 'T13': 1.0, 'T14': 1.0}
STAGES = {'open': (['V04', 'V05', 'V06', 'V07'], 0.45), 'mature': (['V08', 'V09', 'V10', 'V11'], 0.35), 'fading': (['V12', 'V13', 'V14', 'V15'], 0.20)}

def _wpick(rnd, d):
    ks = list(d); return rnd.choices(ks, [d[k] for k in ks])[0]

def _add_comp(actor, cls):
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = sds.k2_gather_subobject_data_for_instance(actor)
    params = unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=cls, blueprint_context=None)
    h, fail = sds.add_new_subobject(params)
    data = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)
    return unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)

def _actor(label):
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in ees.get_all_level_actors():
        if a.get_actor_label() == label: ees.destroy_actor(a)
    a = ees.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
    a.set_actor_label(label); a.set_folder_path('Luzhok')
    _add_comp(a, unreal.SceneComponent)
    return a

def _xf(x, y, yaw, s, tilt=0.0, rnd=None):
    r = unreal.Rotator(roll=rnd.uniform(-tilt, tilt) if rnd else 0, pitch=rnd.uniform(-tilt, tilt) if rnd else 0, yaw=yaw)
    return unreal.Transform(unreal.Vector(x, y, Z0), r, unreal.Vector(s, s, s))

def build(seed=7, size=1000.0, lawn_step=17.0, n_tall_patches=18, n_daisy_clusters=26, tall_single=0.3, daisy_single=0.4):
    rnd = random.Random(seed); h = size / 2
    inside = lambda x, y: abs(x) < h and abs(y) < h
    grass = {}; daisies = {}
    # 1) ковёр низкой травы: дрожащая сетка, гуще/реже по пятнам
    blobs = [(rnd.uniform(-h, h), rnd.uniform(-h, h), rnd.uniform(80, 220), rnd.uniform(0.35, 0.8)) for _ in range(14)]
    n = int(size / lawn_step)
    for i in range(n):
        for j in range(n):
            x = -h + (i + rnd.random()) * lawn_step; y = -h + (j + rnd.random()) * lawn_step
            thin = 1.0
            for bx, by, br, bk in blobs:
                d = math.hypot(x - bx, y - by)
                if d < br: thin = min(thin, bk + (1 - bk) * d / br)
            if rnd.random() > thin: continue
            t = _wpick(rnd, LAWN)
            grass.setdefault(t, []).append(_xf(x, y, rnd.uniform(0, 360), rnd.uniform(0.85, 1.2), 4, rnd))
    # 2) пятна высокой травы
    for _ in range(n_tall_patches):
        cx, cy = rnd.uniform(-h, h), rnd.uniform(-h, h); kind = _wpick(rnd, TALL)
        for _ in range(rnd.randint(5, 12)):
            r = abs(rnd.gauss(0, 30)); a = rnd.uniform(0, 6.283); x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            if not inside(x, y): continue
            t = kind if rnd.random() < 0.7 else _wpick(rnd, TALL)
            grass.setdefault(t, []).append(_xf(x, y, rnd.uniform(0, 360), rnd.uniform(0.85, 1.15), 5, rnd))
    for _ in range(int(size * size / 1e4 * tall_single)):
        x, y = rnd.uniform(-h, h), rnd.uniform(-h, h); t = _wpick(rnd, TALL)
        grass.setdefault(t, []).append(_xf(x, y, rnd.uniform(0, 360), rnd.uniform(0.85, 1.15), 5, rnd))
    # 3) ромашки кучками
    stw = {k: v[1] for k, v in STAGES.items()}
    def daisy(x, y):
        st = _wpick(rnd, stw); v = rnd.choice(STAGES[st][0])
        daisies.setdefault(v, []).append(_xf(x, y, rnd.uniform(0, 360), rnd.uniform(0.9, 1.1)))
    for _ in range(n_daisy_clusters):
        cx, cy = rnd.uniform(-h, h), rnd.uniform(-h, h)
        for _ in range(rnd.randint(5, 18)):
            r = abs(rnd.gauss(0, 35)); a = rnd.uniform(0, 6.283); x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            if inside(x, y): daisy(x, y)
    for _ in range(int(size * size / 1e4 * daisy_single)):
        daisy(rnd.uniform(-h, h), rnd.uniform(-h, h))
    # акторы
    ga = _actor('Luzhok_Grass')
    for t, xs in sorted(grass.items()):
        c = _add_comp(ga, unreal.HierarchicalInstancedStaticMeshComponent)
        c.set_static_mesh(unreal.load_asset(GR + t + '/SM_Grass_' + t + '_Tuft'))
        c.add_instances(xs, False, True, False)
    da = _actor('Luzhok_Romashki')
    for v, xs in sorted(daisies.items()):
        c = _add_comp(da, unreal.InstancedSkinnedMeshComponent)
        c.set_editor_property('skinned_asset', unreal.load_asset(RV + v))
        c.set_editor_property('transform_provider', unreal.load_asset(WIND))
        c.add_instances(xs, [0] * len(xs), False, True)
    return dict(grass={k: len(v) for k, v in grass.items()}, daisies={k: len(v) for k, v in daisies.items()})

# ---- новые растения (07.12.2026) ----
LIB = '/Game/Polyana/Flora/Library/'
MPL = '/Game/Megaplant_Library/'
# вид: актор -> меши с весами; skinned=True - InstancedSkinnedMesh с ветром DWD (Megaplants, PVE);
# clusters=(число кучек, (мин, макс) растений, разброс см); single - одиночных на м2 лужка;
# area=None - квадрат лужка, или ('ring', r0, r1, угол0, угол1) - дуга вокруг центра (см, градусы)
EXTRA = {
    # низкие растения — по всей полянке (круг r 14.5 м, как кольцо травы)
    'Luzhok_Oduvanchik': dict(meshes={LIB + 'Dandelion/SM_dandelion_01_a': 1.0, LIB + 'Dandelion/SM_dandelion_01_b': 1.0,
                                      LIB + 'Dandelion/SM_dandelion_01_c': 0.8, LIB + 'Dandelion/SM_dandelion_01_d': 0.8,
                                      LIB + 'Dandelion/SM_dandelion_01_e': 0.6},
                              clusters=(90, (3, 8), 40.0), single=0.3, scale=(0.85, 1.2), tilt=3, area=('ring', 0, 1450, 0, 360)),
    'Luzhok_Kustik': dict(meshes={LIB + 'Shrub03/SM_shrub_03_a': 1.0, LIB + 'Shrub03/SM_shrub_03_b': 1.0,
                                  LIB + 'Shrub03/SM_shrub_03_c': 0.8, LIB + 'Shrub03/SM_shrub_03_d': 0.8},
                          clusters=(50, (4, 10), 30.0), single=0.1, scale=(0.85, 1.25), tilt=6, area=('ring', 0, 1450, 0, 360)),
    'Luzhok_Klever': dict(meshes={LIB + 'Clover/SM_Clover_A': 1.0, LIB + 'Clover/SM_Clover_B': 1.2, LIB + 'Clover/SM_Clover_C': 1.0},
                          clusters=(60, (2, 5), 45.0), single=0.06, scale=(0.8, 1.15), tilt=1, area=('ring', 0, 1450, 0, 360)),
    # край полянки со стороны леса (углы 10..260)
    'Luzhok_Chernika': dict(skinned=True, meshes={MPL + 'Plant_Bilberry/Plant_Bilberry_01/Plant_Bilberry_01_' + v: w
                                                  for v, w in (('A', 1.0), ('B', 1.0), ('C', 0.7), ('D', 1.2))},
                            clusters=(14, (4, 9), 35.0), single=0.0, scale=(0.85, 1.15), tilt=3, area=('ring', 950, 1400, 10, 260)),
    'Luzhok_Leshchina': dict(skinned=True, meshes={MPL + 'Tree_Common_Hazel/Tree_Common_Hazel_01/Tree_Common_Hazel_01_' + v: w
                                                   for v, w in (('A', 0.3), ('B', 0.8), ('C', 1.0), ('D', 0.9))},
                             clusters=(35, (1, 3), 120.0), single=0.0, scale=(0.85, 1.1), tilt=2, area=('ring', 1150, 1650, 15, 255)),
}
KEEP_CLEAR = [(118.0, -118.0, 70.0)]   # флаг (золотое сечение квадрата 10x10): чисто у основания древка

def _area_pt(rnd, area, h):
    if not area: return rnd.uniform(-h, h), rnd.uniform(-h, h)
    _, r0, r1, a0, a1 = area
    r = math.sqrt(rnd.uniform(r0 * r0, r1 * r1)); a = math.radians(rnd.uniform(a0, a1))
    return r * math.cos(a), r * math.sin(a)

def build_extra(seed=11, size=1000.0, only=None):
    """Новые растения лужка, каждый вид своим актором; траву и ромашки не трогает."""
    h = size / 2; out = {}
    for k, (label, sp) in enumerate(sorted(EXTRA.items())):
        if only and label not in only: continue
        rnd = random.Random(seed * 101 + k); xs = {}; area = sp.get('area')
        def put(x, y):
            if not area and (abs(x) >= h or abs(y) >= h): return
            if any((x - kx) ** 2 + (y - ky) ** 2 < kr * kr for kx, ky, kr in KEEP_CLEAR): return
            m = _wpick(rnd, sp['meshes'])
            xs.setdefault(m, []).append(_xf(x, y, rnd.uniform(0, 360), rnd.uniform(*sp['scale']), sp['tilt'], rnd))
        n, (a, b), sig = sp['clusters']
        for _ in range(n):
            cx, cy = _area_pt(rnd, area, h)
            for _ in range(rnd.randint(a, b)):
                r = abs(rnd.gauss(0, sig)); t = rnd.uniform(0, 6.283); put(cx + r * math.cos(t), cy + r * math.sin(t))
        m2 = size * size / 1e4 if not area else math.pi * (area[2] ** 2 - area[1] ** 2) * (area[4] - area[3]) / 360.0 / 1e4
        for _ in range(int(m2 * sp['single'])):
            put(*_area_pt(rnd, area, h))
        act = _actor(label)
        for m, tl in sorted(xs.items()):
            if sp.get('skinned'):
                c = _add_comp(act, unreal.InstancedSkinnedMeshComponent)
                c.set_editor_property('skinned_asset', unreal.load_asset(m))
                c.set_editor_property('transform_provider', unreal.load_asset(WIND))
                c.add_instances(tl, [0] * len(tl), False, True)
            else:
                c = _add_comp(act, unreal.HierarchicalInstancedStaticMeshComponent)
                c.set_static_mesh(unreal.load_asset(m))
                c.add_instances(tl, False, True, False)
        out[label] = {m.split('/')[-1]: len(v) for m, v in xs.items()}
    return out

# ---- ровная полянка (07.12.2026) ----
# Густота как в центре 10x10 (замер 07.12): низкая трава ~305/м2 (сетка 5.5 см), высокая ~18/м2, ромашки ~16/м2.
# Круг: полная густота до r_full, дальше линейно до 0 к r_end (сантиметры).
def _fade(r, r_full, r_end):
    return 1.0 if r <= r_full else max(0.0, 1.0 - (r - r_full) / (r_end - r_full))

def build_field(part='grass', seed=7, r_full=1350.0, r_end=1700.0, lawn_step=5.5, tall_m2=17.9, daisy_m2=16.3):
    """part='grass' -> Luzhok_Grass (и удаляет Luzhok_Grass_Ring); part='daisies' -> Luzhok_Romashki."""
    rnd = random.Random(seed * 13 + (0 if part == 'grass' else 1))
    R = r_end; area_m2 = math.pi * R * R / 1e4
    def keep(x, y):
        return rnd.random() < _fade(math.hypot(x, y), r_full, r_end)
    def rpt():
        while True:
            x, y = rnd.uniform(-R, R), rnd.uniform(-R, R)
            if x * x + y * y < R * R: return x, y
    out = {}
    if part == 'grass':
        grass = {}
        blobs = [(*rpt(), rnd.uniform(80, 220), rnd.uniform(0.35, 0.8)) for _ in range(int(area_m2 * 0.14))]
        n = int(2 * R / lawn_step)
        for i in range(n):
            for j in range(n):
                x = -R + (i + rnd.random()) * lawn_step; y = -R + (j + rnd.random()) * lawn_step
                if x * x + y * y > R * R or not keep(x, y): continue
                thin = 1.0
                for bx, by, br, bk in blobs:
                    if abs(x - bx) < br and abs(y - by) < br:
                        d = math.hypot(x - bx, y - by)
                        if d < br: thin = min(thin, bk + (1 - bk) * d / br)
                if rnd.random() > thin: continue
                t = _wpick(rnd, LAWN)
                grass.setdefault(t, []).append(_xf(x, y, rnd.uniform(0, 360), rnd.uniform(0.85, 1.2), 4, rnd))
        n_patch = int(area_m2 * tall_m2 * 0.8 / 8.5)
        for _ in range(n_patch):
            cx, cy = rpt(); kind = _wpick(rnd, TALL)
            for _ in range(rnd.randint(5, 12)):
                r = abs(rnd.gauss(0, 30)); a = rnd.uniform(0, 6.283); x, y = cx + r * math.cos(a), cy + r * math.sin(a)
                if x * x + y * y > R * R or not keep(x, y): continue
                t = kind if rnd.random() < 0.7 else _wpick(rnd, TALL)
                grass.setdefault(t, []).append(_xf(x, y, rnd.uniform(0, 360), rnd.uniform(0.85, 1.15), 5, rnd))
        for _ in range(int(area_m2 * tall_m2 * 0.2)):
            x, y = rpt()
            if not keep(x, y): continue
            t = _wpick(rnd, TALL)
            grass.setdefault(t, []).append(_xf(x, y, rnd.uniform(0, 360), rnd.uniform(0.85, 1.15), 5, rnd))
        ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        for a in ees.get_all_level_actors():
            if a.get_actor_label() == 'Luzhok_Grass_Ring': ees.destroy_actor(a)
        ga = _actor('Luzhok_Grass')
        for t, xs in sorted(grass.items()):
            c = _add_comp(ga, unreal.HierarchicalInstancedStaticMeshComponent)
            c.set_static_mesh(unreal.load_asset(GR + t + '/SM_Grass_' + t + '_Tuft'))
            c.add_instances(xs, False, True, False)
        out = {k: len(v) for k, v in grass.items()}
    else:
        daisies = {}
        stw = {k: v[1] for k, v in STAGES.items()}
        def daisy(x, y):
            if x * x + y * y > R * R or not keep(x, y): return
            st = _wpick(rnd, stw); v = rnd.choice(STAGES[st][0])
            daisies.setdefault(v, []).append(_xf(x, y, rnd.uniform(0, 360), rnd.uniform(0.9, 1.1)))
        for _ in range(int(area_m2 * daisy_m2 * 0.6 / 11.5)):
            cx, cy = rpt()
            for _ in range(rnd.randint(5, 18)):
                r = abs(rnd.gauss(0, 35)); a = rnd.uniform(0, 6.283); daisy(cx + r * math.cos(a), cy + r * math.sin(a))
        for _ in range(int(area_m2 * daisy_m2 * 0.4)):
            daisy(*rpt())
        da = _actor('Luzhok_Romashki')
        for v, xs in sorted(daisies.items()):
            c = _add_comp(da, unreal.InstancedSkinnedMeshComponent)
            c.set_editor_property('skinned_asset', unreal.load_asset(RV + v))
            c.set_editor_property('transform_provider', unreal.load_asset(WIND))
            c.add_instances(xs, [0] * len(xs), False, True)
        out = {k: len(v) for k, v in daisies.items()}
    return out
