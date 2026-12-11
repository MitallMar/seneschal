#!/usr/bin/env python3
"""Совмещение рисунков-видов с рендерами модели той же камерой (считается в облаке Claude).

Запуск:  python3 align_views.py config.json
Нужно:   pip install --break-system-packages mediapipe opencv-python-headless scipy
Конфиг — см. config_anna_B.json и config_artist_example.json. На каждый вид:
  dir        направление от центра к камере (модель смотрит в −Y): спереди [0,-1,0], её левый бок [1,0,0], 3/4 слева [0.7071,-0.7071,0], снизу [0,-0.766,-0.643]
  drawing    путь к рисунку
  ortho, center, res   камера рендера render_<вид>.png (ширина кадра, м; центр; пиксели) — по умолчанию из defaults
  mode       silhouette — рисунок нарисован сам по себе (виды B): подобие по контуру от ожидаемого масштаба;
             identity   — рисунок перерисован поверх нашего рендера (задание художнику): совпадает кадр
  landmarks  true — 478 точек MediaPipe (лицо анфас или 3/4): подобие по точкам + «тонкая пластина»
  flow       true — уточнение оптическим потоком по средним деталям (не для затылка)
  vertical_from  имя вида с точками: перенести его поправку по высоте (спереди → сзади)
  weight     усиление середины и мелочи (крупные планы — 3); tone — вес в тоне (крупные планы художника — 0: тон из основных видов)
  Кадр рисунка может быть не квадратным (крупный план 3:2): рендер квадратный той же ортокамерой, рисунок — его средняя полоса (mode identity);
  поток сравнивается только внутри полосы, маска гаснет к краям кадра рисунка (6 % ширины).
Выход в out_dir: B_<вид>_R<2res>.png, _mid<res>.png, _lo<res/2>.png, _mask<res>.png, M_*.npy, dfield_*.npy, ov_*.jpg,
                 report.json (цифры проверки), views.json (камеры видов — читает blender_tools.compose)
"""
import cv2, numpy as np, json, sys, os
from scipy.optimize import minimize
from scipy.interpolate import RBFInterpolator


def imread_any(path, flags):
    """cv2.imread не открывает пути с кириллицей на Windows — читаем через numpy."""
    buf = np.fromfile(path, dtype=np.uint8)
    return cv2.imdecode(buf, flags) if buf.size else None

cfg = json.load(open(sys.argv[1])); D0 = cfg.get("defaults", {})
OUT = cfg["out_dir"]; os.makedirs(OUT, exist_ok=True)
BG = np.array(cfg.get("bg_rgb", [164, 164, 164])[::-1], np.int16)

def P(v, k, dflt=None): return cfg["views"][v].get(k, D0.get(k, dflt))

def draw_mask(B, render_like=False):
    if render_like: return (B[:, :, 3] > 127).astype(np.uint8) if B.shape[2] == 4 else None
    d = np.abs(B[:, :, :3].astype(np.int16) - BG).sum(2); m = (d > 18).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n < 2: return np.ones(B.shape[:2], np.uint8)
    k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); m = (lab == k).astype(np.uint8)
    ff = m.copy(); cv2.floodFill(ff, None, (0, 0), 2); m[ff == 0] = 1
    return m

def contour(m):
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); return max(cs, key=len)[:, 0, :].astype(np.float64)

def sim_matrix(s, th, tx, ty): return np.array([[s * np.cos(th), -s * np.sin(th), tx], [s * np.sin(th), s * np.cos(th), ty]])

_det = None
def landmarks(img_bgr):
    """478 точек MediaPipe Face Landmarker (tasks API; в mediapipe ≥0.10.3x старого solutions нет)."""
    global _det
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    if _det is None:
        _det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=mpt.BaseOptions(model_asset_path=cfg["mediapipe_model"]), num_faces=1,
            min_face_detection_confidence=0.2, min_face_presence_confidence=0.2))
    H, W = img_bgr.shape[:2]; sm = cv2.resize(img_bgr[:, :, :3], (1024, int(1024 * H / W)), interpolation=cv2.INTER_AREA)
    r = _det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.cvtColor(sm, cv2.COLOR_BGR2RGB))))
    return np.array([[p.x * W, p.y * H] for p in r.face_landmarks[0]]) if r.face_landmarks else None

def band(g):   # средние детали: разность размытий 4 и 30 px, локальная нормировка (мелкую фактуру не сравниваем — она у рендера своя)
    g = g.astype(np.float32); d = cv2.GaussianBlur(g, (0, 0), 4) - cv2.GaussianBlur(g, (0, 0), 30)
    sd = np.sqrt(cv2.GaussianBlur(d * d, (0, 0), 40)) + 2; return np.clip(d / sd * 45 + 128, 0, 255).astype(np.uint8)

