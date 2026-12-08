# gf_bog_banks.py - kamernoe boloto (08.12.2026): podnyat' zemlyu iz vody za Y 30 m i za X +-22 m,
# chtoby boloto bylo ~44 x 18 m i so vsekh storon stoyal les (pros'ba pol'zovatelya: "dal'niy bereg metrakh
# v 20 maks", "sozdaem bol'shuyu kamernost' dlya lokatsii").
# Vykhod:
#   T_GF_BogBanks.png  - 16-bit, pribavka vysoty dlya TexturePatchModifier (HeightChannel, ADDITIVE,
#                        1.0 = 200 sm, nol' = 0); pikseli kak u masok: stolbets = X, stroka = Y, po vozrastaniyu.
#   T_GF_BogBanks.json - tsentr i razmer patcha, statistika.
#   gf_bank_trees.json - derev'ya berega dlya gf_props_place.py (m, osi plana; z = osnovanie):
#                        na novoy zemle vnutri uchastka i na nizkoy podlozhke za kraem uchastka (|x|,y > 40 m).
# Rel'ef ne trogaem tam, gde on uzhe vyshe zadannogo (tol'ko podsypka).
import sys, os, json, math
import numpy as np
sys.path.insert(0, 'C:/Polyana/Blender/scripts')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import great_forest_plan as P
import gf_camp_smooth as CS

OUT = 'C:/Polyana/Export/Terrain'
W = P.WATER_Z                 # uroven' vody, m
FAR_Y = 30.0                  # dal'niy bereg
SIDE_X = 22.0                 # bokovye berega
X0, X1, Y0, Y1 = -40.0, 40.0, 4.0, 40.0      # patch (m)
PX = 0.05
SCALE_CM = 200.0
PLOT = 40.0                   # kray uchastka
PLATFORM_Z = W + 0.6          # verkh podlozhki za kraem uchastka (sm. gf_far_shore.py)
LIB = '/Game/Megaplant_Library/'
PINE = LIB + 'Tree_Baltic_Pine/Tree_Baltic_Pine_01/Tree_Baltic_Pine_01_'
SPR = LIB + 'Tree_Norway_Spruce/Tree_Norway_Spruce_01/Tree_Norway_Spruce_01_'
ALDER = LIB + 'Tree_Black_Alder/Tree_Black_Alder_01/Tree_Black_Alder_01_'
WILLOW = LIB + 'Tree_Goat_Willow/Tree_Goat_Willow_01/Tree_Goat_Willow_01_'
BIRCH = LIB + 'Tree_Silver_Birch/Tree_Silver_Birch_01/Tree_Silver_Birch_01_'
DEAD = LIB + 'Tree_Dead_Pine/Tree_Dead_Pine_01/Tree_Dead_Pine_'


_G = None


def ground(x, y):
    """vysota zemli v tochke (m) - setka postroyki odin raz, dal'she bilineyno (kak CS.ground_on)"""
    global _G
    if _G is None:
        xs, ys = P.grid(0.06, 0.25)
        GX, GY = np.meshgrid(xs, ys)
        _G = (xs, ys, P.heights(GX, GY, P.make_trees()))
    xs, ys, G = _G
    fi = float(np.interp(x, xs, np.arange(len(xs)))); fj = float(np.interp(y, ys, np.arange(len(ys))))
    i0 = min(int(fi), len(xs) - 2); j0 = min(int(fj), len(ys) - 2); u = fi - i0; v = fj - j0
    return float(G[j0, i0] * (1 - u) * (1 - v) + G[j0, i0 + 1] * u * (1 - v) + G[j0 + 1, i0] * (1 - u) * v + G[j0 + 1, i0 + 1] * u * v)


def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def edge(X, Y):
    """e > 0 - bereg (m ot kromki vglub'), e < 0 - voda. Kromka nerovnaya: myski i zalivy do +-2.5 m."""
    n1 = P.vnoise(X, X * 0 + 3.0, 7.0, 2.2, 501) + P.vnoise(X, X * 0 + 3.0, 2.5, 0.8, 502)
    n2 = P.vnoise(Y, Y * 0 + 5.0, 7.0, 2.2, 503) + P.vnoise(Y, Y * 0 + 5.0, 2.5, 0.8, 504)
    n3 = P.vnoise(Y, Y * 0 + 9.0, 7.0, 2.2, 505) + P.vnoise(Y, Y * 0 + 9.0, 2.5, 0.8, 506)
    ex = np.where(X >= 0, X - (SIDE_X + n2), -X - (SIDE_X + n3))
    return np.maximum(Y - (FAR_Y + n1), ex)


def target(X, Y, e=None):
    """zadannaya vysota berega: melkovod'e -> kromka chut' vyshe vody -> vglub' podnimaetsya"""
    if e is None:
        e = edge(X, Y)
    z = W - 0.40 + 0.52 * smooth((e + 2.5) / 3.0)          # -2.5 m: dno melkovod'ya, +0.5 m: kromka W+0.12
    z += 0.35 * smooth((e - 0.5) / 6.0) + 0.25 * smooth((e - 6.5) / 8.0)   # vglub' do W+0.72
    z += (P.vnoise(X, Y, 1.4, 0.07, 511) + P.vnoise(X, Y, 0.45, 0.02, 512)) * smooth((e + 0.5) / 1.5)  # kochki
    return z


