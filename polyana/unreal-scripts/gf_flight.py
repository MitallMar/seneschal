# gf_flight.py — пролёт «Великий лес» (L_TerrainTest), ролик 1, 09.12.2026. v4: начало над лесом и нырок к болоту.
# Над болотом спиной к дальнему берегу, объективом на лагерь, сквозь дымку на закате → берег → круг над лагерем →
# спуск к котелку (вид из глаз) → резкий разворот назад «на звук» → моргание → разворот и бег вокруг котелка
# в палатку → затемнение. Без звука (звук — отдельно, аудиотреками).
#
# Запуск (уровень L_TerrainTest открыт, sys.path с Saved/Scripts):
#   import gf_flight as FL
#   FL.plan()    — посчитать путь (земля лучами), проверить препятствия, напечатать отчёт; ничего не создаёт
#   FL.build()   — камера Cine_GF_Flight (папка _Cine) + секвенция LS_GF_Flight (ключ на каждый кадр, затемнение,
#                  экспозиция EXPOSURE, птицы gf_birds.place()). Ничего руками в LS_GF_Flight не добавлять — build() её
#                  пересоздаёт целиком; всё, что нужно в ролике, — сюда.
#   FL.draft()   — черновой рендер 960×540 (temporal 2, разогрев 150) → C:/Polyana/Export/_video/GF_Flight_draft.mp4
#
# Оси плана: +X север, +Y восток, см. Шатёр: центр (−300; −150), вход на 65°. Костёр (−4; 484).
# Болото: берег у камня ~Y 14–16 м, дальний берег Y ≈ 30 м, вода Z −125. Дымка GF_BogMist (Y 12…52 м).
# Солнце с запада–северо-запада (2,5°): в начале снимаем против солнца — лагерь силуэтом, дымка светится.
#
# Всё движение считается здесь (а не кривыми секвенсора): путь — кривая Эрмита по опорным точкам с временем,
# вид из глаз — свои функции (дыхание, разворот с перелётом, качание при беге). Ключ на каждый кадр, LINEAR.
import math

FPS = 30
SEQ = '/Game/Polyana/Cinematics/LS_GF_Flight'
CAM = 'Cine_GF_Flight'
LEVEL = '/Game/Polyana/Maps/L_TerrainTest'

TENT = (-300.0, -150.0)
TENT_YAW = 65.0                     # вход палатки смотрит сюда (Camp_Tent2: yaw −25°, вход в локальном +Y)
# 09.12: конусная палатка вместо шатра. Пирамида 240×280 см, вершина 165 см; край основания у входа — 145 см от
# центра. Створки открыты: щель ±37 см у земли, сходится к нулю на 150 см; плоскость входа наклонная
# (на высоте z — в ~134 − 0,87·z см от центра). Точка «у входа» — в 170 см от центра, дальше пригнувшись внутрь.
# 10.12: палатка со смещённой вершиной (tent2_offset): шест и вершина в 46,7 см от центра к входу; каждая точка полотна
# сдвинута к входу на 0,283·z, ширина щели по высоте прежняя (на 72 см — ±20 см). Плоскость входа — в ~134 − 0,587·z см
# от центра (на высоте глаз 72 см — ~92 см вместо ~71). Шест (r ~3 см) стоит на оси бега: раньше конец бега (40 см)
# приходился в 4 см от шеста — теперь 75 см (до шеста ~25 см), и в последние RUN_STOP_LEN см бег плавно гаснет.
TENT_DOOR_R = 170.0
TENT_ENTRY = (TENT[0] + TENT_DOOR_R * math.cos(math.radians(TENT_YAW)),
              TENT[1] + TENT_DOOR_R * math.sin(math.radians(TENT_YAW)))     # (−228; 4)
TENT_INSIDE_R = 75.0                # куда «вползает» камера (от центра по оси входа); 09.12 было 40 (центральный шест)
RUN_STOP_LEN, RUN_V_STOP = 50.0, 40.0   # торможение внутри: за сколько см до конца бега и до какой скорости, см/с
FIRE = (-4.0, 484.0)
POT_DEFAULT = (-4.0, 484.0, 8.0)    # если актора Pot_Body нет
WATER_Z = -125.0
FOCAL = 24.0
# ветер сканов Megascans (M_MS_Foliage) — дорожкой коллекции QMPC_GlobalFoliageActor в секвенции (по умолчанию 2 / 1)
PLANT_WIND = {'Wind Strength Plants': 6.0, 'Wind Speed Plants': 0.7}
MPC = '/Game/Fab/MaterialParameterCollection/QMPC_GlobalFoliageActor'
# экспозиция камеры (09.12, решение пользователя: тёмный отрезок над водой — +1,5 на камере, свет сцены не трогать).
# Дорожка CameraComponent → PostProcessSettings.AutoExposureBias, кубическая (авто-касательные); на камере включён свой
# auto_exposure_bias 1,0 — иначе дорожка не действует. (секунды, значение); None — последний кадр секвенции.
# 10.12: перенесено в скрипт из секвенции (раньше стояло руками, build() стирало).
EXPOSURE = [(0.0, 1.0), (16.0, 1.0), (18.0, 2.5), (25.0, 2.5), (27.5, 1.0), (None, 1.0)]

