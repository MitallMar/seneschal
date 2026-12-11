# blender_tools.py — Blender-часть проекции рисунков-видов на текстуру модели (запускать в Blender через MCP: exec / import).
#   rasterize_texels(obj, uv, N, out_npz)        — точки текселей (idx, P, N, F) векторной растеризацией (bake из MCP не работает)
#   render_views(obj, out_dir, views, ortho, center, res)  — RGBA-рендеры ортокамерой с ровным светом, по ним совмещаются рисунки
#   compose(texels_npz, layers_dir, fallback_image, out_png, ...) — сборка кожи из слоёв align_views.py (камеры — layers_dir/views.json)
import bpy, numpy as np, os, math, time, json
from mathutils import Vector

VIEWS = {  # вид: (направление на камеру, «вправо» в кадре); модель смотрит в −Y
    "front": ((0, -1, 0), (1, 0, 0)), "left": ((1, 0, 0), (0, 1, 0)), "right": ((-1, 0, 0), (0, -1, 0)), "back": ((0, 1, 0), (-1, 0, 0))}

def rasterize_texels(obj_name, uv_name="UVMap", N=4096, out_npz=None):
    t0 = time.time(); ob = bpy.data.objects[obj_name]; me = ob.data
    me.calc_loop_triangles(); lt = me.loop_triangles; n = len(lt)
    tl = np.zeros(n * 3, np.int64); lt.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    tv = np.zeros(n * 3, np.int64); lt.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
    tp = np.zeros(n, np.int64); lt.foreach_get("polygon_index", tp)
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[uv_name].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    no = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("normal", no); no = no.reshape(-1, 3)
    M = np.array(ob.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
    P = uv[tl].astype(np.float64) * N - 0.5
    x0 = np.floor(P[:, :, 0].min(1)).astype(np.int64); x1 = np.ceil(P[:, :, 0].max(1)).astype(np.int64)
    y0 = np.floor(P[:, :, 1].min(1)).astype(np.int64); y1 = np.ceil(P[:, :, 1].max(1)).astype(np.int64)
    sz = np.maximum(x1 - x0 + 1, y1 - y0 + 1); a = P[:, 0]; v0 = P[:, 1] - a; v1 = P[:, 2] - a; den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
    I = []; Tt = []; Bb = []
    for lo, hi in [(0, 4), (5, 8), (9, 16), (17, 32), (33, 64), (65, 10 ** 9)]:
        sel = np.nonzero((sz >= lo) & (sz <= hi) & (np.abs(den) > 1e-12))[0]
        if len(sel) == 0: continue
        s = int(min(sz[sel].max(), hi)); oy, ox = np.mgrid[0:s, 0:s]; ox = ox.ravel(); oy = oy.ravel(); step = max(1, int(6e6 // (s * s)))
        for k in range(0, len(sel), step):
            t = sel[k:k + step]; X = x0[t, None] + ox[None, :]; Y = y0[t, None] + oy[None, :]; px = X - a[t, 0, None]; py = Y - a[t, 1, None]
            l1 = (px * v1[t, 1, None] - v1[t, 0, None] * py) / den[t, None]; l2 = (v0[t, 0, None] * py - px * v0[t, 1, None]) / den[t, None]; l0 = 1 - l1 - l2
            m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6) & (X >= 0) & (X < N) & (Y >= 0) & (Y < N) & (X <= x1[t, None]) & (Y <= y1[t, None])
            r_, c_ = np.nonzero(m); I.append(Y[r_, c_] * N + X[r_, c_]); Tt.append(t[r_]); Bb.append(np.stack([l0[r_, c_], l1[r_, c_], l2[r_, c_]], 1).astype(np.float32))
    I = np.concatenate(I); Tt = np.concatenate(Tt); Bb = np.concatenate(Bb)
    _, first = np.unique(I, return_index=True); I = I[first]; Tt = Tt[first]; Bb = Bb[first]
    Pp = (co[tv[Tt]] * Bb[:, :, None]).sum(1).astype(np.float32)
    Nn = (no[tv[Tt]] * Bb[:, :, None]).sum(1) @ np.linalg.inv(M[:3, :3]); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
    if out_npz: np.savez(out_npz, idx=I, P=Pp, N=Nn.astype(np.float32), F=tp[Tt])
    area = sum(p.area for p in me.polygons)
    print("texels %d (fill %.2f), %.0f px/cm, %.0fs" % (len(I), len(I) / N / N, (len(I) / (area * 1e4)) ** 0.5, time.time() - t0))
    return I, Pp, Nn

def render_views(obj_name, out_dir, views=("front", "left", "right", "back"), ortho=0.36, center=(0, 0, 0.24), res=2048, samples=32, prefix="render_"):
    """RGBA ортокамерой, ровный белый свет, только этот объект. Сохраняет и возвращает все настройки сцены."""
    os.makedirs(out_dir, exist_ok=True); sc = bpy.context.scene; r = sc.render; im = r.image_settings; ob = bpy.data.objects[obj_name]
    cols = list(ob.users_collection)
    sv = dict(cam=sc.camera, eng=r.engine, rx=r.resolution_x, ry=r.resolution_y, rp=r.resolution_percentage, fp=r.filepath, film=r.film_transparent,
              mt=im.media_type, ff=im.file_format, cm=im.color_mode, samples=sc.cycles.samples, den=sc.cycles.use_denoising, world=sc.world,
              vt=sc.view_settings.view_transform, look=sc.view_settings.look, hide={o.name: o.hide_render for o in sc.objects}, ch={c.name: c.hide_render for c in cols})
    made = []
    try:
        im.media_type = 'IMAGE'; im.file_format = 'PNG'; im.color_mode = 'RGBA'          # сцена может стоять на выводе видео
        for c in cols: c.hide_render = False
        for o in sc.objects: o.hide_render = o.name != ob.name
        w = bpy.data.worlds.new("_vp_white"); w.use_nodes = True; bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1.0; sc.world = w
        cd = bpy.data.cameras.new("_vpcam"); cd.type = 'ORTHO'; cd.ortho_scale = ortho; cd.clip_start = 0.01; cd.clip_end = 10
        cam = bpy.data.objects.new("_vpcam", cd); sc.collection.objects.link(cam); made.append(cam); sc.camera = cam
        r.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; r.resolution_x = r.resolution_y = res; r.resolution_percentage = 100; r.film_transparent = True
        sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; T = Vector(center)
        for v in views:   # имя из VIEWS или (имя, направление на камеру)
            d = Vector(VIEWS[v][0]) if isinstance(v, str) else Vector(v[1]).normalized(); name = v if isinstance(v, str) else v[0]
            cam.location = T + d * 1.0; cam.rotation_euler = (T - cam.location).to_track_quat('-Z', 'Y').to_euler()
            r.filepath = os.path.join(out_dir, prefix + name + ".png"); bpy.ops.render.render(write_still=True)
    finally:
        sc.camera = sv["cam"]; r.engine = sv["eng"]; r.resolution_x = sv["rx"]; r.resolution_y = sv["ry"]; r.resolution_percentage = sv["rp"]; r.filepath = sv["fp"]
        r.film_transparent = sv["film"]; im.media_type = sv["mt"]; im.file_format = sv["ff"]; im.color_mode = sv["cm"]; sc.cycles.samples = sv["samples"]; sc.cycles.use_denoising = sv["den"]
        sc.world = sv["world"]; sc.view_settings.view_transform = sv["vt"]; sc.view_settings.look = sv["look"]
        for o in sc.objects:
            if o.name in sv["hide"]: o.hide_render = sv["hide"][o.name]
        for c in cols: c.hide_render = sv["ch"][c.name]
        for o in made: d = o.data; bpy.data.objects.remove(o); bpy.data.cameras.remove(d)
        ww = bpy.data.worlds.get("_vp_white")
        if ww and ww.users == 0: bpy.data.worlds.remove(ww)

def _load_top(path):
    im = bpy.data.images.load(path, check_existing=False); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1, :, :3]

def _bilinear(img, c, r):
    h, w = img.shape[:2]; c0 = np.clip(np.floor(c).astype(np.int64), 0, w - 2); r0 = np.clip(np.floor(r).astype(np.int64), 0, h - 2)
    fc = np.clip(c - c0, 0, 1)[:, None]; fr = np.clip(r - r0, 0, 1)[:, None]
    return img[r0, c0] * (1 - fc) * (1 - fr) + img[r0, c0 + 1] * fc * (1 - fr) + img[r0 + 1, c0] * (1 - fc) * fr + img[r0 + 1, c0 + 1] * fc * fr

def _nearest_fill(known, iters=16):
    N0, N1 = known.shape; near = np.where(known.ravel(), np.arange(N0 * N1, dtype=np.int64), -1).reshape(N0, N1)
    for _ in range(iters):
        ch = False
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(near, dy, 0), dx, 1); m = (near < 0) & (sh >= 0)
            if m.any(): near[m] = sh[m]; ch = True
        if not ch: break
    return near.ravel()