def compute():
    nx = int(round((X1 - X0) / PX)); ny = int(round((Y1 - Y0) / PX))
    X, Y = np.meshgrid(X0 + (np.arange(nx) + 0.5) * PX, Y0 + (np.arange(ny) + 0.5) * PX)
    Z = CS.ground_on(X, Y)
    e = edge(X, Y)
    T = target(X, Y, e)
    soft = 0.02
    delta = soft * np.log1p(np.exp(np.clip((T - Z) / soft, -50, 50)))
    delta[e < -3.0] = 0.0
    delta *= smooth((Y - Y0 - 0.3) / 2.0)                    # k nizhnemu krayu patcha - na net
    delta[delta < 0.002] = 0.0
    return X, Y, Z, e, delta


def trees(seed=3001):
    rng = np.random.default_rng(seed)
    plan_trees = [(t['x'], t['y']) for t in P.make_trees()] if hasattr(P, 'make_trees') else []
    pts = list(plan_trees)
    items = []
    def free(x, y, d):
        return all((x - px) ** 2 + (y - py) ** 2 >= d * d for px, py in pts)
    # kandidaty: vnutri uchastka - po novoy zemle, za kraem - kol'tso do 58 m
    tries = 0
    while tries < 120000:
        tries += 1
        x = rng.uniform(-58, 58); y = rng.uniform(Y0, 58)
        inside = abs(x) < PLOT - 0.3 and y < PLOT - 0.3
        if inside:
            e = float(edge(np.array([x]), np.array([y]))[0])
            if e < 0.6:
                continue
            d = 2.6 if e < 4 else 3.4
        else:
            e = 99.0
            d = 4.5
        if y < 10 and abs(x) < 30:
            continue                                             # u stoyanki i spuska - svoy les
        if not free(x, y, d):
            continue
        r = rng.random()
        if e < 4:
            if r < 0.4: m, s, tilt = ALDER + rng.choice(list('ABC')), rng.uniform(0.9, 1.2), 3.0
            elif r < 0.7: m, s, tilt = WILLOW + 'A', rng.uniform(1.0, 1.3), 4.0
            elif r < 0.9: m, s, tilt = SPR + rng.choice(list('CD')), rng.uniform(0.9, 1.25), 2.0
            else: m, s, tilt = DEAD + rng.choice(list('ABC')), rng.uniform(0.8, 1.1), 5.0
        elif inside:
            if r < 0.5: m, s, tilt = SPR + rng.choice(list('BC')), rng.uniform(0.9, 1.15), 1.5
            elif r < 0.75: m, s, tilt = PINE + rng.choice(list('AB')), rng.uniform(1.0, 1.35), 2.0
            elif r < 0.9: m, s, tilt = BIRCH + rng.choice(list('AB')), rng.uniform(1.0, 1.25), 2.0
            else: m, s, tilt = SPR + 'D', rng.uniform(1.0, 1.4), 2.0
        else:                                                   # za kraem: tyomnaya stena eli + podrost
            if r < 0.6: m, s, tilt = SPR + rng.choice(list('AB')), rng.uniform(0.95, 1.2), 1.5
            elif r < 0.8: m, s, tilt = SPR + 'D', rng.uniform(1.1, 1.5), 2.0
            else: m, s, tilt = PINE + rng.choice(list('AB')), rng.uniform(1.1, 1.4), 2.0
        if inside:
            zg = max(float(target(np.array([x]), np.array([y]))[0]), ground(x, y))
        else:
            zg = PLATFORM_Z
        tdir = rng.uniform(0, 2 * math.pi); t = rng.uniform(0, tilt)
        items.append(dict(kind='bank' if inside else 'outer', mesh=m, x=round(x, 2), y=round(y, 2), z=round(zg - 0.1 * s, 3),
                          yaw=float(rng.uniform(0, 360)), pitch=float(t * math.cos(tdir)), roll=float(t * math.sin(tdir)),
                          s=[float(s)] * 3, e=round(e, 2)))
        pts.append((x, y))
    return items


def write_png16(path, a):
    CS.write_png16(path, a)


def run(out=OUT):
    X, Y, Z, e, delta = compute()
    write_png16(out + '/T_GF_BogBanks.png', delta * 100.0 / SCALE_CM)
    info = dict(cx=(X0 + X1) / 2, cy=(Y0 + Y1) / 2, size_x_m=X1 - X0, size_y_m=Y1 - Y0, px_m=PX, scale_cm=SCALE_CM,
                max_cm=float(delta.max() * 100), raised_m2=float((delta > 0.01).sum() * PX * PX),
                land_m2=float(((Z + delta) > W + 0.02).sum() * PX * PX))
    json.dump(info, open(out + '/T_GF_BogBanks.json', 'w'), indent=1)
    it = trees()
    json.dump(dict(note='m, plan axes; z = osnovanie; s = masshtab XYZ', items=it), open(out + '/gf_bank_trees.json', 'w', encoding='utf-8'), indent=0)
    info['trees'] = len(it); info['trees_bank'] = sum(1 for o in it if o['kind'] == 'bank')
    return info
