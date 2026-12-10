import cv2, numpy as np, sys, os
ref, mesh, out = sys.argv[1:4]
views = [("front", "01_Front"), ("left", "02_Left"), ("back", "03_Back"), ("right", "04_Right")]
N = 512
def amask(p):
    im = cv2.imread(p, cv2.IMREAD_COLOR)
    m = (np.abs(im.astype(np.int16) - 164).max(2) > 18).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    return cv2.resize(m * 255, (N, N), interpolation=cv2.INTER_AREA), im
rows = []
for mv, av in views:
    mm = cv2.imread(os.path.join(mesh, f"mesh_{mv}.png"), cv2.IMREAD_UNCHANGED)
    msk = ((mm[:, :, 3] > 128) * 255).astype(np.uint8)
    mrgb = mm[:, :, :3]
    res = {}
    for st in ("A", "B"):
        a, aim = amask(os.path.join(ref, f"Anna_{st}_{av}.png"))
        af = (a > 127).astype(np.float32)
        pad = np.zeros((N * 3, N * 3), np.float32); pad[N:2 * N, N:2 * N] = af
        best = (0, None)
        for s in np.arange(0.30, 1.20, 0.005):  # mesh px (1024) -> astra px (512)
            sz = int(round(1024 * s))
            t = (cv2.resize(msk, (sz, sz), interpolation=cv2.INTER_AREA) > 127).astype(np.float32)
            if sz >= 3 * N: continue
            cc = cv2.matchTemplate(pad, t, cv2.TM_CCORR)
            _, mx, _, loc = cv2.minMaxLoc(cc)
            iou = mx / (af.sum() + t.sum() - mx)
            if iou > best[0]: best = (iou, (s, loc[0] - N, loc[1] - N))
        res[st] = best
        print(mv, st, "IoU %.3f" % best[0], "scale %.3f shift %s" % (best[1][0], best[1][1:]))
    # наложение по набору B (лысый), контуры: голубой — Astra, красный — сетка
    s, dx, dy = res["B"][1]
    _, aim = amask(os.path.join(ref, f"Anna_B_{av}.png"))
    k = aim.shape[0] / N
    M = np.float32([[s * k, 0, dx * k], [0, s * k, dy * k]])
    W = aim.shape[1]
    mw = cv2.warpAffine(msk, M, (W, W)); rw = cv2.warpAffine(mrgb, M, (W, W))
    am = (np.abs(aim.astype(np.int16) - 164).max(2) > 18).astype(np.uint8) * 255
    ov = aim.copy()
    blend = cv2.addWeighted(aim, 0.5, rw, 0.5, 0)
    ov[mw > 0] = blend[mw > 0]
    for m_, col in ((am, (255, 200, 0)), (mw, (0, 0, 255))):
        cs, _ = cv2.findContours(m_, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(ov, cs, -1, col, 2)
    rows.append(cv2.resize(ov, (627, 627), interpolation=cv2.INTER_AREA))
cv2.imwrite(os.path.join(out, "mesh_overlay.jpg"), np.hstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
