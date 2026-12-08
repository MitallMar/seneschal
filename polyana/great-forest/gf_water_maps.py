# gf_water_maps.py - karty vody bolota (08.12.2026): T_GF_Duckweed.png (gde ryaska), T_Duckweed_BC.png (tekstura ryaski).
import sys, os, json, math, struct, zlib
import numpy as np
sys.path.insert(0, 'C:/Polyana/Blender/scripts')
import great_forest_plan as P
OUT = 'C:/Polyana/Export/Terrain'
N = 1024                      # karta ryaski 80x80 m, ~7.8 sm/piks; stolbets = X, stroka = Y

def sm(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def write_png(path, a):
    a = np.ascontiguousarray(a)
    h, w = a.shape[:2]; c = 1 if a.ndim == 2 else a.shape[2]
    ct = {1: 0, 3: 2, 4: 6}[c]
    raw = b''.join(b'\x00' + a[i].tobytes() for i in range(h))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, ct, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b'')
    open(path, 'wb').write(png)

def duckweed_mask():
    s = (np.arange(N) + 0.5) / N * 2 * P.EXTENT - P.EXTENT
    X, Y = np.meshgrid(s, s)
    plan = json.load(open(OUT + '/great_forest_plan.json', encoding='utf-8'))
    Z = P.heights(X, Y, plan['trees'])          # ravnomernaya setka ot -40 m, kak u masok
    W = P.WATER_Z
    depth = W - Z
    sy = P.shore_y(X)
    d_shore = Y - sy                                     # >0 - v vode
    nz = lambda cell, k: P.vnoise(X, Y, cell, 1.0, 9000 + k)
    water = sm(depth / 0.02)
    near = sm((9.0 - d_shore) / 5.0)                     # u berega gushche, dal'she - ostrovami
    shallow = sm((0.45 - depth) / 0.25)
    patch = sm((nz(4.0, 1) + 0.35 * nz(1.3, 2) + 0.15) / 0.35)
    islands = sm((nz(6.0, 3) + 0.3 * nz(2.0, 4) - 0.25) / 0.3)
    dw = np.maximum(patch * near * (0.6 + 0.4 * shallow), 0.7 * islands * shallow)
    dw *= water * sm((d_shore + 0.2) / 0.6)              # ne na sushe
    b = P.BOULDER                                        # chistaya voda pered kamnem lyagushki
    dw *= sm((np.hypot(X - b['x'], Y - b['y']) - 2.4) / 1.2)
    a = P.ACCESS                                         # i u spuska
    xm = (a['x0'] + a['x1']) / 2
    dw *= 1 - 0.8 * sm(1 - (np.abs(X - xm) - 2.5) / 1.5) * sm(1 - (Y - a['y_water'] - 2.0) / 2.0)
    return np.clip(dw, 0, 1)

def duckweed_texture(n=1024, tile_cm=45.0, seed=5):
    rng = np.random.default_rng(seed)
    px_mm = tile_cm * 10.0 / n
    rgb = np.zeros((n, n, 3), np.float32); al = np.zeros((n, n), np.float32)
    yy, xx = np.mgrid[0:n, 0:n]
    groups = int(n * n * 0.0095)   # ~70 % pokrytiya
    for _ in range(groups):
        cx, cy = rng.uniform(0, n, 2)
        k = int(rng.integers(1, 5))
        base_ang = rng.uniform(0, math.pi)
        for j in range(k):
            ang = base_ang + j * rng.uniform(1.2, 2.2)
            r_mm = rng.uniform(1.4, 2.6); e = rng.uniform(0.65, 0.85)
            off = r_mm * 1.1 / px_mm * (j > 0)
            fx, fy = cx + off * math.cos(ang), cy + off * math.sin(ang)
            r = r_mm / px_mm
            x0, x1 = int(fx - r - 2), int(fx + r + 3); y0, y1 = int(fy - r - 2), int(fy + r + 3)
            xs = (np.arange(x0, x1) % n); ys = (np.arange(y0, y1) % n)
            gx, gy = np.meshgrid(np.arange(x0, x1) - fx, np.arange(y0, y1) - fy)
            ca, sa = math.cos(ang), math.sin(ang)
            u = (gx * ca + gy * sa) / r; v = (-gx * sa + gy * ca) / (r * e)
            d = u * u + v * v
            m = np.clip((1.0 - d) * 6.0, 0, 1)
            shade = 0.85 + 0.15 * (1 - d)
            col = np.array([0.20, 0.42, 0.07]) * rng.uniform(0.75, 1.15) + np.array([0.06, 0.03, 0.0]) * rng.uniform(0, 1)
            sub = np.ix_(ys, xs)
            old = al[sub]
            al[sub] = np.maximum(old, m)
            rgb[sub] = rgb[sub] * (1 - m[..., None]) + (col * shade[..., None]) * m[..., None]
    img = np.concatenate([np.clip(rgb, 0, 1), al[..., None]], -1)
    return (img * 255 + 0.5).astype(np.uint8)

def run():
    m = duckweed_mask()
    write_png(OUT + '/T_GF_Duckweed.png', (m * 255 + 0.5).astype(np.uint8))
    t = duckweed_texture()
    write_png(OUT + '/T_Duckweed_BC.png', t)
    return float(m.mean()), float((m > 0.3).mean()), float(t[..., 3].mean() / 255)
