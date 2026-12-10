
# anna_head_max_compose.py — сборка кожи новой головы (Anna_TripoHead_clean) из видов B, совмещённых с рендерами той же камерой.
import bpy, numpy as np, os, sys, time
sys.path.insert(0, r"C:\Polyana\Blender\_scripts")
from anna_project8k import bilinear
from anna_uvtex import sample_bilinear, nearest_fill_index
D = r"C:\Polyana\Blender\_ref\anna\head_views\max"; TEX = r"C:\Polyana\Blender\_ref\anna\tripo_head_hd\tex"
VIEWS = {"front": ((0, -1, 0), (1, 0, 0)), "left": ((1, 0, 0), (0, 1, 0)), "right": ((-1, 0, 0), (0, -1, 0)), "back": ((0, 1, 0), (-1, 0, 0))}
OS, CZ, NT = 0.36, 0.24, 4096

def load_top(path):
    im = bpy.data.images.load(path, check_existing=False); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1, :, :3]

def coords(P, u, S):
    return (P @ u) * S / OS + S / 2 - 0.5, (CZ - P[:, 2]) * S / OS + S / 2 - 0.5

def compose(out_name="anna_head_max_v1", p=(1.5, 4.0, 10.0), w_tripo=0.03, tol=6e-4, views=("front", "left", "right", "back")):
    t0 = time.time()
    z = np.load(os.path.join(TEX, "_texels_head4k.npz")); idx, P, N = z["idx"], z["P"], z["N"]; n = len(idx)
    S0 = np.zeros((n, 3), np.float32); S1 = np.zeros((n, 3), np.float32); S2 = np.zeros((n, 3), np.float32)
    W0 = np.zeros(n, np.float32); W1 = np.zeros(n, np.float32); W2 = np.zeros(n, np.float32)
    for v in views:
        d = np.array(VIEWS[v][0], np.float32); u = np.array(VIEWS[v][1], np.float32)
        cos = N @ d; dep = P @ d
        S = 2048; c, r = coords(P, u, S); ci = np.round(c).astype(np.int64); ri = np.round(r).astype(np.int64)
        ok = (ci >= 0) & (ci < S) & (ri >= 0) & (ri < S); pix = ri * S + ci
        zb = np.full(S * S, -1e9, np.float32); np.maximum.at(zb, pix[ok], dep[ok]); zb = zb.reshape(S, S)
        hole = zb < -1e8; nb = zb.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            nb = np.maximum(nb, np.roll(np.roll(zb, dy, 0), dx, 1))
        zb[hole] = nb[hole]; zb = zb.ravel()
        vis = ok & (cos > 0.05); vis[vis] = dep[vis] >= zb[pix[vis]] - tol
        rows = np.nonzero(vis)[0]; cs = cos[rows]
        mk = load_top(os.path.join(D, "B_%s_mask2048.png" % v)); c2, r2 = coords(P[rows], u, 2048); m = bilinear(mk, c2, r2)[:, 0]; del mk
        lo = load_top(os.path.join(D, "B_%s_lo1024.png" % v)); c1, r1 = coords(P[rows], u, 1024); L0 = bilinear(lo, c1, r1); del lo
        mid = load_top(os.path.join(D, "B_%s_mid2048.png" % v)); Lm = bilinear(mid, c2, r2); del mid
        full = load_top(os.path.join(D, "B_%s_R4096.png" % v)); c4, r4 = coords(P[rows], u, 4096); Lf = bilinear(full, c4, r4); del full
        w0 = m * cs ** p[0]; w1 = m * cs ** p[1]; w2 = m * cs ** p[2]
        S0[rows] += L0 * w0[:, None]; W0[rows] += w0
        S1[rows] += (Lm - L0) * w1[:, None]; W1[rows] += w1
        S2[rows] += (Lf - Lm) * w2[:, None]; W2[rows] += w2
        print("  %s: visible %d (%.0f%%), %.0fs" % (v, len(rows), 100 * len(rows) / n, time.time() - t0))
    tri = bpy.data.images["anna_head_tripo_clean_basecolor"]; w, h = tri.size
    A = np.empty(w * h * 4, np.float32); tri.pixels.foreach_get(A); A = A.reshape(h, w, 4)
    ys, xs = np.divmod(idx, NT); uv = np.stack([(xs + 0.5) / NT, (ys + 0.5) / NT], 1)
    T = sample_bilinear(A, uv)[:, :3]; del A
    col = (S0 + T * w_tripo) / (W0 + w_tripo)[:, None]
    col += S1 / (W1 + 1e-6)[:, None] * (W1 / (W1 + 2e-3))[:, None]
    col += S2 / (W2 + 1e-6)[:, None] * (W2 / (W2 + 2e-3))[:, None]
    col = np.clip(col, 0, 1)
    out = np.zeros((NT * NT, 4), np.float32); out[:, 3] = 1; out[idx, :3] = col
    known = np.zeros(NT * NT, bool); known[idx] = True
    near = nearest_fill_index(known.reshape(NT, NT), 16); fm = (~known) & (near >= 0); out[fm, :3] = out[near[fm], :3]
    old = bpy.data.images.get(out_name)
    if old: bpy.data.images.remove(old)
    im = bpy.data.images.new(out_name, NT, NT, alpha=True); im.colorspace_settings.name = tri.colorspace_settings.name
    im.pixels.foreach_set(out.ravel()); im.update(); im.filepath_raw = os.path.join(TEX, out_name + ".png"); im.file_format = 'PNG'; im.save()
    cover = W0 / (W0 + w_tripo)
    np.save(os.path.join(TEX, "_cover_" + out_name + ".npy"), cover.astype(np.float16))
    print("saved %s; texels from Tripo >50%%: %.1f%%; %.0fs" % (out_name, 100 * (cover < 0.5).mean(), time.time() - t0))
    return im
