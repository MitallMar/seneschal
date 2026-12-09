
# anna_uvtex.py — развёртка головы и перенос текстур на новую сетку Анны (numpy-растеризация по UV).
import bpy, numpy as np, math, os, time

def mesh_arrays(ob):
    me = ob.data; me.calc_loop_triangles(); lt = me.loop_triangles; n = len(lt)
    tl = np.zeros(n * 3, np.int64); lt.foreach_get("loops", tl)
    tp = np.zeros(n, np.int64); lt.foreach_get("polygon_index", tp)
    tv = np.zeros(n * 3, np.int64); lt.foreach_get("vertices", tv)
    return tl.reshape(-1, 3), tp, tv.reshape(-1, 3)

def uv_array(ob, name):
    me = ob.data; a = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[name].data.foreach_get("uv", a); return a.reshape(-1, 2)

def rest_positions(ob, rig=None):
    """Мировые координаты и нормали вершин в позе покоя (с учётом модификаторов)."""
    old = None
    if rig: old = rig.data.pose_position; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); oe = ob.evaluated_get(dg); me = oe.to_mesh()
    co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    no = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("normal", no)
    oe.to_mesh_clear()
    if rig: rig.data.pose_position = old
    M = np.array(ob.matrix_world, np.float64)
    co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    no = no.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-12
    return co.astype(np.float32), no.astype(np.float32)

def rasterize(uvt, N):
    """uvt: (T,3,2) UV треугольников. Возвращает flat-индексы пикселей (строка 0 = низ, как у Blender), номер треугольника, барицентры."""
    P = uvt.astype(np.float64) * N - 0.5
    xs0 = np.floor(P[:, :, 0].min(1)).astype(np.int64); xs1 = np.ceil(P[:, :, 0].max(1)).astype(np.int64)
    ys0 = np.floor(P[:, :, 1].min(1)).astype(np.int64); ys1 = np.ceil(P[:, :, 1].max(1)).astype(np.int64)
    I = []; Tt = []; Bb = []
    for t in range(len(P)):
        x0, x1 = max(xs0[t], 0), min(xs1[t], N - 1); y0, y1 = max(ys0[t], 0), min(ys1[t], N - 1)
        if x1 < x0 or y1 < y0: continue
        a, b, c = P[t]; v0 = b - a; v1 = c - a; den = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(den) < 1e-12: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); px = X - a[0]; py = Y - a[1]
        l1 = (px * v1[1] - v1[0] * py) / den; l2 = (v0[0] * py - px * v0[1]) / den; l0 = 1 - l1 - l2
        m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
        if not m.any(): continue
        I.append((Y[m] * N + X[m]).ravel()); Tt.append(np.full(m.sum(), t, np.int64)); Bb.append(np.stack([l0[m], l1[m], l2[m]], 1))
    I = np.concatenate(I); Tt = np.concatenate(Tt); Bb = np.concatenate(Bb).astype(np.float32)
    u, first = np.unique(I, return_index=True)   # одна запись на пиксель
    return I[first], Tt[first], Bb[first]

def img_array(img):
    w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); return a.reshape(h, w, 4)

def sample_bilinear(arr, uv):
    h, w = arr.shape[:2]; x = uv[:, 0] * w - 0.5; y = uv[:, 1] * h - 0.5
    x0 = np.clip(np.floor(x).astype(np.int64), 0, w - 2); y0 = np.clip(np.floor(y).astype(np.int64), 0, h - 2)
    fx = np.clip(x - x0, 0, 1)[:, None]; fy = np.clip(y - y0, 0, 1)[:, None]
    return (arr[y0, x0] * (1 - fx) * (1 - fy) + arr[y0, x0 + 1] * fx * (1 - fy) + arr[y0 + 1, x0] * (1 - fx) * fy + arr[y0 + 1, x0 + 1] * fx * fy)