# --- времена, с ---
# 09.12 (v3): над водой наискосок через всё болото (~30 м), подъём «краном» над берегом, высокая дуга ~100°
# над открытой стороной (болото/прогалина) вместо полного круга, спуск к котелку
# 09.12 (v4): НАЧАЛО над лесом и нырок к болоту (0…T0), дальше — пролёт v3 со сдвигом времени SHIFT.
# Высоко (80 м) с северо-запада, взгляд на юго-восток (гора, лес, долина реки), медленно к болоту; над «колодцем» в
# южной части болота (самый свободный столб над водой, запас ~2 м до крон) — почти отвесный нырок по спирали:
# взгляд вниз, разворот вправо ~146° к лагерю, у воды выравнивается и идёт над водой к нашему берегу.
T0 = 18.5                           # конец нырка, начало прохода над водой
WELL = (-750.0, 2200.0)             # «колодец» над болотом
OPEN_AZ = 140.0                     # курс начального плана (на гору)
# v4c: старт на 110 м (было 80) — с 80 м реку в 2 км закрывал лес на краю поймы
OPEN_P = [(0.0, 20000.0, 11000.0), (10.0, 6000.0, 8200.0)]     # (t, отступ назад от WELL по курсу, см; высота Z, см)
OPEN_HIGH = (13.5, 6200.0)          # над колодцем: (t, Z) — камера тормозит и дальше почти отвесно вниз
# взгляд: v4b — горизонт ниже в кадре (было −8…−12°), гора дальше от верхнего края; нырок — вправо до курса на север
OPEN_L = [(0.0, 140.0, -3.5), (10.0, 141.0, -6.0), (13.0, 155.0, -48.0), (15.5, 240.0, -74.0), (17.3, 330.0, -45.0)]   # (t, yaw, pitch)
# ARC=False (v4): без подъёма «краном» и дуги — нырок уже показывает лагерь сверху, а дуга не помещается среди крон
# (проверка gf_trees: прибрежные ольхи и ивы закрывают спуск с дуги к котелку под любым углом). Вместо них —
# над водой вдоль дальней половины болота и низом, между ольхами, к котелку (коридор с запасом 0,7–3 м до крон).
ARC = False
# сухостой, ветки которого заходят в путь нырка ближе 2 м (решение пользователя 15:10 — убрать); clear_well()
# переносит их в выключенный слой DL_Removed (не удаляет), restore_well() возвращает в DL_Forest
WELL_SNAGS = ['GF_T_snag_155', 'GF_T_snag_151', 'GF_T_snag_125', 'GF_T_snag_123', 'GF_B_snag_024', 'GF_B_snag_023']
DL_REMOVED = '/Game/Polyana/DataLayers/DL_Removed'
SHIFT = T0 - 4.0                    # сдвиг времени v3 (для ARC=True)
if ARC:
    T_SHORE, T_CIRCLE0, T_CIRCLE1, T_ARRIVE = T0 + 7.5, 15.0 + SHIFT, 22.0 + SHIFT, 27.0 + SHIFT
    T_APPROACH = 25.3 + SHIFT       # точка над спуском к котелку (со стороны болота)
    WATER = [(T0, WELL[0], WELL[1], 380), (T0 + 4.0, 150, 1900, 380), (T_SHORE, 1250, 1350, 420)]
else:
    # v4b (решение пользователя 15:10): «больше пролёта над водой после нырка, показать воду лицом» — из колодца
    # вдоль болота на север низко (2,5 м), взгляд вперёд-вниз на воду; у северного края — поворот налево, лагерь
    # открывается через воду; дальше коридор между ольхами к котелку
    T_SHORE = T0 + 12.0             # выход к нашему берегу
    T_APPROACH, T_ARRIVE = T0 + 16.5, T0 + 18.5
    T_CIRCLE0, T_CIRCLE1 = T0, T0   # (дуги нет; нужны plan())
    WATER = [(T0, WELL[0], WELL[1], 300), (T0 + 3.5, 150, 2300, 250), (T0 + 7.0, 1150, 2350, 250),
             (T0 + 9.5, 1330, 2120, 270), (T_SHORE, 850, 1830, 300)]
    SHORE = [(T0 + 13.8, 650, 1450, 260), (T0 + 15.3, 420, 1080, 240)]
    # цели взгляда над водой: вперёд по болоту (низко над водой у дальнего, северного края), затем лагерь
    WATER_LOOK = [(T0, (3200.0, 2350.0, -60.0)), (T0 + 6.0, (3400.0, 2300.0, -40.0)), (T0 + 9.5, (900.0, 300.0, 120.0))]
ARC_TH0, ARC_TH1 = 50.0, 130.0      # дуга против часовой целиком над водой (v3: 39–141°, шла сквозь кроны)
T_TURN, TURN_D = T_ARRIVE + 3.0, 0.50          # разворот «на звук»: начало, длительность
BLINK = tuple(T_TURN + d for d in (0.62, 0.69, 0.73, 0.85))   # затемнение 0→1, держим, 1→0
T_BACK0, T_BACK1 = T_TURN + 1.40, T_TURN + 1.90  # разворот обратно, к бегу
T_RUN = T_TURN + 1.60                            # старт бега
CIRCLE_R = 2000.0                   # радиус дуги над лагерем, см (v4: 20 м — дуга над водой; v3 1800)
CIRCLE_H = 2200.0                   # высота дуги над землёй в центре лагеря (v4: 22 м, взгляд ~47°; v3 1850)
EYE, EYE_DUCK = 160.0, 72.0         # высота глаз; пригнуться у входа палатки (щель на 72 см — ±20 см)
DUCK_LEN = 200.0                    # за сколько см до входа начинает пригибаться
POV_DIST = 160.0                    # от котелка до глаз (по горизонтали); 110 — смотрел почти отвесно
RUN_V, RUN_V_DOOR = 420.0, 160.0    # бег, см/с; у проёма
RUN_R = 125.0                       # радиус обегания котелка
# «с рук» на пролёте (до прихода к котелку): плавание, покачивание, дрожь, завал в поворотах. 1.0 — как задумано
HAND = 1.0

# «рука» пролёта: (амплитуда, частота Гц, фаза); см для x/y/z, градусы для поворотов.
# 'v4c' — как было (с мелкой дрожью 2–3 Гц); 'smooth' (09.12, просьба пользователя: «плавнее и реже, сейчас
# как дрон с плохим стабом») — дрожь убрана, осталось медленное плавание 0,05–0,2 Гц, амплитуды меньше.
# 'gimbal' (09.12, 17:55): пользователю мешает и медленное плавание («как будто порывы ветра отрабатывает дрон и стабилизатор») —
# без плавания совсем, как камера на кране/стедикаме; остаётся только лёгкий завал в поворотах (вдвое меньше).
HAND_STYLE = 'gimbal'
HAND_WOB = {
    'v4c': dict(x=((4.0, 0.21, 0.3), (2.0, 0.53, 1.7), (0.6, 2.3, 0.4)),
                y=((4.0, 0.17, 2.1), (2.0, 0.61, 0.2), (0.6, 2.7, 1.1)),
                z=((3.0, 0.26, 1.2), (1.5, 0.71, 2.6), (0.5, 3.1, 0.9)),
                yaw=((0.55, 0.13, 0.5), (0.3, 0.37, 2.2), (0.08, 2.9, 1.3)),
                pitch=((0.45, 0.16, 1.9), (0.25, 0.43, 0.6), (0.07, 3.3, 2.4)),
                roll=((0.7, 0.11, 0.9), (0.35, 0.47, 2.8), (0.08, 2.6, 0.2))),
    'gimbal': dict(x=(), y=(), z=(), yaw=(), pitch=(), roll=(), bank=0.5),
    'smooth': dict(x=((3.0, 0.07, 0.3), (1.0, 0.17, 1.7)),
                   y=((3.0, 0.06, 2.1), (1.0, 0.19, 0.2)),
                   z=((2.0, 0.09, 1.2), (0.7, 0.21, 2.6)),
                   yaw=((0.30, 0.05, 0.5), (0.10, 0.14, 2.2)),
                   pitch=((0.22, 0.06, 1.9), (0.08, 0.16, 0.6)),
                   roll=((0.35, 0.05, 0.9), (0.10, 0.13, 2.8))),
}

