import cv2, numpy as np, sys, os, json
src = sys.argv[1]; ref = sys.argv[2]; out = sys.argv[3]
os.makedirs(out, exist_ok=True)
names = sorted(os.listdir(src))
res = {}

def radial(gray):
    # спектр по центральному квадрату 2048
    h, w = gray.shape; s = 2048
    c = gray[h//2-s//2:h//2+s//2, w//2-s//2:w//2+s//2].astype(np.float32)
    c = c * np.outer(np.hanning(s), np.hanning(s)).astype(np.float32)
    F = np.abs(np.fft.fftshift(np.fft.fft2(c)))
    y, x = np.indices(F.shape); r = np.hypot(y-s//2, x-s//2) / (s//2)
    bins = np.linspace(0, 1, 21)
    prof = [float(np.log10(F[(r>=bins[i])&(r<bins[i+1])].mean()+1e-6)) for i in range(20)]
    return prof

for n in names:
    im = cv2.imread(os.path.join(src, n), cv2.IMREAD_UNCHANGED)
    h, w = im.shape[:2]; ch = im.shape[2] if im.ndim == 3 else 1
    bgr = im[:, :, :3]
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    d = {"size": [w, h], "channels": ch, "dtype": str(im.dtype)}
    # фон: по углам
    corners = np.concatenate([bgr[:50, :50].reshape(-1,3), bgr[:50, -50:].reshape(-1,3)])
    bgc = np.median(corners, 0)
    diff = np.abs(bgr.astype(np.int16) - bgc.astype(np.int16)).max(2)
    mask = (diff > 18).astype(np.uint8)
    if ch == 4:
        mask = (im[:, :, 3] > 128).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((9,9), np.uint8))
    ys, xs = np.where(mask > 0)
    d["bg"] = bgc.tolist()
    d["bbox"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    d["bbox_h"] = int(ys.max() - ys.min()); d["bbox_w"] = int(xs.max() - xs.min())
    # тест на апскейл: уменьшить в 2 и вернуть
    for k in (2, 3, 4):
        sm = cv2.resize(gray, (w//k, h//k), interpolation=cv2.INTER_AREA)
        up = cv2.resize(sm, (w, h), interpolation=cv2.INTER_LANCZOS4)
        m = mask > 0
        err = np.abs(gray.astype(np.int16) - up.astype(np.int16))[m]
        d[f"rt{k}_mae"] = round(float(err.mean()), 3)
        d[f"rt{k}_p99"] = float(np.percentile(err, 99))
    # энергия высоких частот (Лаплас) в маске
    lap = cv2.Laplacian(gray, cv2.CV_16S, ksize=3)
    d["lap_std"] = round(float(np.abs(lap)[mask > 0].std()), 2)
    d["spectrum"] = [round(v, 2) for v in radial(gray)]
    res[n] = d
    # превью и сравнение с видом 1254
    key = n.replace("Anna_Head_8K_", "Anna_")
    rp = os.path.join(ref, key)
    if os.path.exists(rp):
        r = cv2.imread(rp, cv2.IMREAD_COLOR)
        rh, rw = r.shape[:2]
        small = cv2.resize(bgr, (rw, rh), interpolation=cv2.INTER_AREA)
        g1 = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32)
        g2 = cv2.cvtColor(r, cv2.COLOR_BGR2GRAY).astype(np.float32)
        (dx, dy), resp = cv2.phaseCorrelate(g1, g2)
        d["ref_size"] = [rw, rh]; d["ref_shift_px"] = [round(dx, 1), round(dy, 1)]; d["ref_resp"] = round(resp, 3)
        d["ref_mae"] = round(float(np.abs(g1 - g2).mean()), 2)
        dd = cv2.absdiff(small, r)
        cv2.imwrite(os.path.join(out, "cmp_" + key.replace(".png", ".jpg")),
                    np.hstack([r, small, cv2.convertScaleAbs(dd, alpha=3)]), [cv2.IMWRITE_JPEG_QUALITY, 85])
    cv2.imwrite(os.path.join(out, "prev_" + n.replace(".png", ".jpg")),
                cv2.resize(bgr, (w//8, h//8), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(n, json.dumps({k: v for k, v in d.items() if k != "spectrum"}), flush=True)
json.dump(res, open(os.path.join(out, "report.json"), "w"), indent=1)
