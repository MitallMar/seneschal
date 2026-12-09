
# anna_project_view.py — проекция картинки вида (ортографически) в текстуру головы UV_Head.
import bpy, numpy as np, os, imbuf, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TEXDIR = r"C:\Polyana\Blender\_ref\anna\tex\head"
NTEX = 4096

def crop_load(path, c0, r0, c1, r1, tmpdir):
    """Вырезать прямоугольник (столбцы c0..c1, строки r0..r1, начало — левый верх) и вернуть RGB float (строка 0 = верх)."""
    ib = imbuf.load(path); W, H = ib.size
    c0 = max(0, c0); r0 = max(0, r0); c1 = min(W, c1); r1 = min(H, r1)
    ib.crop((c0, H - r1), (c1 - 1, H - r0 - 1))
    tmp = os.path.join(tmpdir, "_crop_tmp.png"); imbuf.write(ib, filepath=tmp); ib.free()
    im = bpy.data.images.load(tmp, check_existing=False); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1, :, :3].copy(), (c0, r0)

def similarity_from_points(world_uv, img_px):
    """world_uv, img_px: два соответствия [(u,v)], [(c,r)]; v = -z. Возвращает комплексные A,B: p = A*w + B."""
    w1, w2 = complex(*world_uv[0]), complex(*world_uv[1]); p1, p2 = complex(*img_px[0]), complex(*img_px[1])
    A = (p1 - p2) / (w1 - w2); B = p1 - A * w1
    return A, B

def get_bvh():
    ns = bpy.app.driver_namespace
    if ns.get("_bvh_rest_all") is not None: return ns["_bvh_rest_all"]
    rig = bpy.data.objects["Anna_Rig"]; old = rig.data.pose_position; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); verts = []; polys = []
    for n in ("Anna_Body", "Anna_Eye.L", "Anna_Eye.R"):
        o = bpy.data.objects[n].evaluated_get(dg); me = o.to_mesh(); off = len(verts)
        verts += [(o.matrix_world @ v.co)[:] for v in me.vertices]; polys += [[off + i for i in p.vertices] for p in me.polygons]; o.to_mesh_clear()
    rig.data.pose_position = old
    ns["_bvh_rest_all"] = BVHTree.FromPolygons(verts, polys); return ns["_bvh_rest_all"]

def load_texels():
    ns = bpy.app.driver_namespace
    if "_texels" not in ns:
        z = np.load(os.path.join(TEXDIR, "_texel_positions_UVHead.npz"))
        ns["_texels"] = {k: z[k] for k in ("idx", "P", "N", "F")}
    return ns["_texels"]

def bilinear(img, c, r):
    h, w = img.shape[:2]
    c0 = np.clip(np.floor(c).astype(np.int64), 0, w - 2); r0 = np.clip(np.floor(r).astype(np.int64), 0, h - 2)
    fc = np.clip(c - c0, 0, 1)[:, None]; fr = np.clip(r - r0, 0, 1)[:, None]
    return (img[r0, c0] * (1 - fc) * (1 - fr) + img[r0, c0 + 1] * fc * (1 - fr) + img[r0 + 1, c0] * (1 - fc) * fr + img[r0 + 1, c0 + 1] * fc * fr)

VIEWS = {  # direction к камере, оси картинки (u вправо, v = -z вниз)
    "front": dict(to_cam=(0, -1, 0), u=(1, 0, 0)),
    "back":  dict(to_cam=(0, 1, 0),  u=(-1, 0, 0)),
    "left":  dict(to_cam=(1, 0, 0),  u=(0, 1, 0)),
    "right": dict(to_cam=(-1, 0, 0), u=(0, -1, 0)),
}

def project(view, img, crop_origin, A, B, bg_rgb=None, cos_min=0.2, cos_lo=0.25, cos_rng=0.45, power=1.5, mask=None):
    """Вернуть (rows, colors, weights) для текселей, видимых с вида. rows — индексы в массивах текселей."""
    t = load_texels(); P, N = t["P"], t["N"]; V = VIEWS[view]
    d = np.array(V["to_cam"], np.float32); uax = np.array(V["u"], np.float32)
    cos = N @ d; cand = cos > cos_min
    if mask is not None: cand &= mask
    rows = np.nonzero(cand)[0]
    u = P[rows] @ uax; v = -P[rows, 2]
    p = A * (u + 1j * v) + B
    c = p.real - crop_origin[0]; r = p.imag - crop_origin[1]
    h, w = img.shape[:2]
    ins = (c >= 0) & (c < w - 1) & (r >= 0) & (r < h - 1)
    rows, c, r = rows[ins], c[ins], r[ins]
    bvh = get_bvh(); dv = Vector(d); vis = np.zeros(len(rows), bool); t0 = time.time()
    Pr = P[rows] + N[rows] * 2e-4; Fr = t["F"][rows]
    for i in range(len(rows)):
        # self-hit guard: texel P lies on the polygon, while BVH triangulates non-planar quads differently,
        # so a ray may hit its own polygon (whole-quad "squares"). Skip hits on own polygon or closer than 0.5 mm.
        o = Vector(Pr[i]); f = int(Fr[i]); ok = False
        for _k in range(4):
            loc, nrm, ind, dist = bvh.ray_cast(o, dv, 2.0)
            if loc is None: ok = True; break
            if ind == f or dist < 5e-4: o = loc + dv * 1e-5; continue
            break
        vis[i] = ok
    rows, c, r = rows[vis], c[vis], r[vis]
    col = bilinear(img, c, r)
    wgt = np.clip((cos[rows] - cos_lo) / cos_rng, 0, 1) ** power
    if bg_rgb is not None:
        dist = np.abs(col - np.asarray(bg_rgb)).sum(1); wgt *= np.clip((dist - 0.05) / 0.06, 0, 1)
    print("project %s: visible %d, %.1fs" % (view, len(rows), time.time() - t0))
    return rows, col.astype(np.float32), wgt.astype(np.float32)