U = (math.cos(math.radians(TENT_YAW)), math.sin(math.radians(TENT_YAW)))   # от шатра к костру


# ---------------- общая математика (без unreal — проверяется и в облаке) ----------------

def _lerp(a, b, s):
    return a + (b - a) * s


def _smooth(s):
    s = min(1.0, max(0.0, s))
    return s * s * (3 - 2 * s)


def _whip(s, over=0.06, cut=0.7):
    """Резкий поворот головы: мягкое начало, перелёт на over, возврат. Пик ~1000°/с на 180° за 0,5 с."""
    s = min(1.0, max(0.0, s))
    if s < cut:
        u = s / cut
        return (1 + over) * u ** 3 * (u * (6 * u - 15) + 10)
    return 1 + over - over * _smooth((s - cut) / (1 - cut))


def _hermite(pts, t):
    """pts: [(t, (x, y, z), zero_tangent)] — кубическая Эрмита, касательные по соседям (Катмулл–Ром с временем)."""
    n = len(pts)
    if t <= pts[0][0]:
        return pts[0][1]
    if t >= pts[-1][0]:
        return pts[-1][1]

    def tan(i):
        if pts[i][2]:
            return (0.0, 0.0, 0.0)
        if i == 0 or i == n - 1:
            a, b = (0, 1) if i == 0 else (n - 2, n - 1)
            return tuple((pts[b][1][k] - pts[a][1][k]) / (pts[b][0] - pts[a][0]) for k in range(3))
        t0, p0, _ = pts[i - 1]; t2, p2, _ = pts[i + 1]
        return tuple((p2[k] - p0[k]) / (t2 - t0) for k in range(3))
    for i in range(n - 1):
        ta, pa, _ = pts[i]; tb, pb, _ = pts[i + 1]
        if ta <= t <= tb:
            h = tb - ta; s = (t - ta) / h
            ma, mb = tan(i), tan(i + 1)
            h00 = 2 * s ** 3 - 3 * s ** 2 + 1; h10 = s ** 3 - 2 * s ** 2 + s
            h01 = -2 * s ** 3 + 3 * s ** 2; h11 = s ** 3 - s ** 2
            return tuple(h00 * pa[k] + h10 * h * ma[k] + h01 * pb[k] + h11 * h * mb[k] for k in range(3))


def _look(p, q):
    dx, dy, dz = q[0] - p[0], q[1] - p[1], q[2] - p[2]
    return math.degrees(math.atan2(dy, dx)), math.degrees(math.atan2(dz, math.hypot(dx, dy)))


def _unwrap(prev, a):
    if prev is None:
        return a
    while a - prev > 180:
        a -= 360
    while a - prev < -180:
        a += 360
    return a


def _run_path(ground):
    """Путь бега: от точки взгляда вокруг котелка (против часовой, от стороны болота) к проёму и внутрь шатра.
    Возвращает список точек (x, y) через 5 см, длину до проёма и общую длину."""
    raw = []
    a0 = TENT_YAW
    d_door = math.hypot(TENT_ENTRY[0] - FIRE[0], TENT_ENTRY[1] - FIRE[1])
    a_door = math.degrees(math.atan2(TENT_ENTRY[1] - FIRE[1], TENT_ENTRY[0] - FIRE[0])) % 360
    a1 = a_door - math.degrees(math.acos(RUN_R / d_door))        # точка касания: дальше — прямо к проёму
    while a1 < a0:
        a1 += 360
    na = max(6, int((a1 - a0) / 5))
    for i in range(0, na + 1):                  # дуга против часовой: от стороны болота до касательной на проём
        a = math.radians(a0 + (a1 - a0) * i / na)
        r = _lerp(POV_DIST, RUN_R, _smooth(i / 6))
        raw.append((FIRE[0] + r * math.cos(a), FIRE[1] + r * math.sin(a)))
    inside = (TENT[0] + TENT_INSIDE_R * U[0], TENT[1] + TENT_INSIDE_R * U[1])
    for p, q in ((raw[-1], TENT_ENTRY), (TENT_ENTRY, inside)):
        d = math.hypot(q[0] - p[0], q[1] - p[1]); k = max(1, int(d / 10))
        for j in range(1, k + 1):
            raw.append((_lerp(p[0], q[0], j / k), _lerp(p[1], q[1], j / k)))
    # сгладить углы (скользящее среднее), затем равномерно через 5 см
    sm = []
    for i in range(len(raw)):
        w = raw[max(0, i - 4): i + 5]
        sm.append((sum(p[0] for p in w) / len(w), sum(p[1] for p in w) / len(w)))
    sm[0] = raw[0]; sm[-1] = raw[-1]
    pts, acc = [sm[0]], [0.0]
    for p in sm[1:]:
        acc.append(acc[-1] + math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1])); pts.append(p)
    out, s, j = [], 0.0, 0
    while s <= acc[-1]:
        while acc[j + 1] < s:
            j += 1
        f = (s - acc[j]) / max(1e-6, acc[j + 1] - acc[j])
        out.append((_lerp(pts[j][0], pts[j + 1][0], f), _lerp(pts[j][1], pts[j + 1][1], f)))
        s += 5.0
    # длина до проёма
    s_door = min(range(len(out)), key=lambda i: math.hypot(out[i][0] - TENT_ENTRY[0], out[i][1] - TENT_ENTRY[1])) * 5.0
    # высота земли вдоль пути, сглаженная (≈50 см)
    gz = [ground(x, y) for x, y in out]
    gzs = [sum(gz[max(0, i - 5): i + 6]) / len(gz[max(0, i - 5): i + 6]) for i in range(len(gz))]
    return out, gzs, s_door, (len(out) - 1) * 5.0


def _wob(t, parts):
    """Плавный «шум» без случайности: сумма синусов с несоизмеримыми частотами (одинаков в каждом рендере)."""
    return sum(a * math.sin(2 * math.pi * f * t + ph) for a, f, ph in parts)


