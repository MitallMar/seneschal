# Текстуры пола шатра: камышовая циновка (тайл) и два ковра в духе ковров с картин XIV–XV вв. (свой рисунок).
# Пишет BC (RGBA, альфа — бахрома), N (DirectX), ORM в папку OUT.
import sys, os, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1] if len(sys.argv) > 1 else 'floor'
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(11)

def noise(h, w, scale, oct=4, seed=0):
    r = np.random.default_rng(seed); acc = np.zeros((h, w)); amp = 1.0; tot = 0
    for o in range(oct):
        s = max(1, int(scale/(2**o)))
        g = r.random((h//s + 2, w//s + 2))
        im = Image.fromarray((g*255).astype(np.uint8)).resize((w + 2*s, h + 2*s), Image.BICUBIC)
        acc += amp*np.asarray(im, float)[s:s+h, s:s+w]/255.0; tot += amp; amp *= 0.5
    return acc/tot

def normal_from_height(hgt, strength):
    gy, gx = np.gradient(hgt)
    n = np.dstack([-gx*strength, gy*strength, np.ones_like(hgt)])   # DirectX: зелёный вниз
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return Image.fromarray(((n*0.5 + 0.5)*255).astype(np.uint8))

def save(name, bc, hgt, rough, nstr, ao=None):
    bc.save(os.path.join(OUT, name + '_BC.tga'))
    normal_from_height(hgt, nstr).save(os.path.join(OUT, name + '_N_DX.png'))
    h, w = hgt.shape
    aoa = np.ones((h, w)) if ao is None else ao
    orm = np.dstack([aoa, rough, np.zeros((h, w))])
    Image.fromarray((np.clip(orm, 0, 1)*255).astype(np.uint8)).save(os.path.join(OUT, name + '_ORM.png'))

# ---------- камышовая циновка: плетение «в ёлочку» из плоских стеблей, тайл 1024 = 40 см
def mat():
    S = 1024; n = 32; cw = S//n                     # 32 стебля на тайл (1,25 см)
    y, x = np.mgrid[0:S, 0:S]
    i = x//cw; j = y//cw
    over = ((i + j)//2) % 2 == 0                       # саржа 2/2
    u = (x % cw)/cw; v = (y % cw)/cw
    # профиль стебля поперёк
    prof_h = np.sin(np.pi*v)**0.6; prof_v = np.sin(np.pi*u)**0.6
    hgt = np.where(over, prof_h, prof_v)*0.8
    stripe = noise(S, S, 6, 3, 1)
    fib_h = np.sin(2*np.pi*(y*3.0/cw) + 3*stripe)*0.05; fib_v = np.sin(2*np.pi*(x*3.0/cw) + 3*stripe)*0.05
    hgt = hgt + np.where(over, fib_h, fib_v)
    base = np.array([0.62, 0.53, 0.33])
    tone = 0.85 + 0.3*noise(S, S, 64, 4, 2)[..., None]
    sr = 0.9 + 0.2*rng.random(n); sc = 0.9 + 0.2*rng.random(n)
    st = np.where(over, sr[j % n], sc[i % n])[..., None]
    shade = (0.55 + 0.45*hgt)[..., None]
    col = np.clip(base*tone*st*shade, 0, 1)
    # тёмные зазоры
    gap = np.where(over, np.minimum(v, 1 - v), np.minimum(u, 1 - u)) < 0.06
    col[gap] *= 0.55
    a = np.ones((S, S))
    bc = Image.fromarray((np.dstack([col, a])*255).astype(np.uint8), 'RGBA')
    save('Floor_Mat', bc, hgt*3, 0.78 + 0.12*noise(S, S, 32, 3, 3), 1.6, ao=0.75 + 0.25*hgt.clip(0, 1))

# ---------- ковры
def rug(name, W, H, field, border, motif, accent, ivory, kind, fringe_px=60, seed=5):
    """W×H пикселей (без бахромы по коротким сторонам, бахрома — добавочно сверху и снизу)."""
    S = 10                                              # пикселей на «узел» в сетке рисунка
    HT = H + 2*fringe_px
    im = Image.new('RGBA', (W, HT), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    y0 = fringe_px
    d.rectangle([0, y0, W - 1, y0 + H - 1], fill=field)
    # каймы: внешняя полоса, главная кайма с узором, внутренняя полоса
    bw = int(min(W, H)*0.13)
    d.rectangle([0, y0, W - 1, y0 + H - 1], outline=accent, width=S)
    d.rectangle([S, y0 + S, W - 1 - S, y0 + H - 1 - S], fill=border)
    d.rectangle([bw, y0 + bw, W - 1 - bw, y0 + H - 1 - bw], fill=field)
    d.rectangle([bw - S, y0 + bw - S, W - bw + S - 1, y0 + H - bw + S - 1], outline=ivory, width=S//2 + 1)
    # узор каймы: ступенчатые «замки» (геометрия)
    step = bw
    def lock(cx, cy, r, c):
        pts = []
        for k in range(8):
            an = math.pi/4*k + math.pi/8
            rr = r if k % 2 == 0 else r*0.62
            pts.append((cx + rr*math.cos(an), cy + rr*math.sin(an)))
        d.polygon(pts, fill=c)
        d.rectangle([cx - r*0.18, cy - r*0.18, cx + r*0.18, cy + r*0.18], fill=accent)
    for x in range(int(step/2) + S, W - S, step):
        for cy in (y0 + bw/2 + S/2, y0 + H - bw/2 - S/2):
            lock(x, cy, bw*0.3, motif)
    for yy in range(int(y0 + step*1.5), y0 + H - step, step):
        for cx in (bw/2 + S/2, W - bw/2 - S/2):
            lock(cx, yy, bw*0.3, motif)
    # поле
    fx0, fy0, fx1, fy1 = bw + 2*S, y0 + bw + 2*S, W - bw - 2*S, y0 + H - bw - 2*S
    fw, fh = fx1 - fx0, fy1 - fy0
    if kind == 'octagons':
        nx = 2; ny = max(2, round(fh/(fw/nx)))
        cwid = fw/nx; chgt = fh/ny
        for a in range(nx):
            for b in range(ny):
                cx = fx0 + cwid*(a + 0.5); cy = fy0 + chgt*(b + 0.5); r = min(cwid, chgt)*0.42
                oct_ = [(cx + r*math.cos(math.pi/4*k + math.pi/8), cy + r*math.sin(math.pi/4*k + math.pi/8)) for k in range(8)]
                d.polygon(oct_, fill=motif, outline=ivory, width=S//2)
                r2 = r*0.62
                d.polygon([(cx + r2*math.cos(math.pi/4*k + math.pi/8), cy + r2*math.sin(math.pi/4*k + math.pi/8)) for k in range(8)], fill=field)
                # внутренняя звезда
                st = [(cx + (r2*0.85 if k % 2 == 0 else r2*0.4)*math.cos(math.pi/8*k), cy + (r2*0.85 if k % 2 == 0 else r2*0.4)*math.sin(math.pi/8*k)) for k in range(16)]
                d.polygon(st, fill=accent)
                d.rectangle([cx - r2*0.15, cy - r2*0.15, cx + r2*0.15, cy + r2*0.15], fill=ivory)
        # малые ромбы между медальонами
        for a in range(nx + 1):
            for b in range(ny + 1):
                cx = fx0 + cwid*a; cy = fy0 + chgt*b; r = min(cwid, chgt)*0.12
                if fx0 < cx < fx1 and fy0 < cy < fy1:
                    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=accent, outline=ivory)
    else:  # решётка из звёзд и крестов
        cs = fw/3.0
        ny = max(2, round(fh/cs)); ch = fh/ny
        for a in range(3):
            for b in range(ny):
                cx = fx0 + cs*(a + 0.5); cy = fy0 + ch*(b + 0.5); r = min(cs, ch)*0.36
                st = [(cx + (r if k % 2 == 0 else r*0.45)*math.cos(math.pi/4*k), cy + (r if k % 2 == 0 else r*0.45)*math.sin(math.pi/4*k)) for k in range(8)]
                d.polygon(st, fill=motif, outline=ivory, width=S//2)
                d.ellipse([cx - r*0.2, cy - r*0.2, cx + r*0.2, cy + r*0.2], fill=accent)
        for a in range(4):
            for b in range(ny + 1):
                cx = fx0 + cs*a; cy = fy0 + ch*b; r = min(cs, ch)*0.16
                if fx0 <= cx <= fx1 and fy0 <= cy <= fy1:
                    d.rectangle([cx - r, cy - r*0.3, cx + r, cy + r*0.3], fill=ivory)
                    d.rectangle([cx - r*0.3, cy - r, cx + r*0.3, cy + r], fill=ivory)
    # бахрома: нити по коротким сторонам
    for x in range(4, W - 4, 7):
        L = fringe_px - rng.integers(4, 18)
        for yy, sgn in ((y0, -1), (y0 + H - 1, 1)):
            x2 = x + rng.integers(-3, 4)
            d.line([(x, yy), (x2, yy + sgn*L)], fill=ivory, width=3)
    # шерсть: узелковая фактура, выцветание, потёртость
    a = np.asarray(im).astype(float)/255.0
    h_, w_ = a.shape[:2]
    yy, xx = np.mgrid[0:h_, 0:w_]
    knot = 0.5 + 0.5*np.sin(2*np.pi*xx/4.0)*np.sin(2*np.pi*yy/4.0)
    wool = noise(h_, w_, 3, 2, seed)*0.5 + 0.5*knot
    fade = 0.88 + 0.2*noise(h_, w_, 220, 4, seed + 1)
    wear = noise(h_, w_, 90, 4, seed + 2)
    rgb = a[..., :3]*(0.82 + 0.25*wool)[..., None]*fade[..., None]
    worn = np.clip((wear - 0.68)*4, 0, 1)[..., None]*0.35
    rgb = rgb*(1 - worn) + np.array([0.55, 0.47, 0.36])*worn       # проступает основа
    # лёгкое размытие краёв рисунка (узлы)
    out = Image.fromarray((np.dstack([np.clip(rgb, 0, 1), a[..., 3]])*255).astype(np.uint8), 'RGBA')
    out = Image.merge('RGBA', [c.filter(ImageFilter.GaussianBlur(0.7)) if i < 3 else c for i, c in enumerate(out.split())])
    hgt = wool*0.6 + (a[..., 3] > 0.5)*0.4 - worn[..., 0]*0.8
    rough = 0.9 + 0.08*noise(h_, w_, 30, 3, seed + 3)
    save(name, out, hgt, rough, 2.2, ao=0.85 + 0.15*wool)
    return out.size

mat()
# ковёр А: 1024×2048 (160×300 см поле + бахрома по 10 см на коротких концах; 6.4 px/см)
sa = rug('Rug_A', 1024, 1920, (128, 28, 30, 255), (34, 42, 88, 255), (196, 150, 52, 255), (22, 26, 52, 255), (222, 206, 170, 255), 'octagons', fringe_px=64, seed=5)
# ковёр Б: 1024×1024 (≈140×127 см поле + бахрома по 7,5 см; 7.3 px/см)
sb = rug('Rug_B', 1024, 928, (36, 52, 96, 255), (140, 36, 34, 255), (186, 60, 40, 255), (200, 160, 60, 255), (226, 212, 178, 255), 'stars', fringe_px=48, seed=9)
print('ok', sa, sb)
