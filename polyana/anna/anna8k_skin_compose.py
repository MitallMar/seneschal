
# anna8k_skin_compose.py — собрать цвет кожи головы новой Анны из 8K-видов (спереди + бока).
# Запуск: exec файла, затем compose_skin(). Нужны anna_project8k.py, anna8k_align_params.json, _texels_skin.npz.
import bpy, numpy as np, os, json, time
T = r"C:\Polyana\Blender\_ref\anna\tex8k"; S = r"C:\Polyana\Blender\_scripts"
exec(compile(open(os.path.join(S, "anna_project8k.py"), encoding="utf-8").read(), "anna_project8k", "exec"))

def _box(a, r, axis):
    c = np.cumsum(np.pad(a, [(r + 1, r) if i == axis else (0, 0) for i in range(a.ndim)]), axis=axis, dtype=np.float64)
    L = a.shape[axis]; hi = [slice(None)] * a.ndim; lo = [slice(None)] * a.ndim; hi[axis] = slice(2 * r + 1, 2 * r + 1 + L); lo[axis] = slice(0, L)
    return (c[tuple(hi)] - c[tuple(lo)]).astype(np.float32)
def _blur(a, r): return _box(_box(a, r, 0), r, 1)

def make_maps(par):
    f = par["front_eyes"]; pL = complex(*f["pupil_px_L"]); pR = complex(*f["pupil_px_R"])
    w1 = complex(f["mesh_eye_front_L"][0], -f["mesh_eye_front_L"][2]); w2 = complex(f["mesh_eye_front_R"][0], -f["mesh_eye_front_R"][2])
    A = (pL - pR) / (w1 - w2); B = pL - A * w1
    maps = {"front": sim_map(A, B)}
    for v in ("left", "right"):
        base = body_map(par["fits8k"][v], par["side_head_shift"][v]["dc_px"], par["side_head_shift"][v]["dr_px"]); R_ = par["side_reg2"][v]
        kc = np.array(R_["kc"]); kr = np.array(R_["kr"])
        def mf(u, zz, base=base, R_=R_, kc=kc, kr=kr):
            c0, r0 = base(u, zz)
            X = np.stack([np.ones_like(u), u - R_["uc"], zz - R_["zc"], (u - R_["uc"]) ** 2, (u - R_["uc"]) * (zz - R_["zc"]), (zz - R_["zc"]) ** 2], 1) * 100
            return (R_["cu"] + (c0 - R_["cu"]) * R_["sc"] + R_["dc"] + np.clip(X @ kc, -25, 25),
                    R_["cz"] + (r0 - R_["cz"]) * R_["sc"] + R_["dr"] + np.clip(X @ kr, -25, 25))
        maps[v] = mf
    return maps

def compose_skin(out_name="anna8k_skin_basecolor_p1", base_name="anna8k_skin_basecolor", Nt=4096, lowr=14):
    """Низкие частоты (тон) — смесь видов; высокие (поры, веснушки, края) — из одного вида, что смотрит прямее."""
    t0 = time.time(); par = json.load(open(os.path.join(T, "anna8k_align_params.json"), encoding="utf-8"))
    ob = bpy.data.objects["Anna8K_Body"]; rig = bpy.data.objects["Anna8K_Rig"]; bvh = bvh_rest(ob, rig)
    z = np.load(os.path.join(T, "_texels_skin.npz")); P, Nn, F, idx = z["P"], z["N"], z["F"], z["idx"]; n = len(idx)
    maps = make_maps(par)
    proj = {v: project_view(P, Nn, F, bvh, v, maps[v], reject=reject_light_hair) for v in ("front", "left", "right")}
    H2 = Nt // 2; ys, xs = np.divmod(idx, Nt); f2 = (ys // 2) * H2 + xs // 2
    lows = {}; highs = {}; W = {}
    for v, (rows, col, cs, bgw) in proj.items():
        c = np.zeros((n, 3), np.float32); c[rows] = col
        w = np.clip((cs - 0.25) / 0.35, 0, 1) * bgw * 3.0 if v == "front" else (np.clip((cs - 0.30) / 0.50, 0, 1) ** 2) * bgw
        wd = np.zeros(n, np.float32); wd[rows] = w; has = np.zeros(n, np.float32); has[rows] = bgw > 0.5
        num = np.zeros((H2 * H2, 3), np.float32); den = np.zeros(H2 * H2, np.float32); np.add.at(den, f2, has)
        for k in range(3): np.add.at(num[:, k], f2, c[:, k] * has)
        numb = np.stack([_blur(num[:, k].reshape(H2, H2), lowr) for k in range(3)], -1).reshape(-1, 3); denb = _blur(den.reshape(H2, H2), lowr).ravel()
        low = numb[f2] / np.maximum(denb[f2], 1e-6)[:, None]
        lows[v] = low; highs[v] = (c - low) * has[:, None]; W[v] = wd * has
    Sw = sum(W.values()); LOW = sum(lows[v] * W[v][:, None] for v in W) / np.maximum(Sw, 1e-6)[:, None]
    sel = {v: W[v] ** 6 for v in W}; Ss = sum(sel.values()); selb = {}
    for v in sel:
        s = sel[v] / np.maximum(Ss, 1e-12); num = np.zeros(H2 * H2, np.float32); den = np.zeros(H2 * H2, np.float32)
        np.add.at(num, f2, s); np.add.at(den, f2, 1)
        selb[v] = (_blur(num.reshape(H2, H2), 3) / np.maximum(_blur(den.reshape(H2, H2), 3), 1e-6)).ravel()[f2]
    St = sum(selb.values()); HIGH = sum(highs[v] * (selb[v] / np.maximum(St, 1e-6))[:, None] for v in highs)
    col = np.clip(LOW + HIGH, 0, 1); cover = np.clip(Sw / 0.3, 0, 1)
    base = bpy.data.images[base_name]; a = np.empty(Nt * Nt * 4, np.float32); base.pixels.foreach_get(a); a = a.reshape(-1, 4)
    a[idx, :3] = a[idx, :3] * (1 - cover[:, None]) + col * cover[:, None]
    im = bpy.data.images.get(out_name) or bpy.data.images.new(out_name, Nt, Nt, alpha=False)
    im.pixels.foreach_set(a.ravel()); im.update(); im.filepath_raw = os.path.join(T, out_name + ".png"); im.file_format = 'PNG'; im.save()
    print("compose_skin: %.0fs, fully covered %.3f" % (time.time() - t0, (cover > 0.99).mean())); return im