def _cam_basis(dirv):
    """Оси кадра камеры, смотрящей из центра+dir на центр (как в render_views): вправо, вверх."""
    Mq = (-Vector(dirv)).to_track_quat('-Z', 'Y').to_matrix(); return np.array(Mq.col[0]), np.array(Mq.col[1])

def _gate(kind, params, P, N, d):
    """Пропуск вида только в нужной зоне поверхности.
    side: 1 там, где нормаль отвёрнута от фронта (|N·(0,−1,0)| от a до b) — виски, уши, углы челюсти, затылок;
    down: 1 там, где нормаль смотрит вниз (N_z от a до b) — под подбородком, низ челюсти;
    sphere: 1 внутри шара (cx, cy, cz, r, r_in) — точечная зона (ухо, скула, подбородок)."""
    if kind == "sphere":
        cx, cy, cz, r, r_in = params
        dist = np.sqrt((P[:, 0] - cx) ** 2 + (P[:, 1] - cy) ** 2 + (P[:, 2] - cz) ** 2)
        t = np.clip((r - dist) / max(r - r_in, 1e-9), 0.0, 1.0)
        return (t * t * (3 - 2 * t)).astype(np.float32)
    if kind == "side":
        v = np.abs(N @ np.array([0.0, -1.0, 0.0], np.float32))
    elif kind == "down":
        v = N[:, 2]
    else:
        raise SystemExit("неизвестный тип маски: " + str(kind))
    a, b = params
    t = np.clip((v - a) / (b - a + 1e-9), 0.0, 1.0)
    return (t * t * (3 - 2 * t)).astype(np.float32)