def nearest_fill_index(known, iters=32):
    """Для каждого пикселя — индекс ближайшего известного (в пределах iters px), иначе -1. Считается один раз на набор карт."""
    N0, N1 = known.shape; near = np.where(known.ravel(), np.arange(N0 * N1, dtype=np.int64), -1).reshape(N0, N1)
    for _ in range(iters):
        changed = False
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(near, dy, 0), dx, 1); m = (near < 0) & (sh >= 0)
            if m.any(): near[m] = sh[m]; changed = True
        if not changed: break
    return near.ravel()

def transfer(ob, face_mask, src_uv, dst_uv, maps, N=4096, normal_keys=()):
    """maps: {key: (src_image, dst_path)}. Переносит карты со старой развёртки на новую для граней face_mask."""
    t0 = time.time()
    tl, tp, tv = mesh_arrays(ob); sel = face_mask[tp]; tl, tp, tv = tl[sel], tp[sel], tv[sel]
    US = uv_array(ob, src_uv); UD = uv_array(ob, dst_uv)
    I, T, B = rasterize(UD[tl], N)
    suv = (US[tl[T]] * B[:, :, None]).sum(1)
    # поворот касательного пространства на треугольник: старый→новый
    a_s = US[tl[:, 1]] - US[tl[:, 0]]; b_s = US[tl[:, 2]] - US[tl[:, 0]]
    a_d = UD[tl[:, 1]] - UD[tl[:, 0]]; b_d = UD[tl[:, 2]] - UD[tl[:, 0]]
    Ms = np.stack([a_s, b_s], 2); Md = np.stack([a_d, b_d], 2)
    det = np.linalg.det(Ms); ok = np.abs(det) > 1e-14
    Mm = np.zeros((len(tl), 2, 2)); Mm[ok] = Md[ok] @ np.linalg.inv(Ms[ok])
    theta = np.arctan2(Mm[:, 1, 0] - Mm[:, 0, 1], Mm[:, 0, 0] + Mm[:, 1, 1])
    known = np.zeros(N * N, bool); known[I] = True
    near = nearest_fill_index(known.reshape(N, N), 32); fillm = (~known) & (near >= 0)
    print("  raster %d px, fill %d px, %.1fs" % (len(I), fillm.sum(), time.time() - t0))
    out = {}
    for key, (src_img, dst_path) in maps.items():
        A = img_array(src_img); vals = sample_bilinear(A, suv); del A
        if key in normal_keys:
            n = vals[:, :3] * 2 - 1; th = theta[T]; c, s = np.cos(th), np.sin(th)
            nx = c * n[:, 0] - s * n[:, 1]; ny = s * n[:, 0] + c * n[:, 1]
            n = np.stack([nx, ny, n[:, 2]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
            vals[:, :3] = n * 0.5 + 0.5
        D = np.zeros((N * N, 4), np.float32); D[:, 3] = 1
        if key in normal_keys: D[:, :3] = (0.5, 0.5, 1.0)
        D[I, :3] = vals[:, :3]; D[fillm, :3] = D[near[fillm], :3]
        name = os.path.splitext(os.path.basename(dst_path))[0]
        old = bpy.data.images.get(name)
        if old: bpy.data.images.remove(old)
        im = bpy.data.images.new(name, N, N, alpha=False)
        if key in normal_keys or key in ("roughness", "metallic"): im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(D.ravel()); del D
        im.filepath_raw = dst_path; im.file_format = 'PNG'; im.save()
        out[key] = im
        print("  %s -> %s  %.1fs" % (key, dst_path, time.time() - t0))
    return out, (I, T, B, tl, tp, tv)

def texel_positions(ob, rig, raster, path):
    I, T, B, tl, tp, tv = raster
    co, no = rest_positions(ob, rig)
    P = (co[tv[T]] * B[:, :, None]).sum(1); Nn = (no[tv[T]] * B[:, :, None]).sum(1); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-12
    np.savez(path, idx=I.astype(np.int64), P=P.astype(np.float32), N=Nn.astype(np.float32), F=tp[T].astype(np.int64))
    return path