def _handheld(frames):
    """Пролёт не по рельсам: на t <= T_ARRIVE добавляет плавание (см), покачивание (°), мелкую дрожь и завал
    в поворотах (крен по скорости поворота). К приходу к котелку плавно уходит в «руку» вида из глаз."""
    if HAND <= 0:
        return
    yaws = [f['yaw'] for f in frames]
    rate = [0.0] + [(yaws[i] - yaws[i - 1]) * FPS for i in range(1, len(yaws))]
    sm, w = [], int(FPS * 0.5)                        # скорость поворота, сглаженная за 0,5 с
    for i in range(len(rate)):
        a = rate[max(0, i - w): i + w + 1]
        sm.append(sum(a) / len(a))
    for i, f in enumerate(frames):
        t = f['t']
        if t > T_ARRIVE:
            break
        k = HAND * (1.0 if t < T_ARRIVE - 2.0 else _lerp(1.0, 0.0, _smooth((t - (T_ARRIVE - 2.0)) / 2.0)))
        k *= _smooth(t / 0.8) if t < 0.8 else 1.0      # первый кадр — точно в начале пути
        hi = 1.0 + 0.6 * _smooth((f['z'] - 400.0) / 800.0)   # высоко — больше ветра, чуть сильнее болтает
        W = HAND_WOB[HAND_STYLE]
        f['x'] += k * hi * _wob(t, W['x'])
        f['y'] += k * hi * _wob(t, W['y'])
        f['z'] += k * hi * _wob(t, W['z'])
        f['yaw'] += k * _wob(t, W['yaw'])
        f['pitch'] += k * _wob(t, W['pitch'])
        bank = max(-4.0, min(4.0, 0.05 * sm[i])) * W.get('bank', 1.0)
        f['roll'] += k * (bank + _wob(t, W['roll']))


# сглаживание взгляда на отрезках (кадр от, до, сигма в кадрах): конец нырка v4c был рывком — на кадре 555
# тангаж и курс резко останавливались (скачок скорости поворота 1,2°/кадр). Положение камеры не меняется.
VIEW_SMOOTH = [(380, 760, 10.0)]


def _smooth_view(frames):
    for a, b, sg in VIEW_SMOOTH:
        r = int(3 * sg)
        w = [math.exp(-0.5 * (k / sg) ** 2) for k in range(-r, r + 1)]
        src = {k: [f[k] for f in frames] for k in ('yaw', 'pitch', 'roll')}
        n = len(frames)
        for i in range(max(0, a), min(n, b)):
            # вес сглаживания плавно входит и выходит на краях отрезка
            e = min(1.0, (i - a) / (2 * sg), (b - 1 - i) / (2 * sg))
            e = _smooth(max(0.0, e))
            for k in ('yaw', 'pitch', 'roll'):
                s = sw = 0.0
                for j, wj in zip(range(i - r, i + r + 1), w):
                    jj = min(n - 1, max(0, j))
                    s += wj * src[k][jj]; sw += wj
                frames[i][k] = _lerp(src[k][i], s / sw, e)


