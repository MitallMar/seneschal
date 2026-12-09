# gen_far_mountain.py — далёкая снежная гора (этап 4): массив ~30×30 км, вершина ~3,8 км, в 70 км к юго-востоку
# (азимут 140°). Ridged fBm + главный пик + плечи. Кривизна Земли учтена (опускание ~385 м на 70 км).
# Выход: far_mountain.obj (см, координаты генератора; в Unreal актору — масштаб Y −1, как у Far_Ground).
# Запуск: python3 gen_far_mountain.py <папка_выхода>
import json, math, os, sys
import numpy as np

sys.argv = sys.argv[:2]
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
import gen_far_ground as G

DIST, AZ = 70000.0, 140.0               # м, градусы от севера (+X) к востоку (+Y)
SIZE, N = 32000.0, 427                  # м, точек по стороне (шаг ~75 м)
PEAK = 3000.0


def main():
    cx, cy = DIST * math.cos(math.radians(AZ)), DIST * math.sin(math.radians(AZ))
    g = np.linspace(-SIZE / 2, SIZE / 2, N)
    U, V = np.meshgrid(g, g, indexing='ij')          # локальные (u — к северу, v — к востоку)
    X, Y = cx + U, cy + V
    r = np.hypot(U, V)
    # главный пик чуть в стороне, плечи; ridged-шум даёт гребни и кулуары
    peak = PEAK * np.exp(-(np.hypot(U - 800, V + 1200) / 6500.0) ** 1.5)
    sh1 = 2600.0 * np.exp(-(np.hypot(U + 4500, V - 5200) / 4200.0) ** 1.6)
    sh2 = 2200.0 * np.exp(-(np.hypot(U - 5200, V + 7500) / 3800.0) ** 1.6)
    base = np.maximum(peak, np.maximum(sh1, sh2)) + 0.25 * (peak + sh1 + sh2)
    ridged = 1 - np.abs(G.fbm(X, Y, 5200.0, 6, 21, gain=0.55))
    ridged = ridged ** 2
    h = base * (0.55 + 0.6 * ridged) + 120.0 * G.fbm(X, Y, 900.0, 4, 22)
    edge = 1 - G.smooth(SIZE * 0.34, SIZE * 0.5, np.maximum(np.abs(U), np.abs(V)))
    h = h * edge - 40.0                               # края уходят под землю
    Z = h + G.curvature(X, Y)
    V3 = np.stack([X * 100, Y * 100, Z * 100], -1).reshape(-1, 3)
    UV = np.stack([U / SIZE + 0.5, V / SIZE + 0.5], -1).reshape(-1, 2)
    idx = np.arange(N * N).reshape(N, N)
    F = []
    for i in range(N - 1):
        for j in range(N - 1):
            a, b, c, d = idx[i, j], idx[i, j + 1], idx[i + 1, j], idx[i + 1, j + 1]
            F.append((a, c, b)); F.append((b, c, d))
    os.makedirs(OUT, exist_ok=True)
    G.write_obj(os.path.join(OUT, 'far_mountain.obj'), V3, UV, F, 'M_Far_Mountain')
    top = np.unravel_index(np.argmax(h), h.shape)
    meta = dict(centre_m=[cx, cy], peak_m=float(h.max()), peak_xy_m=[float(X[top]), float(Y[top])],
                tris=len(F), elev_deg=math.degrees(math.atan((h.max() + G.curvature(X[top], Y[top]) - 70) /
                                                           math.hypot(X[top], Y[top]))))
    json.dump(meta, open(os.path.join(OUT, 'far_mountain_meta.json'), 'w'), indent=1)
    print(meta)


if __name__ == '__main__':
    main()
