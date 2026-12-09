# gen_far_forest.py — лес-ковёр на дальней земле (этап 3): расстановка деревьев до ~3 км вокруг участка.
# Земля — по вершинам того же меша, что gen_far_ground.py (линейная интерполяция). Пойма и вода — по той же маске.
# Выход: far_forest.json {меш: [[x, y, z, yaw, scale], ...]} в см, координаты Unreal (= координатам генератора:
# актор Far_Ground стоит с масштабом Y −1, потому что импорт OBJ зеркалит Y).
# Запуск: python3 gen_far_forest.py <папка_выхода> [ring4]
#   ring4 — дальнее кольцо 3–6 км (шаг 13 → 24 м, к 6 км сходит на нет) → far_forest4.json
import json, math, os, sys
import numpy as np

RING4 = len(sys.argv) > 2 and sys.argv[2] == 'ring4'
sys.argv = sys.argv[:2]
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
import gen_far_ground as G

R_MAX = 3000.0          # м — дальше лес даёт материал земли
INNER = 68.0            # м — участок (существующий лес до ±66 м)
S0, S1 = 6.0, 11.0      # шаг у участка и к R_MAX
SEED = 11
R_MIN = 0.0
TAPER = None            # (от, до) м — плотность сходит на нет
NAME = 'far_forest.json'
if RING4:
    R_MIN, R_MAX, S0, S1, SEED, TAPER, NAME = 3000.0, 6000.0, 13.0, 24.0, 12, (4500.0, 6000.0), 'far_forest4.json'
# (меш, доля, масштаб от, до)
MIX = [('Spruce_A', 0.27, 0.95, 1.30), ('Spruce_B', 0.23, 1.00, 1.35), ('Spruce_C', 0.07, 0.9, 1.2),
       ('Pine_B', 0.17, 0.95, 1.25), ('Pine_A', 0.14, 0.95, 1.20), ('Pine_C', 0.04, 0.9, 1.2),
       ('Pine_D', 0.03, 0.9, 1.2), ('GIANT', 0.05, 1.55, 1.85)]          # исполины — Pine_B крупно


def main():
    rng = np.random.default_rng(SEED)
    X, Y, Z, H, d = G.build()
    keep = (np.hypot(X, Y) < R_MAX + 600) & (np.hypot(X, Y) > R_MIN - 600)
    from scipy.interpolate import LinearNDInterpolator
    interp = LinearNDInterpolator(np.stack([X[keep], Y[keep]], -1), Z[keep])
    # кандидаты: сетка с шагом S0 и случайным сдвигом; оставить с вероятностью (S0/s(r))²
    g = np.arange(-R_MAX, R_MAX + S0, S0)
    PX, PY = np.meshgrid(g, g, indexing='ij')
    PX = PX.ravel() + rng.uniform(-0.45, 0.45, PX.size) * S0
    PY = PY.ravel() + rng.uniform(-0.45, 0.45, PY.size) * S0
    r = np.hypot(PX, PY)
    cheb = np.maximum(np.abs(PX), np.abs(PY))
    m = (r < R_MAX) & (r >= R_MIN) & (cheb > INNER)
    PX, PY, r = PX[m], PY[m], r[m]
    s = S0 + (S1 - S0) * G.smooth(max(500.0, R_MIN), R_MAX, r)
    p = (S0 / s) ** 2
    if TAPER:
        p = p * (1 - G.smooth(TAPER[0], TAPER[1], r))
    # пойма и вода: деревьев нет (край поймы — редко)
    a = np.abs(G.river_dist(PX, PY)); hw = G.river_w(PY) / 2
    fp = hw + 110.0 + 60.0 * np.sin(2 * np.pi * PY / 3300.0)
    p = p * G.smooth(fp - 20.0, fp + 60.0, a)
    # у участка — плавно гуще к краю существующего леса (шов не читается): без изменений; немного «полян»
    glade = G.fbm(PX, PY, 260.0, 3, 9)
    p = p * np.clip(1.4 - np.maximum(0, -glade) * 3.0, 0, 1)
    m = rng.uniform(0, 1, p.size) < p
    PX, PY, r = PX[m], PY[m], r[m]
    PZ = interp(PX, PY)
    ok = np.isfinite(PZ)
    PX, PY, PZ, r = PX[ok], PY[ok], PZ[ok], r[ok]
    n = PX.size
    # породы: ели больше в низинах (ближе к пойме), сосны — на возвышениях
    names = [k for k, *_ in MIX]
    w = np.array([f for _, f, _, _ in MIX])
    hrel = np.clip(G.height(PX, PY) / 20.0, -1, 1)
    probs = np.tile(w, (n, 1))
    for i, k in enumerate(names):
        if k.startswith('Spruce'):
            probs[:, i] *= 1 - 0.35 * hrel
        else:
            probs[:, i] *= 1 + 0.35 * hrel
    probs /= probs.sum(1, keepdims=True)
    cum = probs.cumsum(1)
    u = rng.uniform(0, 1, n)[:, None]
    kind = (u > cum).sum(1)
    out = {}
    for i, (k, f, s0, s1) in enumerate(MIX):
        sel = kind == i
        mesh = 'Pine_B' if k == 'GIANT' else k
        sc = rng.uniform(s0, s1, sel.sum())
        yaw = rng.uniform(0, 360, sel.sum())
        z = PZ[sel] - 0.4 - 0.1 * sc                  # чуть в землю
        arr = np.stack([PX[sel] * 100, PY[sel] * 100, z * 100, yaw, sc], -1)
        out.setdefault(mesh, []).extend(np.round(arr, 2).tolist())
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, NAME), 'w'))
    print({k: len(v) for k, v in out.items()}, 'total', sum(len(v) for v in out.values()))


if __name__ == '__main__':
    main()