def trajectory(ground, pot=POT_DEFAULT):
    """Кадры: список dict(f, x, y, z, roll, pitch, yaw, fade, focus). ground(x, y) — высота земли (см), над водой — вода."""
    ref = lambda x, y: max(ground(x, y), WATER_Z)
    C = ((TENT[0] + FIRE[0]) / 2, (TENT[1] + FIRE[1]) / 2)
    zC = ground(*C)
    V = (FIRE[0] + POV_DIST * U[0], FIRE[1] + POV_DIST * U[1])
    zV = ground(*V) + EYE
    A = (FIRE[0] + 260 * U[0], FIRE[1] + 260 * U[1])
    tgt_c = (C[0], C[1], zC + 100)

    # --- опорные точки пролёта (до прихода к котелку) ---
    def at(x, y, h):
        return (x, y, ref(x, y) + h)
    # над водой: из юго-восточного угла болота наискосок к северной части нашего берега; сухостой GF_B_snag_016
    # (X 300…680, Y 2030…2280) остаётся справа в ~3 м
    P = []
    ux, uy = math.cos(math.radians(OPEN_AZ)), math.sin(math.radians(OPEN_AZ))
    for t_, back, z_ in OPEN_P:
        P.append((t_, (WELL[0] - back * ux, WELL[1] - back * uy, z_), False))
    P.append((OPEN_HIGH[0], (WELL[0], WELL[1], OPEN_HIGH[1]), True))
    P += [(t, at(x, y, h), t == T0) for t, x, y, h in WATER]       # дно нырка — касательная 0, без «провала» к воде
    if ARC:
        th0, th1 = math.radians(ARC_TH0), math.radians(ARC_TH1)
        pa = (C[0] + CIRCLE_R * math.cos(th0), C[1] + CIRCLE_R * math.sin(th0))
        P.append((13.3 + SHIFT, (_lerp(WATER[-1][1], pa[0], 0.7), _lerp(WATER[-1][2], pa[1], 0.7), zC + 0.55 * CIRCLE_H), False))
        # дуга: угловая скорость с почти нуля (после подъёма «краном») до полной и к концу снова падает
        t0, t1, steps = T_CIRCLE0, T_CIRCLE1, 60
        w = [_lerp(0.2, 1.0, _smooth((i / steps) * (t1 - t0) / 2.0)) *
             _lerp(0.45, 1.0, _smooth((steps - i) / steps * (t1 - t0) / 2.0)) for i in range(steps + 1)]
        acc = [0.0]
        for i in range(steps):
            acc.append(acc[-1] + (w[i] + w[i + 1]) / 2)
        for i in range(0, steps + 1, 3):
            th = th0 + (th1 - th0) * acc[i] / acc[-1]
            P.append((t0 + (t1 - t0) * i / steps,
                      (C[0] + CIRCLE_R * math.cos(th), C[1] + CIRCLE_R * math.sin(th), zC + CIRCLE_H), False))
        pb = (C[0] + CIRCLE_R * math.cos(th1), C[1] + CIRCLE_R * math.sin(th1))
        P.append((23.8 + SHIFT, (_lerp(pb[0], A[0], 0.5), _lerp(pb[1], A[1], 0.5), zC + 800), False))
    else:
        for t_, x_, y_, h_ in SHORE:
            P.append((t_, at(x_, y_, h_), False))
    P.append((T_APPROACH, (A[0], A[1], ground(*A) + 230), False))
    P.append((T_ARRIVE, (V[0], V[1], zV), True))
    # цели взгляда
    if ARC:
        L = [(T0, tgt_c, False), (12.5 + SHIFT, tgt_c, False), (T_CIRCLE0, (C[0], C[1], zC + 40), False),
             (T_CIRCLE1, (C[0], C[1], zC + 40), False), (23.8 + SHIFT, (C[0], C[1], zC + 20), False), (T_APPROACH, (pot[0], pot[1], pot[2] + 30), False),
             (T_ARRIVE, pot, True)]
    else:
        L = [(t_, q_, False) for t_, q_ in WATER_LOOK] + [(T_SHORE, tgt_c, False),
             (T_APPROACH, (pot[0], pot[1], pot[2] + 30), False), (T_ARRIVE, pot, True)]

    run, run_gz, s_door, s_end = _run_path(ground)
    # профиль скорости бега: разгон 0,6 с, бег, к проёму — сбросить до RUN_V_DOOR
    dt = 1.0 / (FPS * 8)
    t, s, v, prof = T_RUN, 0.0, 0.0, []
    while s < s_end:
        vt = RUN_V * _smooth((t - T_RUN) / 0.6)
        if s > s_door - 140:
            vt = min(vt, _lerp(RUN_V, RUN_V_DOOR, _smooth((s - (s_door - 140)) / 140)))
        if s > s_end - RUN_STOP_LEN:            # 10.12: внутри палатки — плавная остановка перед шестом
            vt = min(vt, _lerp(RUN_V_DOOR, RUN_V_STOP, _smooth((s - (s_end - RUN_STOP_LEN)) / RUN_STOP_LEN)))
        v = vt
        prof.append((t, s, v))
        s += v * dt; t += dt
    t_door = next(p[0] for p in prof if p[1] >= s_door)
    t_fade0 = next((p[0] for p in prof if p[1] >= s_door + 40), prof[-1][0])
    t_fade1 = t_fade0 + 0.7
    t_end = t_fade1 + 0.6

    def run_at(tq):
        """(x, y, z_земли, скорость, s) на пути бега в момент tq."""
        if tq <= T_RUN:
            sq, vq = 0.0, 0.0
        else:
            k = min(len(prof) - 1, int((tq - T_RUN) / dt))
            sq, vq = prof[k][1], prof[k][2]
            if k == len(prof) - 1:
                sq = min(s_end, sq + vq * (tq - prof[k][0]))
        fi = min(len(run) - 1.0, sq / 5.0)
        i = int(fi); j = min(len(run) - 1, i + 1); k = fi - i
        return (_lerp(run[i][0], run[j][0], k), _lerp(run[i][1], run[j][1], k),
                _lerp(run_gz[i], run_gz[j], k), vq, sq)

    def run_yaw(tq):
        """Куда смотрит бегущий: на 1,2 м вперёд по пути, с оглядкой на проём (вес 0,35), внутри — по пути."""
        x, y, _, _, sq = run_at(tq)
        i = min(len(run) - 1, int((sq + 120) / 5.0))
        j = max(0, i - 1)
        ax, ay = (run[i][0] - x, run[i][1] - y) if i * 5.0 > sq + 1 else (run[i][0] - run[j][0], run[i][1] - run[j][1])
        n = math.hypot(ax, ay) or 1.0
        w = 0.35 if sq < s_door - 60 else 0.0
        dx, dy = TENT_ENTRY[0] - x, TENT_ENTRY[1] - y
        m = math.hypot(dx, dy) or 1.0
        return math.degrees(math.atan2((1 - w) * ay / n + w * dy / m, (1 - w) * ax / n + w * dx / m))

    yaw_pot, pitch_pot = _look((V[0], V[1], zV), pot)
    yaw_bog = yaw_pot - 180.0
    t_b1_yaw = run_yaw(T_BACK1)

    frames, prev_yaw, phase = [], None, 0.0
    open_keys = None
    nf = int(round(t_end * FPS))
    for f in range(nf + 1):
        t = f / FPS
        roll = 0.0
        fade = 0.0
        if t < T0:                                          # начало: над лесом и нырок
            p = _hermite(P, t)
            if open_keys is None:
                pT = _hermite(P, T0)
                yT, pT_ = _look(pT, _hermite(L, T0))
                while yT < OPEN_L[-1][1]:
                    yT += 360.0
                open_keys = ([(k[0], (k[1], k[2], 0.0), False) for k in OPEN_L] +
                             [(T0, (yT, pT_, 0.0), False)])
            yaw, pitch, _ = _hermite(open_keys, t)
            focus = 100000.0
            x, y, z = p
        elif t <= T_ARRIVE:                                 # пролёт
            p = _hermite(P, t)
            yaw, pitch = _look(p, _hermite(L, t))
            focus = math.dist(p, _hermite(L, t))
            x, y, z = p
        else:                                               # вид из глаз
            x, y, gz, v, sq = run_at(t)
            eye = EYE if sq < s_door - DUCK_LEN else _lerp(EYE, EYE_DUCK, _smooth((sq - (s_door - DUCK_LEN)) / DUCK_LEN))
            if t < T_RUN:
                x, y, z = V[0], V[1], zV
            else:
                z = gz + eye
            # курс взгляда
            if t < T_TURN:
                yaw, pitch = yaw_pot, pitch_pot
            elif t < T_TURN + TURN_D:
                s_ = (t - T_TURN) / TURN_D
                yaw = yaw_pot - 180.0 * _whip(s_)        # через левое плечо; обратно — через правое
                pitch = _lerp(pitch_pot, -4.0, _smooth(s_ * 1.6))
                roll = -4.0 * math.sin(math.pi * s_)
            elif t < T_BACK0:
                s_ = (t - T_TURN - TURN_D) / (T_BACK0 - T_TURN - TURN_D)
                yaw = yaw_bog + 6.0 * math.sin(math.pi * s_) * (1 - s_)     # вглядывается
                pitch = -4.0 + 1.5 * math.sin(math.pi * s_)
            elif t < T_BACK1:
                s_ = _smooth((t - T_BACK0) / (T_BACK1 - T_BACK0))
                tgt = _unwrap(yaw_bog, t_b1_yaw)        # кратчайшим путём
                yaw = _lerp(yaw_bog, tgt, s_)
                pitch = _lerp(-4.0, -7.0, s_)
            else:
                yaw = run_yaw(t)
                # пригибаясь — взгляд ниже, в щель входа; внутри — чуть выше
                pitch = (-7.0 if sq < s_door - DUCK_LEN else
                         _lerp(-7.0, -12.0, _smooth((sq - (s_door - DUCK_LEN)) / DUCK_LEN)) if sq < s_door else
                         _lerp(-12.0, -4.0, _smooth((sq - s_door) / 80)))
            # дыхание и рука: тише у котелка, сильнее после разворота
            k_br = 1.0 if t < T_TURN else 1.8
            z += k_br * 0.6 * math.sin(2 * math.pi * 0.28 * t)
            yaw += k_br * 0.22 * (math.sin(2 * math.pi * 0.37 * t) + 0.6 * math.sin(2 * math.pi * 0.91 * t + 1.0))
            pitch += k_br * 0.18 * (math.sin(2 * math.pi * 0.43 * t + 2.0) + 0.5 * math.sin(2 * math.pi * 1.13 * t))
            # бег: шаг ~2,7 Гц, качание в стороны вдвое медленнее
            if t >= T_RUN:
                kv = min(1.0, v / RUN_V)
                phase += 2 * math.pi * (1.4 + 1.3 * kv) / FPS
                z += kv * 3.5 * math.cos(phase)
                side = kv * 2.5 * math.sin(phase / 2)
                ry = math.radians(yaw)
                x += -math.sin(ry) * side; y += math.cos(ry) * side
                roll += kv * 1.3 * math.sin(phase / 2)
                pitch += kv * 0.9 * math.sin(phase + 0.6)
                yaw += kv * 0.7 * math.sin(phase / 2 + 0.3)
            focus = 130.0 if t < T_TURN else (900.0 if t < T_BACK1 else 250.0)
            # моргание и затемнение в шатре
            b0, b1, b2, b3 = BLINK
            if b0 <= t < b1:
                fade = _smooth((t - b0) / (b1 - b0))
            elif b1 <= t < b2:
                fade = 1.0
            elif b2 <= t < b3:
                fade = 1.0 - _smooth((t - b2) / (b3 - b2))
            if t >= t_fade0:
                fade = _smooth((t - t_fade0) / (t_fade1 - t_fade0))
        yaw = _unwrap(prev_yaw, yaw)
        prev_yaw = yaw
        frames.append(dict(f=f, t=t, x=x, y=y, z=z, roll=roll, pitch=pitch, yaw=yaw, fade=fade, focus=focus))
    _handheld(frames)
    _smooth_view(frames)
    info = dict(end=nf, t_door=t_door, t_fade0=t_fade0, run_len=s_end, s_door=s_door, C=C, V=V, zC=zC, zV=zV,
                run=run, P=P)
    return frames, info


