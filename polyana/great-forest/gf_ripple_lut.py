# gf_ripple_lut.py — таблица ряби от точечного всплеска для воды болота (08.12.2026).
#
# Круг на воде радиально симметричен, поэтому хранится не флипбук кадров, а таблица
# «наклон поверхности dh/dr по радиусу (столбцы) и времени (строки)».
# Материал воды считает расстояние до источника и время с его начала, берёт наклон
# из таблицы и строит нормаль: n = normalize(-s*dx/r, -s*dy/r, 1).
#
# Физика: линейные капиллярно-гравитационные волны на глубокой воде,
#   ω² = g·k + (γ/ρ)·k³, вязкое затухание амплитуды exp(-2·ν·k²·t),
# начальное возмущение — гауссова ямка ширины sigma (преобразование Ханкеля).
#   h(r,t)   =  ∫ H0(k)·J0(kr)·cos(ωt)·k dk,   H0(k) = σ²·exp(-k²σ²/2)
#   dh/dr    = -∫ H0(k)·J1(kr)·cos(ωt)·k² dk
# Единицы — см, с.
#
# Наборы (по 256 строк времени, у каждого резкий и гладкий вариант — см. build()):
#   малый всплеск (мошка упала, рыба «чмокнула», пузырь): sigma 0.5 см
#   крупный (рыба плеснула): sigma 1.6 см
# Выход: T_GF_RippleLUT.png — 16 бит, серый, 1024 × 1024.
#   значение = 0.5 + 0.5 * clamp(slope / SLOPE_RANGE, -1, 1)
# Импорт в Unreal: sRGB выкл., сжатие TC_GRAYSCALE (G16), БЕЗ мипов, Clamp по обеим осям.
import json
import os
import sys

import numpy as np
from scipy.special import j1

G = 981.0          # см/с²
GAMMA = 72.8       # γ/ρ, см³/с²
NU = 0.010         # кинематическая вязкость, см²/с
W, H_HALF = 1024, 256
SLOPE_RANGE = 0.6  # наклон, который кодируется в ±1

SETS = [
    # имя,    sigma см, радиус таблицы см, длительность с, пиковый наклон после старта
    ('small', 0.5, 80.0, 3.0, 0.22),
    ('large', 1.6, 160.0, 5.0, 0.16),
]


def ripple_slope(sigma, rmax, tmax):
    r = (np.arange(W) + 0.5) / W * rmax
    t = (np.arange(H_HALF) + 0.5) / H_HALF * tmax
    kmax = 7.0 / sigma
    nk = 6000
    k = (np.arange(nk) + 0.5) / nk * kmax
    dk = kmax / nk
    om = np.sqrt(G * k + GAMMA * k ** 3)
    h0 = sigma ** 2 * np.exp(-0.5 * (k * sigma) ** 2)
    jr = j1(np.outer(k, r))                       # nk × W
    rows = []
    for tt in t:
        amp = h0 * np.cos(om * tt) * np.exp(-2.0 * NU * k ** 2 * tt) * k ** 2 * dk
        rows.append(-(amp @ jr))
    s = np.array(rows)                            # H_HALF × W
    return r, t, s


def shape(s, r, t, rmax, tmax, peak):
    # нормировка: пиковый наклон после первых 0.15 с — заданный
    late = t > 0.15
    m = np.abs(s[late]).max()
    s = s / m * peak
    # мягкое ограничение в самом начале (ямка в центре очень крутая)
    s = np.tanh(s / peak) * peak
    # затухание к краю таблицы и к концу — чтобы обрыв не читался
    fr = np.clip((rmax - r) / (0.25 * rmax), 0, 1) ** 2
    ft = np.clip((tmax - t) / (0.3 * tmax), 0, 1) ** 2
    # рождение: первые 0.05 с наклон растёт от нуля (нет «щелчка» на первом кадре)
    fb = np.clip(t / 0.05, 0, 1)
    return s * fr[None, :] * (ft * fb)[:, None]


SMOOTH_CM = 1.2   # размытие по радиусу для «гладкого» варианта (дальние планы, без капиллярных колец)


def build(out_dir):
    # 08.12: мипы таблицы размывают и время (строки) — на расстоянии кольца исчезали.
    # Теперь без мипов: на каждый набор две четверти — резкая и гладкая (размыта только по радиусу);
    # материал смешивает их по размеру пикселя.
    # Строки: 0..255 малый резкий, 256..511 малый гладкий, 512..767 крупный резкий, 768..1023 крупный гладкий.
    import cv2
    from scipy.ndimage import gaussian_filter1d
    halves, meta = [], {}
    for name, sigma, rmax, tmax, peak in SETS:
        r, t, s = ripple_slope(sigma, rmax, tmax)
        s = shape(s, r, t, rmax, tmax, peak)
        halves.append(s)
        halves.append(gaussian_filter1d(s, SMOOTH_CM / (rmax / W), axis=1, mode='nearest'))
        # для проверки: где передний фронт в разные моменты
        front = {}
        for ts in (0.5, 1.0, 2.0, tmax * 0.8):
            i = min(int(ts / tmax * H_HALF), H_HALF - 1)
            row = np.abs(s[i])
            nz = np.where(row > 0.05 * max(row.max(), 1e-9))[0]
            front[f'{ts:.1f}s'] = round(float(r[nz.max()]), 1) if len(nz) else 0.0
        meta[name] = dict(sigma=sigma, rmax=rmax, tmax=tmax, peak=peak, front_cm=front)
    lut = np.vstack(halves)
    enc = np.clip(0.5 + 0.5 * lut / SLOPE_RANGE, 0, 1)
    img = np.round(enc * 65535).astype(np.uint16)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, 'T_GF_RippleLUT.png')
    cv2.imwrite(path, img)
    meta['slope_range'] = SLOPE_RANGE
    meta['smooth_cm'] = SMOOTH_CM
    meta['size'] = [W, 4 * H_HALF]
    with open(os.path.join(out_dir, 'T_GF_RippleLUT.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    return path, lut, meta


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    p, lut, meta = build(out)
    print(p)
    print(json.dumps(meta, ensure_ascii=False, indent=1))
