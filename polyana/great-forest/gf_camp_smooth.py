# gf_camp_smooth.py - smoothing the camp "pedestal" in Great Forest (08.12.2026)
# Only FILLS (raises) ground below the camp plateau edge: slope 12-21 deg with soft toe and noise.
# Output: 16-bit gray PNG of height delta for a Mesh Terrain TexturePatchModifier (HeightChannel, Additive).
# Pixel convention as masks: column = X (plan +X north), row = Y (plan +Y east), both ascending.
import sys, os, json, math, struct, zlib
import numpy as np
sys.path.insert(0, 'C:/Polyana/Blender/scripts')
import great_forest_plan as P

OUT = 'C:/Polyana/Export/Terrain'
PLAN = OUT + '/great_forest_plan.json'
CX, CY = -3.0, -1.5          # camp centre (plan, m)
HALF = 12.0                  # patch 24 x 24 m
PX = 0.05                    # 5 cm per pixel
SCALE_CM = 200.0             # encoding: value 1.0 = 200 cm, zero = 0
FIRE = (-0.04, 4.84)         # campfire (plan, m) - keep flat spot
PLAT_MIN = 0.235             # plateau = ground >= this (m) near camp
TOE_SOFT = 0.02              # soft max at the toe (m)

def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def ground_on(X, Y):
    """Ground heights exactly as built: P.heights on the build grid (vnoise depends on grid extents!), bilinear."""
    xs, ys = P.grid(0.06, 0.25)
    GX, GY = np.meshgrid(xs, ys)
    G = P.heights(GX, GY, P.make_trees())
    fi = np.interp(X, xs, np.arange(len(xs))); fj = np.interp(Y, ys, np.arange(len(ys)))
    i0 = np.clip(np.floor(fi).astype(int), 0, len(xs) - 2); j0 = np.clip(np.floor(fj).astype(int), 0, len(ys) - 2)
    u = fi - i0; v = fj - j0
    return (G[j0, i0] * (1 - u) * (1 - v) + G[j0, i0 + 1] * u * (1 - v) + G[j0 + 1, i0] * (1 - u) * v + G[j0 + 1, i0 + 1] * u * v)

def compute():
    plan = json.load(open(PLAN, encoding='utf-8'))
    trees = plan['trees']
    n = int(round(2 * HALF / PX))
    s = (np.arange(n) + 0.5) * PX - HALF
    X, Y = np.meshgrid(CX + s, CY + s)            # X by columns, Y by rows
    Z = ground_on(X, Y)
    rc = np.hypot(X - CX, Y - CY)
    plat = (Z >= PLAT_MIN) & (rc < 7.5)
    # plateau boundary points (plateau pixels with a non-plateau neighbour)
    pb = plat & ~(np.roll(plat, 1, 0) & np.roll(plat, -1, 0) & np.roll(plat, 1, 1) & np.roll(plat, -1, 1))
    bx, by, bz = X[pb], Y[pb], Z[pb]   # no [::2]: row-major order would drop one whole side
    ang = np.arctan2(Y - CY, X - CX)
    k = 0.24 + 0.05 * np.sin(3 * ang + 1.0) + 0.03 * np.sin(7 * ang + 2.2)   # slope 0.16..0.32 (9-18 deg)
    cone = np.full(Z.shape, -9.0)
    flatX, flatY, flatK = X.ravel(), Y.ravel(), k.ravel()
    out = cone.ravel()
    step = 4000
    for i in range(0, flatX.size, step):
        dx = flatX[i:i + step, None] - bx[None, :]
        dy = flatY[i:i + step, None] - by[None, :]
        d = np.sqrt(dx * dx + dy * dy)
        out[i:i + step] = np.max(bz[None, :] - 0.05 - flatK[i:i + step, None] * d, axis=1)
    cone = out.reshape(Z.shape)
    cone += P.vnoise(X, Y, 1.6, 0.06, 77) + P.vnoise(X, Y, 0.5, 0.015, 78)
    delta = TOE_SOFT * np.log1p(np.exp(np.clip((cone - Z) / TOE_SOFT, -50, 50)))
    delta[plat] = 0.0
    fx, fy = FIRE
    # flat shelf under the fire: inside r 1.0 m delta = its value at the fire centre, blend out to 2.2 m
    fi = int(round((fy - CY + HALF) / PX - 0.5)); fj = int(round((fx - CX + HALF) / PX - 0.5))
    d0 = float(delta[fi, fj])
    wf = smooth((np.hypot(X - fx, Y - fy) - 1.0) / 1.2)
    delta = delta * wf + d0 * (1 - wf)
    delta *= smooth((HALF - 0.6 - np.maximum(np.abs(X - CX), np.abs(Y - CY))) / 2.0)   # fade to patch edge
    delta[plat] = 0.0
    delta[delta < 0.002] = 0.0
    return X, Y, Z, delta, plat

def write_png16(path, a):
    h, w = a.shape
    v = np.clip(np.round(a * 65535), 0, 65535).astype('>u2')
    raw = b''.join(b'\x00' + v[i].tobytes() for i in range(h))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 16, 0, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b'')
    open(path, 'wb').write(png)

def run():
    X, Y, Z, delta, plat = compute()
    write_png16(OUT + '/T_GF_CampSmooth.png', delta * 100.0 / SCALE_CM)
    info = dict(fire_raise_cm=float(delta[int(round((FIRE[1]-CY+HALF)/PX-0.5)), int(round((FIRE[0]-CX+HALF)/PX-0.5))]*100), cx=CX, cy=CY, size_m=2 * HALF, px_m=PX, scale_cm=SCALE_CM, max_cm=float(delta.max() * 100),
                filled_m2=float((delta > 0.01).sum() * PX * PX))
    json.dump(info, open(OUT + '/T_GF_CampSmooth.json', 'w'), indent=1)
    return X, Y, Z, delta, info