# ---------------- Unreal ----------------

def _u():
    import unreal
    return unreal


def _actors():
    unreal = _u()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    return eas.get_all_level_actors()


def _terrain_ground():
    """Высота земли лучом сверху: всё, кроме земли (Mesh Terrain), игнорируется — деревья, покров, стоянка, вода."""
    unreal = _u()
    world = unreal.EditorLevelLibrary.get_editor_world()
    ign, terr = [], []
    for a in _actors():
        lb, cn = a.get_actor_label(), a.get_class().get_name()
        if lb.startswith('PreviewSection') or 'MeshPartition' in cn or 'Section' in cn:
            terr.append(lb)
        else:
            ign.append(a)
    cache = {}

    def g(x, y):
        key = (round(x / 5), round(y / 5))
        if key in cache:
            return cache[key]
        h = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 5000), unreal.Vector(x, y, -3000),
                                                   unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ign,
                                                   unreal.DrawDebugTrace.NONE, True)
        z = None
        if h is not None:
            tt = h.to_tuple()
            if tt[0]:
                z = tt[4].z
        if z is None:
            import gf_camp_scene as CS
            z = CS.ground_z(x, y)
        cache[key] = z
        return z
    return g, len(terr), len(ign)


def _pot():
    for a in _actors():
        if a.get_actor_label() == 'Pot_Body':
            p = a.get_actor_location()
            return (p.x, p.y, p.z + 12.0)          # середина котелка (начало координат — у дужки/дна)
    return POT_DEFAULT


def plan(step=3, sweep_r=35.0):
    """Посчитать путь и проверить: зазор над землёй/водой и препятствия (сфера sweep_r вдоль пути пролёта)."""
    unreal = _u()
    g, nt, ni = _terrain_ground()
    pot = _pot()
    frames, info = trajectory(g, pot)
    world = unreal.EditorLevelLibrary.get_editor_world()
    cam_ign = [a for a in _actors() if a.get_actor_label().startswith(('Cine', 'GF_BogMist', 'Lighting'))]
    hits, low = {}, []
    for i in range(0, len(frames) - step, step):
        a, b = frames[i], frames[i + step]
        if a['t'] > T_ARRIVE + 0.5:
            break
        gr = max(g(a['x'], a['y']), WATER_Z)
        if a['z'] - gr < 60:
            low.append((round(a['t'], 1), round(a['z'] - gr)))
        h = unreal.SystemLibrary.sphere_trace_single(world, unreal.Vector(a['x'], a['y'], a['z']),
                                                     unreal.Vector(b['x'], b['y'], b['z']), sweep_r,
                                                     unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, cam_ign,
                                                     unreal.DrawDebugTrace.NONE, True)
        if h is not None:
            tt = h.to_tuple()
            if tt[0] and tt[9] is not None:
                lb = tt[9].get_actor_label()
                hits.setdefault(lb, round(a['t'], 1))
    # видимость лагеря с дуги: луч камера → центр лагеря; кто загораживает и сколько кадров
    C = info['C']; zc = info['zC'] + 40
    occ, blk = 0, {}
    nf = 0
    for fr_ in frames:
        if not (T_CIRCLE0 - 1.0 <= fr_['t'] <= T_CIRCLE1 + 0.5) or fr_['f'] % 3:
            continue
        nf += 1
        h = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(fr_['x'], fr_['y'], fr_['z']),
                                                   unreal.Vector(C[0], C[1], zc),
                                                   unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, cam_ign,
                                                   unreal.DrawDebugTrace.NONE, True)
        if h is not None:
            tt = h.to_tuple()
            if tt[0] and tt[9] is not None:
                lb = tt[9].get_actor_label()
                if not lb.startswith(('Camp', 'Pot', 'Fire', 'Std', 'PreviewSection')):
                    occ += 1
                    blk.setdefault(lb, []).append(round(fr_['t'], 1))
    print('ARC view blocked %d of %d samples:' % (occ, nf), {k: (v[0], v[-1], len(v)) for k, v in blk.items()})
    print('terrain actors', nt, 'ignored', ni, '| pot', [round(v, 1) for v in pot])
    print('frames', info['end'] + 1, '(%.1f s)' % (info['end'] / FPS), '| circle centre', [round(v) for v in info['C']],
          'zC', round(info['zC']), '| eye at pot', [round(v) for v in info['V']], round(info['zV']))
    print('run %.0f cm, door at %.0f cm, t_door %.2f, fade %.2f' % (info['run_len'], info['s_door'], info['t_door'], info['t_fade0']))
    print('LOW (t, clearance cm):', low[:20])
    print('HITS (actor: first t):', hits)
    return frames, info, hits


