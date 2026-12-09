
# anna_project8k.py — проекция 8K-видов Astra (спереди/сзади/слева/справа, ортографически) в текстуры новой сетки Анны.
import bpy, numpy as np, os, time, imbuf
from mathutils import Vector
from mathutils.bvhtree import BVHTree

R8K = r"C:\Polyana\Blender\_ref\anna\Anna_Tripo_8K_Hyperreal_Apose"
TMP = r"C:\Polyana\Blender\_ref\anna\astra8k_check"
VIEWS8K = {"front": dict(d=(0, -1, 0), u=(1, 0, 0)), "back": dict(d=(0, 1, 0), u=(-1, 0, 0)),
           "left": dict(d=(1, 0, 0), u=(0, 1, 0)), "right": dict(d=(-1, 0, 0), u=(0, -1, 0))}

def bvh_rest(ob, rig):
    old = rig.data.pose_position; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    oe = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = oe.to_mesh(); Mw = ob.matrix_world
    b = BVHTree.FromPolygons([(Mw @ v.co)[:] for v in me.vertices], [p.vertices[:] for p in me.polygons]); oe.to_mesh_clear()
    rig.data.pose_position = old; return b

def crop_img(path, c0, r0, c1, r1):
    ib = imbuf.load(path); W, H = ib.size
    c0 = max(0, c0); r0 = max(0, r0); c1 = min(W, c1); r1 = min(H, r1)
    ib.crop((c0, H - r1), (c1 - 1, H - r0 - 1)); tmp = os.path.join(TMP, "_crop8k.png"); imbuf.write(ib, filepath=tmp); ib.free()
    im = bpy.data.images.load(tmp, check_existing=False); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1, :, :3].copy(), (c0, r0)

def bilinear(img, c, r):
    h, w = img.shape[:2]
    c0 = np.clip(np.floor(c).astype(np.int64), 0, w - 2); r0 = np.clip(np.floor(r).astype(np.int64), 0, h - 2)
    fc = np.clip(c - c0, 0, 1)[:, None]; fr = np.clip(r - r0, 0, 1)[:, None]
    return img[r0, c0] * (1 - fc) * (1 - fr) + img[r0, c0 + 1] * fc * (1 - fr) + img[r0 + 1, c0] * (1 - fc) * fr + img[r0 + 1, c0 + 1] * fc * fr

def project_view(P, N, F, bvh, view, mapfn, bg=None, cos_min=0.15, margin=40, reject=None):
    """mapfn(u, z) -> (col, row) в пикселях полной 8K-картинки. Возвращает (rows, colors sRGB, cos)."""
    V = VIEWS8K[view]; d = np.array(V["d"], np.float32); ua = np.array(V["u"], np.float32)
    cos = N @ d; rows = np.nonzero(cos > cos_min)[0]
    u = P[rows] @ ua; z = P[rows, 2]; c, r = mapfn(u, z)
    c0, c1 = int(c.min()) - margin, int(c.max()) + margin; r0, r1 = int(r.min()) - margin, int(r.max()) + margin
    img, (oc, orr) = crop_img(os.path.join(R8K, view + ".jpg"), c0, r0, c1, r1)
    cc = c - oc; rr = r - orr; h, w = img.shape[:2]
    rej = reject(img) if reject is not None else None
    ins = (cc >= 0) & (cc < w - 1) & (rr >= 0) & (rr < h - 1); rows, cc, rr = rows[ins], cc[ins], rr[ins]
    t0 = time.time(); dv = Vector(V["d"]); vis = np.zeros(len(rows), bool)
    Pr = P[rows] + N[rows] * 2e-4; Fr = F[rows]
    for i in range(len(rows)):
        o = Vector(Pr[i]); f = int(Fr[i]); ok = False
        for _k in range(4):
            loc, nrm, ind, dist = bvh.ray_cast(o, dv, 3.0)
            if loc is None: ok = True; break
            if ind == f or dist < 5e-4: o = loc + dv * 1e-5; continue
            break
        vis[i] = ok
    rows, cc, rr = rows[vis], cc[vis], rr[vis]
    col = bilinear(img, cc, rr).astype(np.float32); cs = cos[rows].astype(np.float32)
    if bg is None:
        bg = np.median(np.concatenate([img[:30, :30].reshape(-1, 3), img[:30, -30:].reshape(-1, 3)]), 0)
    bgw = np.clip((np.abs(col - bg).sum(1) - 0.05) / 0.06, 0, 1).astype(np.float32)
    if rej is not None:
        rw = rej[np.clip(np.round(rr).astype(np.int64), 0, h - 1), np.clip(np.round(cc).astype(np.int64), 0, w - 1)]
        bgw = bgw * (1 - rw.astype(np.float32))
    print("  %s: visible %d of %d, %.1fs" % (view, len(rows), ins.sum(), time.time() - t0))
    return rows, col, cs, bgw

def body_map(fit, dc=0.0, dr=0.0, pxm=1536 / 1.8, fx=5461 / 683.0, fy=8192 / 1024.0):
    s, dx, dy = fit["s"], fit["dx"], fit["dy"]
    return lambda u, z: (((768 + u * pxm) * s + dx) * fx + dc, ((768 - (z - 0.82) * pxm) * s + dy) * fy + dr)

def sim_map(A, B):
    return lambda u, z: ((A * (u - 1j * z) + B).real, (A * (u - 1j * z) + B).imag)


def reject_light_hair(img, sat_max=0.13, lum_min=0.55, grow=5):
    """Светлые бесцветные пиксели (белая прядь перед лицом) — не кожа. Маска с расширением на grow px."""
    sat = img.max(2) - img.min(2); lum = img @ np.array([0.299, 0.587, 0.114], np.float32)
    m = (sat < sat_max) & (lum > lum_min)
    for _ in range(grow): m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    return m