def compose(texels_npz, layers_dir, fallback_image, out_png, NT=4096, views=None, p=(1.5, 4.0, 10.0), w_fallback=0.03, tol=6e-4, prefix="B_", extra_layers=(), gates=None, force=()):
    """Сборка кожи из слоёв align_views.py. Камеры видов — layers_dir/views.json.
    Три полосы: тон (lo, вес cos^p0), середина (mid−lo, cos^p1 × weight вида), мелочь (full−mid, cos^p2 × weight вида).
    Видимость — буфер глубины (пиксель не мельче 0,15 мм); у края кадра вид плавно гаснет (для крупных планов).
    Невидимое — из fallback_image (та же развёртка, например запечённый цвет Tripo).
    extra_layers — дополнительные папки слоёв (например виды художника) со своим views.json."""
    t0 = time.time(); z = np.load(texels_npz); idx, P, N = z["idx"], z["P"], z["N"]; n = len(idx)
    S0 = np.zeros((n, 3), np.float32); S1 = np.zeros((n, 3), np.float32); S2 = np.zeros((n, 3), np.float32)
    W0 = np.zeros(n, np.float32); W1 = np.zeros(n, np.float32); W2 = np.zeros(n, np.float32)
    jobs = []
    for ld in (layers_dir,) + tuple(extra_layers):
        cams = json.load(open(os.path.join(ld, "views.json")))
        for v in (views if (views and ld == layers_dir) else cams): jobs.append((ld, v, cams[v]))
    for ld, v, cam in jobs:
        d = np.array(cam["dir"], np.float32); d /= np.linalg.norm(d); right, up = _cam_basis(cam["dir"]); C = np.array(cam["center"], np.float32)
        OS = cam["ortho"]; res = cam["res"]; wv = cam.get("weight", 1.0)
        Q = P - C; X = Q @ right; Y = Q @ up
        def coords(rows, S): return X[rows] * S / OS + S / 2 - 0.5, -Y[rows] * S / OS + S / 2 - 0.5
        cos = N @ d; dep = P @ d; zr = int(min(res, OS / 0.00015)); allr = np.arange(n)
        c, r = coords(allr, zr); ci = np.round(c).astype(np.int64); ri = np.round(r).astype(np.int64)
        ok = (ci >= 0) & (ci < zr) & (ri >= 0) & (ri < zr); pix = ri * zr + ci
        zb = np.full(zr * zr, -1e9, np.float32); np.maximum.at(zb, pix[ok], dep[ok]); zb = zb.reshape(zr, zr); hole = zb < -1e8; nb = zb.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)): nb = np.maximum(nb, np.roll(np.roll(zb, dy, 0), dx, 1))
        zb[hole] = nb[hole]; zb = zb.ravel()
        if v in force:      # вид переносим целиком, без проверки видимости (ухо: раковина не видна ни одному виду)
            vis = ok & (cos > -0.35)
        else:
            vis = ok & (cos > 0.05); vis[vis] = dep[vis] >= zb[pix[vis]] - tol
        rows = np.nonzero(vis)[0]; cs = cos[rows]
        if v in force: cs = np.maximum(cs, 0.05)   # у принудительного вида косинус может быть отрицательным — степень nan
        del c, r, ci, ri, ok, pix
        c2, r2 = coords(rows, res)
        edge = np.clip(np.minimum.reduce([c2, res - 1 - c2, r2, res - 1 - r2]) / (0.06 * res), 0, 1)
        m = _bilinear(_load_top(os.path.join(ld, f"{prefix}{v}_mask{res}.png")), c2, r2)[:, 0] * edge
        c1, r1 = coords(rows, res // 2); L0 = _bilinear(_load_top(os.path.join(ld, f"{prefix}{v}_lo{res // 2}.png")), c1, r1)
        Lm = _bilinear(_load_top(os.path.join(ld, f"{prefix}{v}_mid{res}.png")), c2, r2)
        c4, r4 = coords(rows, 2 * res); Lf = _bilinear(_load_top(os.path.join(ld, f"{prefix}{v}_R{2 * res}.png")), c4, r4)
        w0 = cam.get("tone", 1.0) * m * cs ** p[0]; w1 = wv * m * cs ** p[1]; w2 = wv * m * cs ** p[2]
        g = gates.get(v) if gates else None
        if g:
            gg = _gate(g[0], g[1:], P[rows], N[rows], d)
            w0, w1, w2 = w0 * gg, w1 * gg, w2 * gg
            print("  %s: маска %s, осталось %.1f%% площади вида" % (v, g[0], 100 * float(gg.mean())))
        S0[rows] += L0 * w0[:, None]; W0[rows] += w0; S1[rows] += (Lm - L0) * w1[:, None]; W1[rows] += w1; S2[rows] += (Lf - Lm) * w2[:, None]; W2[rows] += w2
        print("  %s: visible %.1f%%, %.0fs" % (v, 100 * len(rows) / n, time.time() - t0))
    fb = bpy.data.images[fallback_image]; w, h = fb.size; A = np.empty(w * h * 4, np.float32); fb.pixels.foreach_get(A); A = A.reshape(h, w, 4)
    ys, xs = np.divmod(idx, NT); T = _bilinear(A[:, :, :3], (xs + 0.5) / NT * w - 0.5, (ys + 0.5) / NT * h - 0.5); del A
    col = (S0 + T * w_fallback) / (W0 + w_fallback)[:, None]
    col += S1 / (W1 + 1e-6)[:, None] * (W1 / (W1 + 2e-3))[:, None]; col += S2 / (W2 + 1e-6)[:, None] * (W2 / (W2 + 2e-3))[:, None]
    out = np.zeros((NT * NT, 4), np.float32); out[:, 3] = 1; out[idx, :3] = np.clip(col, 0, 1)
    known = np.zeros(NT * NT, bool); known[idx] = True; near = _nearest_fill(known.reshape(NT, NT)); fm = (~known) & (near >= 0); out[fm, :3] = out[near[fm], :3]
    name = os.path.splitext(os.path.basename(out_png))[0]; old = bpy.data.images.get(name)
    if old: bpy.data.images.remove(old)
    im = bpy.data.images.new(name, NT, NT, alpha=True); im.colorspace_settings.name = fb.colorspace_settings.name
    im.pixels.foreach_set(out.ravel()); im.update(); im.filepath_raw = out_png; im.file_format = 'PNG'; im.save()
    print("saved %s; from fallback >50%%: %.1f%%; %.0fs" % (out_png, 100 * (W0 / (W0 + w_fallback) < 0.5).mean(), time.time() - t0))
    return im