def _layer_inst(path, create=False):
    unreal = _u()
    lib = unreal.EditorAssetLibrary
    dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
    if create and not lib.does_asset_exist(path):
        lib.duplicate_asset('/Game/Polyana/DataLayers/DL_Palatka', path)
    asset = unreal.load_asset(path) if lib.does_asset_exist(path) else None
    for d in dls.get_all_data_layers():
        try:
            if d.get_editor_property('data_layer_asset') == asset:
                return dls, d
        except Exception:
            pass
    if asset is not None and create:
        prm = unreal.DataLayerCreationParameters()
        prm.set_editor_property('data_layer_asset', asset)
        d = dls.create_data_layer_instance(prm)
        d.set_editor_property('initial_runtime_state', unreal.DataLayerRuntimeState.UNLOADED)
        dls.set_data_layer_visibility(d, False)
        return dls, d
    return dls, None


def clear_well():
    """Сухостой WELL_SNAGS — в выключенный слой DL_Removed (из всех прочих слоёв убрать)."""
    dls, rem = _layer_inst(DL_REMOVED, create=True)
    acts = [a for a in _actors() if a.get_actor_label() in WELL_SNAGS]
    for d in dls.get_all_data_layers():
        if d != rem:
            dls.remove_actors_from_data_layer(acts, d)
    dls.add_actors_to_data_layer(acts, rem)
    print('removed to DL_Removed:', sorted(a.get_actor_label() for a in acts))
    # часть сухостоя живёт экземплярами в GF_WindTrees (gf_tree_wind) — убрать и их, с записью для возврата
    n = _remove_wind_instances([a.get_actor_location() for a in acts])
    return len(acts), n


WELL_BACKUP = 'C:/Polyana/Unreal/Polyana/Saved/Scripts/_well_snags_windtrees.json'


def _remove_wind_instances(locs, tol=30.0):
    """Убрать из GF_WindTrees экземпляры в точках locs. В 5.8 get_instance_transform(id) из Python возвращает None —
    позиции берутся из текста свойства instance_data; запись (меш + текст экземпляра) — в WELL_BACKUP."""
    import json, os, re
    unreal = _u()
    host = next((a for a in _actors() if a.get_actor_label() == 'GF_WindTrees'), None)
    if host is None:
        return 0
    saved = json.load(open(WELL_BACKUP)) if os.path.exists(WELL_BACKUP) else []
    removed = 0
    for c in host.get_components_by_class(unreal.InstancedSkinnedMeshComponent):
        data = c.get_editor_property('instance_data')
        ids = []
        for i, d in enumerate(data):
            txt = d.export_text()
            m = re.search(r'Translation=\(X=([-\d.]+),Y=([-\d.]+),Z=([-\d.]+)\)', txt)
            if not m:
                continue
            x, y = float(m.group(1)), float(m.group(2))
            if any(abs(x - q.x) < tol and abs(y - q.y) < tol for q in locs):
                ids.append(c.get_instance_id(i))
                saved.append(dict(mesh=c.get_editor_property('skinned_asset').get_path_name(), comp=c.get_name(),
                                  instance=txt))
        if ids:
            c.modify()
            c.remove_instances(ids)
            removed += len(ids)
    json.dump(saved, open(WELL_BACKUP, 'w'), indent=1)
    print('GF_WindTrees: removed', removed, 'instances (backup', WELL_BACKUP + ')')
    return removed


def build(frames=None, info=None):
    unreal = _u()
    lib = unreal.EditorAssetLibrary
    if frames is None:
        g, _, _ = _terrain_ground()
        frames, info = trajectory(g, _pot())
    end = info['end']
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in _actors():
        if a.get_actor_label() == CAM:
            eas.destroy_actor(a)
    f0 = frames[0]
    cam = eas.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(f0['x'], f0['y'], f0['z']),
                                     unreal.Rotator(roll=0, pitch=f0['pitch'], yaw=f0['yaw']))
    cam.set_actor_label(CAM); cam.set_folder_path('_Cine')
    cc = cam.get_cine_camera_component()
    cc.set_editor_property('current_focal_length', FOCAL)
    cc.set_editor_property('current_aperture', 4.0)
    wide = next((a for a in _actors() if a.get_actor_label() == 'Cine_GF_Wide'), None)
    if wide:                                        # экспозиция и цвет — как у общего плана на закате
        cc.set_editor_property('post_process_settings', wide.get_cine_camera_component().get_editor_property('post_process_settings'))
    pp = cc.get_editor_property('post_process_settings')
    pp.set_editor_property('override_motion_blur_amount', True); pp.set_editor_property('motion_blur_amount', 0.5)
    pp.set_editor_property('override_motion_blur_max', True); pp.set_editor_property('motion_blur_max', 8.0)
    # своя экспозиция камеры — иначе дорожка EXPOSURE не действует (у Cine_GF_Wide её нет)
    pp.set_editor_property('override_auto_exposure_bias', True); pp.set_editor_property('auto_exposure_bias', EXPOSURE[0][1])
    cc.set_editor_property('post_process_settings', pp)
    fs = cc.get_editor_property('focus_settings')
    fs.set_editor_property('focus_method', unreal.CameraFocusMethod.MANUAL)
    fs.set_editor_property('manual_focus_distance', 2000.0)
    cc.set_editor_property('focus_settings', fs)

    if lib.does_asset_exist(SEQ):
        lib.delete_asset(SEQ)
    seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(SEQ.split('/')[-1], SEQ.rsplit('/', 1)[0],
                                                                   unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(FPS, 1)); seq.set_playback_start(0); seq.set_playback_end(end)
    b = seq.add_possessable(cam)
    tr = b.add_track(unreal.MovieScene3DTransformTrack)
    sec = tr.add_section(); sec.set_range(0, end)
    ch = sec.get_all_channels()
    LIN = unreal.MovieSceneKeyInterpolation.LINEAR
    for fr in frames:
        fn = unreal.FrameNumber(fr['f'])
        for c, v in zip(ch[:6], (fr['x'], fr['y'], fr['z'], fr['roll'], fr['pitch'], fr['yaw'])):
            c.add_key(fn, v, interpolation=LIN)
    # фокус (дистанция) — дорожка свойства компонента; если не встанет — остаётся ручной 20 м, диафрагма 4
    focus_ok = False
    try:
        cb = seq.add_possessable(cc)
        ft = cb.add_track(unreal.MovieSceneFloatTrack)
        ft.set_property_name_and_path('ManualFocusDistance', 'FocusSettings.ManualFocusDistance')
        fsec = ft.add_section(); fsec.set_range(0, end)
        fch = fsec.get_all_channels()[0]
        for fr in frames[::3]:
            fch.add_key(unreal.FrameNumber(fr['f']), max(60.0, fr['focus']), interpolation=LIN)
        focus_ok = True
    except Exception as e:
        print('! focus track:', e)
    # экспозиция (EXPOSURE, секунды → кадры текущего FPS), кубическая с авто-касательными — как стояла руками 09.12
    exp_ok = False
    try:
        et = cb.add_track(unreal.MovieSceneFloatTrack)
        et.set_property_name_and_path('AutoExposureBias', 'PostProcessSettings.AutoExposureBias')
        esec = et.add_section(); esec.set_range(0, end)
        ech = esec.get_all_channels()[0]
        for t_, v_ in EXPOSURE:
            fn = end if t_ is None else min(end, int(round(t_ * FPS)))
            ech.add_key(unreal.FrameNumber(fn), v_, interpolation=unreal.MovieSceneKeyInterpolation.AUTO)
        exp_ok = True
    except Exception as e:
        print('! exposure track:', e)
    # затемнение: моргание и уход в черноту
    fade = seq.add_track(unreal.MovieSceneFadeTrack)
    fsec = fade.add_section(); fsec.set_range(0, end)
    fch = fsec.get_all_channels()[0]
    last = None
    for fr in frames:
        if last is None or abs(fr['fade'] - last) > 1e-4 or fr['f'] == end:
            fch.add_key(unreal.FrameNumber(fr['f']), fr['fade'], interpolation=LIN)
        last = fr['fade']
    mt = seq.add_track(unreal.MovieSceneMaterialParameterCollectionTrack)
    mt.set_editor_property('mpc', unreal.load_asset(MPC))
    ms = mt.add_section(); ms.set_range(0, end)
    for n, v in PLANT_WIND.items():
        ms.add_scalar_parameter_key(n, unreal.FrameNumber(0), v)
    cut = seq.add_track(unreal.MovieSceneCameraCutTrack)
    cs = cut.add_section(); cs.set_range(0, end); cs.set_camera_binding_id(seq.get_binding_id(b))
    lib.save_loaded_asset(seq, False)
    # птицы в начале ролика (gf_birds): актор Birds_Flock + дорожка в этой секвенции
    birds_ok = False
    try:
        import importlib, gf_birds
        importlib.reload(gf_birds)
        gf_birds.place()
        birds_ok = True
    except Exception as e:
        print('! birds:', e)
    print('LS_GF_Flight ok: %d frames (%.1f s), focus track %s, exposure %s, birds %s' % (end, end / FPS, focus_ok, exp_ok, birds_ok))
    return seq


