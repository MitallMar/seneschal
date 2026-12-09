# gen_far_ridge.py — хребет на юго-востоке выше (09.12.2026): отдельный меш поверх дальней земли.
# Прежние гряды gen_far_ground (120/190/260 м на 13–21 км) видны с 110 м под углом 0,1–0,4° — 2–6 пикселей,
# в дымке не читаются. Здесь к ним добавлено 150/260/380 м, с седловиной на азимуте горы (140°), чтобы гора
# оставалась в просвете. Меш = высота земли + добавка − 20 м: где добавки мало, он уходит под землю.
# Выход: far_ridge.obj (см, координаты генератора; актору в Unreal — масштаб Y −1, как у горы и земли).
# Запуск: python3 gen_far_ridge.py <папка_выхода>
import json, math, os, sys
import numpy as np

sys.argv = sys.argv[:2]
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
import gen_far_ground as G

X0, X1, Y0, Y1, STEP = -27000.0, -8000.0, -8000.0, 40000.0, 100.0
SADDLE_AZ, SADDLE_W, SADDLE_D = 141.0, 10.0, 0.55
RANGES = ((-13000.0, 150.0, 1800.0), (-16500.0, 260.0, 2200.0), (-20500.0, 380.0, 2600.0))
SINK = 20.0


def extra(x, y):
    az = np.degrees(np.arctan2(y, x)) % 360
    east = G.smooth(-6000.0, 6000.0, y) * (1 - G.smooth(30000.0, 38000.0, y))
    e = 0.0
    rn = 1 - np.abs(G.fbm(x, y, 2600.0, 5, 4, gain=0.55))      # тот же шум гребней, что у земли
    for xc, hgt, wid in RANGES:
        prof = np.exp(-((x - xc - 600.0 * np.sin(y / 4100.0)) / wid) ** 2)
        e = e + hgt * prof * (0.65 + 0.35 * rn)
    sad = 1 - SADDLE_D * np.exp(-((az - SADDLE_AZ) / SADDLE_W) ** 2)
    return e * east * sad


def main():
    xs = np.arange(X0, X1 + 1, STEP); ys = np.arange(Y0, Y1 + 1, STEP)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    ex = extra(X, Y)
    # мелкий рельеф склонов — чтобы силуэт не был гладким
    ex = ex * (1 + 0.12 * G.fbm(X, Y, 700.0, 3, 31))
    H = G.height(X, Y) + ex - SINK
    Z = H + G.curvature(X, Y)
    nx, ny = X.shape
    V3 = np.stack([X * 100, Y * 100, Z * 100], -1).reshape(-1, 3)
    UV = np.stack([(X - X0) / (X1 - X0), (Y - Y0) / (Y1 - Y0)], -1).reshape(-1, 2)
    idx = np.arange(nx * ny).reshape(nx, ny)
    a, b, c, d = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel()
    # только ячейки, где меш выше земли хоть в одной вершине (остальное под землёй — не нужно)
    up = (ex - SINK > 0).ravel()
    keep = up[a] | up[b] | up[c] | up[d]
    F = np.concatenate([np.stack([a, c, b], -1)[keep], np.stack([b, c, d], -1)[keep]])
    used = np.unique(F)
    remap = -np.ones(nx * ny, np.int64); remap[used] = np.arange(len(used))
    os.makedirs(OUT, exist_ok=True)
    G.write_obj(os.path.join(OUT, 'far_ridge.obj'), V3[used], UV[used], remap[F], 'M_Far_Ridge')
    top = np.unravel_index(np.argmax(ex), ex.shape)
    meta = dict(cells=int(keep.sum()), tris=int(len(F)), verts=int(len(used)), extra_max_m=float(ex.max()),
                top_xy_m=[float(X[top]), float(Y[top])], top_h_m=float(H[top]))
    json.dump(meta, open(os.path.join(OUT, 'far_ridge_meta.json'), 'w'), indent=1)
    print(meta)


if __name__ == '__main__':
    main()