report = {}; Ms = {}; fits = {}; centers = {}; cams = {}
names = list(cfg["views"]); order = [v for v in names if P(v, "landmarks", False)] + [v for v in names if not P(v, "landmarks", False)]
for v in order:
    RES = int(P(v, "res", 2048)); OS = float(P(v, "ortho")); C = P(v, "center", [0, 0, 0.24]); PXM = RES / OS; MM = 1000 / PXM
    dirv = np.array(P(v, "dir"), float); dirv /= np.linalg.norm(dirv); level = abs(dirv[2]) < 0.1
    row_cut = min(RES, int((C[2] - cfg.get("cut_below_z", -1e9)) * PXM + RES / 2)) if level else RES
    yy, xx = np.mgrid[0:RES, 0:RES].astype(np.float32)
    R = imread_any(os.path.join(cfg["render_dir"], f"render_{v}.png"), cv2.IMREAD_UNCHANGED)
    if R.shape[0] != RES: raise SystemExit(f"{v}: render {R.shape[:2]} != res {RES}")
    Rm = (R[:, :, 3] > 127).astype(np.uint8) if R.shape[2] == 4 else np.ones((RES, RES), np.uint8)
    B = imread_any(P(v, "drawing"), cv2.IMREAD_COLOR); Bm = draw_mask(B); centers[v] = [B.shape[1] / 2, B.shape[0] / 2, 1]
    rep = {}
    if P(v, "mode", "silhouette") == "identity":
        s = RES / B.shape[1]; M = np.array([[s, 0, 0], [0, s, (RES - B.shape[0] * s) / 2]])
    else:
        cR = contour(Rm); cR = cR[cR[:, 1] < row_cut]
        f = 2048 / Bm.shape[1]; cB = contour(cv2.resize(Bm, (2048, int(Bm.shape[0] * f)), interpolation=cv2.INTER_NEAREST)) / f
        dt = cv2.distanceTransform((1 - Rm).astype(np.uint8), cv2.DIST_L2, 5) + cv2.distanceTransform(Rm, cv2.DIST_L2, 5)
        ex = float(P(v, "expected_px_per_m", 16000)); s0 = PXM / ex; ry0 = cR[:, 1].min(); btop = cB[:, 1].min()
        up = cB[cB[:, 1] < btop + 0.12 * ex]; rup = cR[cR[:, 1] < ry0 + 0.12 * PXM]
        def cost(p):
            s, th, tx, ty = p; c, sn = np.cos(th), np.sin(th)
            q = np.c_[s * (c * cB[:, 0] - sn * cB[:, 1]) + tx, s * (sn * cB[:, 0] + c * cB[:, 1]) + ty]; q = q[q[:, 1] < row_cut]
            if len(q) < 100: return 1e9
            return float(np.mean(np.minimum(dt[np.clip(q[:, 1], 0, RES - 1).astype(int), np.clip(q[:, 0], 0, RES - 1).astype(int)], 40)))
        r = minimize(cost, [s0, 0.0, rup[:, 0].mean() - up[:, 0].mean() * s0, ry0 - btop * s0], method="Powell", options=dict(xtol=1e-4, ftol=1e-4, maxiter=4000))
        M = sim_matrix(*r.x); Bw = cv2.warpAffine(Bm, M, (RES, RES), flags=cv2.INTER_NEAREST)
        a, b = Rm[:row_cut], Bw[:row_cut]; rep.update(sil_iou=float((a & b).sum() / max(1, (a | b).sum())), sil_contour_mm=float(r.fun * MM))
    fits[v] = M.copy(); rep["px_per_m"] = float(PXM / np.hypot(M[0, 0], M[1, 0]))
    d = np.zeros((RES, RES, 2), np.float32)
    if P(v, "landmarks", False):
        Rl = landmarks(R); Bl = landmarks(B)
        if Rl is not None and Bl is not None:
            s_ = Bl[:, 0] + 1j * Bl[:, 1]; d_ = Rl[:, 0] + 1j * Rl[:, 1]; (a, b), *_ = np.linalg.lstsq(np.c_[s_, np.ones_like(s_)], d_, rcond=None)
            Ml = np.array([[a.real, -a.imag, b.real], [a.imag, a.real, b.imag]])
            rep["vertical_shift_vs_first_fit_mm"] = float(((Ml[1] @ centers[v]) - (M[1] @ centers[v])) * MM)
            M = Ml; res = np.c_[Bl, np.ones(len(Bl))] @ M.T - Rl; rep["landmark_resid_mm"] = float(np.linalg.norm(res, axis=1).mean() * MM)
            c = Rl.mean(0); Rr = 1.6 * np.linalg.norm(Rl - c, axis=1).max(); ang = np.linspace(0, 2 * np.pi, 32, endpoint=False); ring = c + Rr * np.c_[np.cos(ang), np.sin(ang)]
            rbf = RBFInterpolator(np.vstack([Rl, ring]), np.vstack([res, np.zeros((32, 2))]), kernel="thin_plate_spline", smoothing=5.0, degree=1)
            g = np.linspace(0, RES, 129); GX, GY = np.meshgrid(g, g)
            d = cv2.resize(rbf(np.c_[GX.ravel(), GY.ravel()]).reshape(129, 129, 2).astype(np.float32), (RES, RES), interpolation=cv2.INTER_CUBIC)
            d *= np.clip((Rr - np.hypot(xx - c[0], yy - c[1])) / (0.35 * Rr), 0, 1)[:, :, None]     # за кольцом «тонкая пластина» растёт — гасим
        else: rep["landmarks"] = "not found"
    if P(v, "vertical_from", None):
        src = P(v, "vertical_from"); dy = (Ms[src][1] @ centers[src]) - (fits[src][1] @ centers[src]); M = M.copy(); M[1, 2] += dy; rep["vertical_fix_mm"] = float(dy * MM)
    Ms[v] = M

    def warp(img, df, size=RES, interp=cv2.INTER_LANCZOS4, border=cv2.BORDER_REPLICATE, bval=0):
        Mi = cv2.invertAffineTransform(M)
        if size != RES:
            k = size / RES; df = cv2.resize(df, (size, size), interpolation=cv2.INTER_LINEAR)
            y2, x2 = np.mgrid[0:size, 0:size].astype(np.float32); px = (x2 + 0.5) / k - 0.5; py = (y2 + 0.5) / k - 0.5
        else: px, py = xx, yy
        qx = px + df[:, :, 0]; qy = py + df[:, :, 1]
        return cv2.remap(img, (Mi[0, 0] * qx + Mi[0, 1] * qy + Mi[0, 2]).astype(np.float32), (Mi[1, 0] * qx + Mi[1, 1] * qy + Mi[1, 2]).astype(np.float32),
                         interp, borderMode=border, borderValue=bval)
    frame = cv2.warpAffine(np.ones(B.shape[:2], np.uint8), M, (RES, RES), flags=cv2.INTER_NEAREST, borderValue=0)   # кадр рисунка (у не квадратного — полоса)
    inner = cv2.erode(Rm & frame, np.ones((41, 41), np.uint8)); inner[row_cut:] = 0; m = inner.astype(bool)
    gR = band(cv2.cvtColor(R[:, :, :3], cv2.COLOR_BGR2GRAY))
    def ncc(img):
        gb = band(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)); x = gR[m].astype(np.float32); y = gb[m].astype(np.float32); x -= x.mean(); y -= y.mean()
        return float((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum() + 1e-9))
    rep["ncc_points"] = ncc(warp(B, d))
    if P(v, "flow", True):
        # DIS по средним деталям в обе стороны на половинном разрешении; только согласованные места с фактурой; сглаживание; предел 2 мм
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); h2 = RES // 2
        a1 = cv2.resize(gR, (h2, h2), interpolation=cv2.INTER_AREA); b1 = cv2.resize(band(cv2.cvtColor(warp(B, d), cv2.COLOR_BGR2GRAY)), (h2, h2), interpolation=cv2.INTER_AREA)
        ff = dis.calc(a1, b1, None); fb = dis.calc(b1, a1, None); y1, x1 = np.mgrid[0:h2, 0:h2].astype(np.float32)
        fbw = cv2.remap(fb, x1 + ff[:, :, 0], y1 + ff[:, :, 1], cv2.INTER_LINEAR); cons = np.hypot(ff[:, :, 0] + fbw[:, :, 0], ff[:, :, 1] + fbw[:, :, 1])
        tex = cv2.GaussianBlur(np.hypot(cv2.Sobel(a1.astype(np.float32), cv2.CV_32F, 1, 0), cv2.Sobel(a1.astype(np.float32), cv2.CV_32F, 0, 1)), (0, 0), 3)
        in1 = cv2.resize(inner, (h2, h2), interpolation=cv2.INTER_NEAREST)
        w = ((cons < 1.0) & (tex > np.percentile(tex[in1 > 0], 40)) & (np.hypot(ff[:, :, 0], ff[:, :, 1]) * 2 * MM < 4.0) & (in1 > 0)).astype(np.float32)
        ws = cv2.GaussianBlur(w, (0, 0), 12) + 1e-4
        fs = np.dstack([cv2.GaussianBlur(ff[:, :, k] * w, (0, 0), 12) / ws for k in range(2)]) * np.clip(ws / 0.15, 0, 1)[:, :, None]
        fs = cv2.resize(fs, (RES, RES), interpolation=cv2.INTER_LINEAR) * 2.0; mag = np.hypot(fs[:, :, 0], fs[:, :, 1]) * MM
        fs *= np.minimum(1, 2.0 / np.maximum(mag, 1e-6))[:, :, None]; fs *= cv2.GaussianBlur(inner.astype(np.float32), (0, 0), 20)[:, :, None]
        n2 = ncc(warp(B, d + fs)); rep.update(flow_reliable_pct=float(100 * w[in1 > 0].mean()), flow_mean_mm=float(mag[m].mean()), ncc_flow=n2)
        rep["flow_used"] = bool(n2 > rep["ncc_points"] + 0.02)
        if rep["flow_used"]: d = d + fs
    np.save(os.path.join(OUT, f"M_{v}.npy"), M); np.save(os.path.join(OUT, f"dfield_{v}.npy"), d)
    S2 = 2 * RES; full = warp(B, d, S2)
    mk = cv2.erode(warp((Bm * 255).astype(np.uint8), d, S2, cv2.INTER_LINEAR, cv2.BORDER_CONSTANT, 0), np.ones((13, 13), np.uint8))   # ~1 мм от края рисунка
    if R.shape[2] == 4: mk = np.minimum(mk, cv2.resize(cv2.erode(Rm * 255, np.ones((5, 5), np.uint8)), (S2, S2), interpolation=cv2.INTER_LINEAR))
    fr2 = cv2.warpAffine(np.ones(B.shape[:2], np.uint8), np.r_[M, [[0, 0, 1]]][:2] * [[2], [2]], (S2, S2), flags=cv2.INTER_NEAREST, borderValue=0)
    fade = np.clip(cv2.distanceTransform(cv2.copyMakeBorder(fr2, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0), cv2.DIST_L2, 5)[1:-1, 1:-1] / (0.06 * S2), 0, 1)
    mk = (mk.astype(np.float32) * fade).astype(np.uint8)   # к краю кадра рисунка вид гаснет (крупные планы 3:2 — верх и низ полосы)
    def mblur(sig_mm, out):   # размытие с маской: фон рисунка в тон не попадает
        sm = cv2.resize(full, (out, out), interpolation=cv2.INTER_AREA).astype(np.float32); mm = cv2.resize(mk, (out, out), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        s = sig_mm * out / (OS * 1000); num = cv2.GaussianBlur(sm * mm[:, :, None], (0, 0), s); den = cv2.GaussianBlur(mm, (0, 0), s)[:, :, None] + 1e-4
        return np.clip(num / den, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, f"B_{v}_R{S2}.png"), full, [cv2.IMWRITE_PNG_COMPRESSION, 3])
    cv2.imwrite(os.path.join(OUT, f"B_{v}_mid{RES}.png"), mblur(2.0, RES)); cv2.imwrite(os.path.join(OUT, f"B_{v}_lo{RES // 2}.png"), mblur(12.0, RES // 2))
    cv2.imwrite(os.path.join(OUT, f"B_{v}_mask{RES}.png"), cv2.resize(mk, (RES, RES), interpolation=cv2.INTER_AREA))
    cv2.imwrite(os.path.join(OUT, f"ov_{v}.jpg"), cv2.addWeighted(R[:, :, :3], 0.5, warp(B, d), 0.5, 0), [cv2.IMWRITE_JPEG_QUALITY, 85])
    cams[v] = dict(dir=dirv.tolist(), ortho=OS, center=list(C), res=RES, weight=float(P(v, "weight", 1.0)), tone=float(P(v, "tone", 1.0)))
    report[v] = rep; print(v, json.dumps({k: (round(x, 3) if isinstance(x, float) else x) for k, x in rep.items()}, ensure_ascii=False))
json.dump(report, open(os.path.join(OUT, "report.json"), "w"), indent=1, ensure_ascii=False)
json.dump(cams, open(os.path.join(OUT, "views.json"), "w"), indent=1)