def draft(start=None, end=None, w=960, h=540, out='C:/Polyana/Renders/Flight', spatial=1):
    """Черновик: temporal 2 и разогрев 150 — как будет в чистовом (ткань, огонь, котелок)."""
    import luzhok_render as R
    unreal = _u()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    return R.render(seq=SEQ, out_dir=out, w=w, h=h, start=start, end=end, temporal=2, spatial=spatial, warmup=150,
                    mp4=True, png=False, crf=20, level=LEVEL)


def collect(name='GF_Flight_draft.mp4', out='C:/Polyana/Renders/Flight'):
    """Скопировать готовый MP4 в подключённую папку C:/Polyana/Export/_video."""
    import glob, os, shutil
    vids = sorted(glob.glob(os.path.join(out, '*.mp4')), key=os.path.getmtime)
    if not vids:
        return None
    dst = os.path.join('C:/Polyana/Export/_video', name)
    shutil.copy2(vids[-1], dst)
    return dst


FINAL_CVARS = {
    'r.MotionBlurQuality': 4, 'r.DepthOfFieldQuality': 4,
    'r.Lumen.Reflections.DownsampleFactor': 1, 'r.Lumen.ScreenProbeGather.DownsampleFactor': 8,
    'r.Shadow.Virtual.SMRT.RayCountDirectional': 16, 'r.Shadow.Virtual.SMRT.SamplesPerRayDirectional': 8,
    'r.ViewDistanceScale': 3, 'foliage.LODDistanceScale': 3, 'r.Nanite.MaxPixelsPerEdge': 0.5,
    # 09.12.2026: отражения Lumen считать светом в точке попадания луча (Hit Lighting for Reflections),
    # а не из кэша поверхностей - чище вода болота и мокрое. Только в чистовом; в редакторе остаётся 0.
    'r.Lumen.HardwareRayTracing.LightingMode': 1,
}


def final(fps=30, spatial=8, w=1920, h=1080, out='C:/Polyana/Renders/Flight_Final', png=True, crf=12):
    """Чистовой рендер: 1080p, кинокачество (Cinematic, текстуры целиком, LOD0, без HLOD), spatial 8, temporal 2
    (ткань и физика), разогрев 150. fps=60 — секвенция пересобирается с ключом на каждый 1/60 с.
    Перед запуском: закат (gf_fire_shot.light('sunset')) и порывы (luzhok_gust.start()). ~2 ч при 30 к/с, ~4 ч при 60."""
    global FPS
    unreal = _u()
    if fps != FPS:
        FPS = fps
        build()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    q = sub.get_queue(); q.delete_all_jobs()
    job = q.allocate_new_job(unreal.MoviePipelineExecutorJob)
    job.sequence = unreal.SoftObjectPath(SEQ + '.' + SEQ.split('/')[-1])
    job.map = unreal.SoftObjectPath(LEVEL + '.' + LEVEL.split('/')[-1])
    job.job_name = 'GF_Flight_Final'
    cfg = job.get_configuration()
    o = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    o.output_directory = unreal.DirectoryPath(out)
    o.output_resolution = unreal.IntPoint(w, h)
    o.file_name_format = '{sequence_name}.{frame_number}'
    o.override_existing_output = True
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
    aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    aa.spatial_sample_count = spatial; aa.temporal_sample_count = 2
    aa.override_anti_aliasing = True; aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_TSR
    aa.engine_warm_up_count = 150; aa.render_warm_up_frames = True; aa.use_camera_cut_for_warm_up = False
    if png:
        cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    m4 = cfg.find_or_add_setting_by_class(unreal.MoviePipelineMP4EncoderOutput)
    m4.set_editor_property('constant_rate_factor', crf)
    notes = []
    try:
        go = cfg.find_or_add_setting_by_class(unreal.MoviePipelineGameOverrideSetting)
        for k, v in (('cinematic_quality_settings', True), ('use_lod_zero', True), ('disable_hlods', True),
                     ('flush_grass_streaming', True), ('texture_streaming', unreal.MoviePipelineTextureStreamingMethod.FULLY_LOAD)):
            try:
                go.set_editor_property(k, v)
            except Exception as e:
                notes.append('! %s: %s' % (k, e))
    except Exception as e:
        notes.append('! game override: %s' % e)
    try:
        cv = cfg.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
        for k, v in FINAL_CVARS.items():
            cv.add_or_update_console_variable(k, float(v))
    except Exception as e:
        notes.append('! cvars: %s' % e)
    r = sub.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
    print('final started', fps, 'fps', spatial, 'spatial', notes)
    return r
