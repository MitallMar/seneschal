def torso_owner(p, a):
    k = float(smooth((p[1] / a.scale[1] + 0.17) / 0.54))
    return {"hips": k, "chest": 1.0 - k}


def tail_owner(p, a):
    if "tail_tip" not in a.bones:
        return "tail"
    k = float(smooth(0.5 + (p[1] - a.home("tail_tip")[1]) / (0.105 * a.scale[1])))
    return {"tail": 1.0 - k, "tail_tip": k}


def torso(mesh, a):
    rows = [
        (-0.84, 0.27, 0.78, 1.18, 0.86), (-0.78, 0.415, 0.66, 1.30, 0.95),
        (-0.70, 0.54, 0.58, 1.39, 1.00), (-0.60, 0.635, 0.52, 1.44, 1.02),
        (-0.49, 0.695, 0.48, 1.47, 1.02), (-0.38, 0.725, 0.45, 1.48, 1.00),
        (-0.27, 0.738, 0.44, 1.49, 1.00), (-0.16, 0.732, 0.45, 1.49, 1.00),
        (-0.05, 0.715, 0.47, 1.48, 1.00), (0.06, 0.690, 0.49, 1.47, 1.00),
        (0.17, 0.665, 0.51, 1.46, 1.00), (0.28, 0.650, 0.53, 1.46, 1.00),
        (0.39, 0.645, 0.55, 1.47, 1.00), (0.50, 0.640, 0.57, 1.49, 1.01),
        (0.61, 0.620, 0.59, 1.52, 1.02), (0.72, 0.585, 0.61, 1.54, 1.02),
        (0.83, 0.520, 0.65, 1.53, 1.00), (0.93, 0.430, 0.71, 1.49, 0.98),
        (1.02, 0.320, 0.80, 1.42, 0.95), (1.08, 0.210, 0.90, 1.33, 0.91),
        (1.12, 0.095, 1.01, 1.25, 0.86)
    ]
    rings, tones = [], []
    theta = circle(56)
    top = np.cos(theta)
    sn = np.sin(theta)
    for j, row in enumerate(rows):
        y, w, lo, hi, val = row
        sh = np.exp(-((y + 0.28) / 0.62) ** 2)
        flow = (0.027 * np.sin(5.8 * theta + 0.90 * np.sin(2.1 * y + 0.4) + 0.85 * y + 0.6)
                + 0.016 * np.cos(9.6 * theta - 1.2 * y + 0.4 * np.sin(1.6 * y + 0.2))
                + 0.009 * np.sin(15.0 * theta + 2.4 * y + 0.5 * np.sin(3.1 * y)))
        x = w * power(sn, 0.93) * (1.0 + flow)
        zc = (hi + lo) * 0.5
        hh = (hi - lo) * 0.5
        z = zc + hh * power(top, 0.88) * (1.0 + 0.55 * flow)
        z = z + (0.010 * np.sin(5.0 * theta + 3.0 * y)
                 + 0.006 * np.cos(9.0 * theta - 2.0 * y)) * np.maximum(0.0, top + 0.3)
        z = z - (0.022 + 0.045 * sh) * np.exp(-36.0 * (1.0 - top))
        yband = y + 0.012 * np.sin(2.0 * theta + 0.7 * y) * np.sin(1.3 * y + 0.2)
        rings.append(np.stack([x, yband, z], 1) * a.scale)
        tones.append((0.88 + 0.15 * top + 0.045 * np.cos(4.0 * theta + 3.0 * y)
                      + 0.020 * np.sin(2.5 * y + 1.0)) * val)
    skin = lambda p: torso_owner(p, a)
    start = a.scale * np.array([0.0, -0.86, 0.99])
    end = a.scale * np.array([0.0, 1.14, 1.14])
    mesh.loft("mantle", skin, "back", start, rings, end, tone=tones)
    tail_prof = [(0.05, 0.105), (0.16, 0.145), (0.28, 0.138), (0.38, 0.112),
                 (0.46, 0.118), (0.58, 0.104), (0.76, 0.073), (0.90, 0.044),
                 (0.97, 0.024)]
    tstart = a.scale * np.array([0.0, 0.90, 1.28])
    tend = a.scale * np.array([0.0, 1.27, 1.50])
    tprof = [(tt, rr * a.scale[0], rr * a.scale[2] * 0.92) for tt, rr in tail_prof]
    mesh.sweep("tail", lambda p: tail_owner(p, a), "hide", tstart, tend, tprof,
               n=20, exponent=0.89)


def yoke_warp(j, t, theta, ring, center):
    fac = (0.050 * np.sin(4.2 * theta + 0.9 * np.sin(2.8 * t + 0.3) + 1.1 * t + 0.5)
           + 0.027 * np.cos(7.2 * theta - 1.2 * t + 0.4)
           + 0.014 * np.sin(11.0 * theta + 2.0 * t))
    out = ring + (ring - center) * fac[:, None]
    out[:, 2] = out[:, 2] - 0.018 * np.sin(PI * np.clip(t, 0.0, 1.0)) * np.exp(-18.0 * (1.0 - np.cos(theta)))
    return out


def yoke_owner(p, a):
    y = p[1] / a.scale[1]
    k = float(smooth((y + 1.18) / 0.68))
    return {"wedge": 1.0 - k, "chest": k}


def yoke(mesh, a):
    start = a.scale * np.array([0.0, -1.52, 0.99])
    end = a.scale * np.array([0.0, -0.48, 1.08])
    prof = [(0.030, 0.27, 0.115, 0.0, -0.025, 0.88),
            (0.090, 0.41, 0.175, 0.0, -0.005, 0.94),
            (0.190, 0.52, 0.215, 0.0, 0.005, 0.99),
            (0.330, 0.59, 0.238, 0.0, 0.012, 1.01),
            (0.490, 0.61, 0.242, 0.0, 0.012, 1.00),
            (0.650, 0.56, 0.230, 0.0, 0.006, 0.98),
            (0.800, 0.46, 0.200, 0.0, 0.000, 0.95),
            (0.910, 0.33, 0.155, 0.0, 0.000, 0.91),
            (0.970, 0.20, 0.100, 0.0, 0.000, 0.88)]
    prof = [(tt, ww * a.scale[0], hh * a.scale[2], dx, dz * a.scale[2], val)
            for tt, ww, hh, dx, dz, val in prof]
    mesh.sweep("plate.skull", lambda p: yoke_owner(p, a), "hide", start, end, prof,
               hint=(0.0, 0.0, 1.0), n=30, exponent=0.90, warp=yoke_warp, priority=0.85)


def plate_rings(a):
    ts = [0.0, 0.022, 0.055, 0.10, 0.16, 0.23, 0.31, 0.40, 0.49,
          0.58, 0.67, 0.76, 0.84, 0.90, 0.95, 0.982, 1.0]
    ws = [0.820, 0.834, 0.849, 0.863, 0.875, 0.884, 0.889, 0.892, 0.893,
          0.892, 0.890, 0.887, 0.883, 0.879, 0.876, 0.873, 0.870]
    theta = circle(64)
    s = np.sin(theta)
    c = np.cos(theta)
    rings, tones = [], []
    z0 = 0.345
    zspan = 0.865
    for j, t in enumerate(ts):
        w = ws[j]
        yf = -1.860 + 0.075 * t
        depth = 0.232 + 0.085 * np.sin(PI * t) ** 0.85 + 0.014 * t
        ycen = yf + depth * 0.5
        chip = (1.0 + 0.025 * np.sin(5.0 * theta + 3.0 * t + 0.8)
                + 0.016 * np.sin(9.0 * theta - 4.0 * t + 0.3)
                + 0.010 * np.sin(15.0 * theta + 5.0 * t)
                + 0.006 * np.sin(23.0 * theta - 7.0 * t + 0.2))
        xx = w * power(s, 0.82) * chip
        yy = ycen + depth * 0.5 * power(c, 0.52)
        env = smooth((t - 0.48) / 0.52)
        lat = power(np.abs(s), 1.30)
        corner = 0.124 * env * lat * (1.0 + 0.13 * np.sin(4.0 * theta + 3.0 * t)
                                      + 0.07 * np.cos(7.0 * theta - 5.0 * t))
        bottom_lift = 0.018 * (1.0 - t) * lat
        zz = z0 + zspan * t + corner + bottom_lift
        zz = zz + 0.011 * np.sin(6.0 * theta + 4.0 * t + 0.5) * (0.25 + 0.75 * np.abs(s))
        zz = zz + 0.009 * np.sin(11.0 * theta - 3.0 * t)
        zz = zz + 0.010 * np.sin(9.0 * theta - 8.0 * t + 1.4) * env * lat
        rings.append(np.stack([xx, yy, zz], 1) * a.scale)
        tones.append(0.985 + 0.025 * np.cos(theta) + 0.016 * np.sin(3.0 * t + 0.6 * theta))
    return rings, tones


def shield(mesh, a):
    rings, tones = plate_rings(a)
    start = a.scale * np.array([0.0, -1.855, 0.325])
    end = a.scale * np.array([0.0, -1.662, 1.215])
    mesh.loft("plate", "wedge", "ivory", start, rings, end, tone=tones, priority=1.45)


def humps(mesh, a):
    th = circle(44)
    nodes = [0.0, 0.07, 0.15, 0.24, 0.34, 0.44, 0.54, 0.64, 0.74, 0.83, 0.91, 0.965, 1.0]
    ss = [0.0, 0.05, 0.11, 0.18, 0.26, 0.35, 0.44, 0.53, 0.62, 0.71, 0.79, 0.86, 0.92, 0.97, 1.0]
    r_cx = [-0.420, -0.455, -0.485, -0.515, -0.540, -0.555, -0.560, -0.555, -0.545, -0.530, -0.505, -0.475, -0.405]
    r_cz = [1.120, 1.150, 1.210, 1.280, 1.335, 1.365, 1.372, 1.365, 1.340, 1.300, 1.245, 1.175, 1.100]
    r_rx = [0.140, 0.210, 0.285, 0.350, 0.400, 0.430, 0.440, 0.435, 0.415, 0.380, 0.320, 0.225, 0.150]
    r_rz = [0.100, 0.145, 0.190, 0.230, 0.260, 0.275, 0.278, 0.270, 0.255, 0.230, 0.190, 0.135, 0.090]
    l_cx = [0.450, 0.475, 0.505, 0.535, 0.555, 0.568, 0.573, 0.568, 0.555, 0.535, 0.510, 0.480, 0.445]
    l_cz = [1.150, 1.190, 1.255, 1.320, 1.370, 1.398, 1.405, 1.395, 1.370, 1.330, 1.275, 1.200, 1.100]
    l_rx = [0.150, 0.220, 0.300, 0.375, 0.430, 0.455, 0.462, 0.452, 0.430, 0.390, 0.325, 0.235, 0.150]
    l_rz = [0.100, 0.145, 0.200, 0.240, 0.262, 0.275, 0.279, 0.273, 0.258, 0.232, 0.192, 0.135, 0.090]
    for side, letter in [(-1, "R"), (1, "L")]:
        if side < 0:
            y0, y1 = -1.42, 0.30
            cx_n, cz_n, rx_n, rz_n = r_cx, r_cz, r_rx, r_rz
        else:
            y0, y1 = -1.38, 0.58
            cx_n, cz_n, rx_n, rz_n = l_cx, l_cz, l_rx, l_rz
        rings, tones = [], []
        for s in ss:
            cx = float(np.interp(s, nodes, cx_n))
            cz = float(np.interp(s, nodes, cz_n))
            rx = float(np.interp(s, nodes, rx_n))
            rz = float(np.interp(s, nodes, rz_n))
            yo = y0 + (y1 - y0) * s
            fac = (1.0 + 0.040 * np.sin(5.8 * th + 0.95 * np.sin(3.2 * s + 0.4) + 1.10 * s + 0.3)
                   + 0.021 * np.cos(9.8 * th - 1.5 * s + 0.5 * np.sin(2.4 * s + 0.8))
                   + 0.010 * np.sin(15.0 * th + 2.6 * s + 0.6))
            xx = cx + rx * power(np.sin(th), 0.90) * fac
            zz = cz + rz * power(np.cos(th), 0.92) * fac
            yy = yo + 0.018 * np.sin(2.0 * th + 1.4 * s + 0.5 * side) + 0.010 * np.sin(5.0 * th - 2.0 * s)
            rings.append(np.stack([xx, yy, zz], 1) * a.scale)
            tones.append(0.93 + 0.12 * power(np.cos(th), 1.5) + 0.04 * np.cos(3.0 * th + 2.0 * s)
                         + 0.025 * np.sin(4.0 * s))
        cx0 = float(np.interp(0.0, nodes, cx_n))
        cx1 = float(np.interp(1.0, nodes, cx_n))
        cz0 = float(np.interp(0.0, nodes, cz_n))
        cz1 = float(np.interp(1.0, nodes, cz_n))
        start = a.scale * np.array([cx0, y0 - 0.05, cz0])
        end = a.scale * np.array([cx1, y1 + 0.05, cz1])
        mesh.loft("hump." + letter, "chest", "back", start, rings, end, tone=tones, priority=1.25)


def jaw(mesh, a):
    scale = a.scale
    pa = scale * np.array([0.0, -1.60, 0.365])
    pb = scale * np.array([0.0, -0.56, 0.730])
    mouth_prof = [(0.04, 0.070, 0.015, 0.0, -0.004), (0.14, 0.150, 0.022, 0.0, -0.006),
                  (0.30, 0.230, 0.030, 0.0, -0.006), (0.50, 0.280, 0.036, 0.0, 0.000),
                  (0.70, 0.260, 0.042, 0.0, 0.004), (0.86, 0.180, 0.036, 0.0, 0.004),
                  (0.95, 0.100, 0.024, 0.0, 0.000)]
    mouth_prof = [(tt, ww * scale[0], hh * scale[2], dx, dz * scale[2])
                  for tt, ww, hh, dx, dz in mouth_prof]
    mesh.sweep("mouth", "jaw", "mouth", pa, pb, mouth_prof, n=26)
    ma = scale * np.array([0.0, -1.62, 0.315])
    mb = scale * np.array([0.0, -0.60, 0.630])
    jaw_prof = [(0.05, 0.090, 0.028, 0.0, 0.000), (0.15, 0.180, 0.048, 0.0, -0.006),
                (0.30, 0.260, 0.075, 0.0, -0.012), (0.48, 0.320, 0.105, 0.0, -0.010),
                (0.66, 0.320, 0.135, 0.0, 0.000), (0.82, 0.270, 0.160, 0.0, 0.008),
                (0.95, 0.160, 0.130, 0.0, 0.006)]
    jaw_prof = [(tt, ww * scale[0], hh * scale[2], dx, dz * scale[2])
                for tt, ww, hh, dx, dz in jaw_prof]
    mesh.sweep("mandible", "jaw", "hide", ma, mb, jaw_prof, n=28, exponent=0.875)


def limb_warp(j, t, theta, ring, center, amp, twist, seed):
    fac = (np.sin(5.4 * theta + twist * t + 0.9 * np.sin(2.7 * t + seed) + 0.4)
           + 0.55 * np.sin(9.0 * theta - 0.75 * twist * t + seed + 0.5 * np.sin(1.9 * t + 0.3))
           + 0.32 * np.sin(13.5 * theta + 1.55 * twist * t + 0.8))
    return ring + (ring - center) * (amp * fac)[:, None]


def foot_pad(mesh, label, owner, kind, d, x0, x1, y0, y1, w, h, top, seed):
    t = circle(26)
    rings, tones = [], []
    for f, r in [(0.02, 0.24), (0.08, 0.61), (0.18, 0.86), (0.36, 0.996),
                 (0.50, 1.0), (0.67, 0.96), (0.81, 0.80), (0.93, 0.52), (0.98, 0.283)]:
        xr = x0 + (x1 - x0) * f
        x = xr + w * r * power(np.sin(t), 0.83)
        wav = 1.0 + 0.045 * np.sin(3.0 * t + 2.2 * f + seed) * np.sin(PI * f) ** 0.7
        x = xr + (x - xr) * wav
        y = np.full_like(x, y0 + (y1 - y0) * f)
        neck = h * (1.0 + top * f)
        z = neck * (1.0 + power(np.cos(t), 0.72) * r)
        rings.append(d + np.stack([x, y, z], 1))
        tones.append((0.85 + 0.14 * np.cos(t) + 0.02 * np.sin(2.0 * t + 3.0 * f + seed))
                     * (0.97 + 0.05 * power(np.cos(t), 2.0)))
    mesh.loft(label, owner, kind, d + np.array([x0, y0, h]), rings,
              d + np.array([x1, y1, h * (1.0 + top)]), tone=tones, priority=0.92)


def limb(mesh, animal, k):
    base, elbow, ankle, sole, pole, side, lengths, row, cohort = animal.limbs[k]
    front = k[1:] == "1"
    size = animal.spec["size"]
    sx, sy, sz = animal.scale
    mult = 0.97 if front else 0.91
    rad = np.array(row["radius"]) * (0.65 * sx + 0.35 * sz) * (size["forearm"] if front else 1.0) * mult
    U, L, F = [name + "." + k for name in ("upper", "lower", "foot")]
    direction = unit(elbow - base)
    prof_u = [(0.025, 0.34), (0.075, 0.70), (0.140, 0.92), (0.230, 1.045),
              (0.330, 1.100), (0.430, 1.085), (0.530, 1.030), (0.630, 0.955),
              (0.730, 0.865), (0.820, 0.785), (0.900, 0.680), (0.960, 0.490),
              (0.992, 0.180)]
    warp_u = lambda j, t, theta, ring, center: limb_warp(j, t, theta, ring, center, 0.048, 1.5, 0.2 if front else 0.9)
    mesh.sweep("shoulder." + k, U, "hide", base - 0.88 * rad[0] * direction,
               elbow + 0.84 * rad[0] * direction,
               [(t, r * rad[0], r * rad[0] * 1.00, 0.0, 0.030 * np.sin(PI * t), 1.0)
                for t, r in prof_u], hint=(0.0, 1.0, 0.0), n=28, warp=warp_u, exponent=0.91)
    direction = unit(ankle - elbow)
    prof_l = [(0.018, 0.32), (0.060, 0.68), (0.130, 0.90), (0.210, 1.020),
              (0.300, 1.085), (0.380, 1.075), (0.470, 1.040), (0.560, 0.995),
              (0.650, 0.940), (0.740, 0.870), (0.820, 0.800), (0.880, 0.720),
              (0.930, 0.610), (0.970, 0.420), (0.992, 0.160)]
    warp_l = lambda j, t, theta, ring, center: limb_warp(j, t, theta, ring, center, 0.054, 1.8, 0.7 if front else 1.3)
    mesh.sweep("forearm." + k, L, "hide", elbow - 0.80 * rad[1] * direction,
               ankle + 0.42 * rad[1] * direction,
               [(t, r * rad[1], r * rad[1] * (1.05 if front else 0.92), 0.0, 0.022 * np.sin(PI * t), 1.0)
                for t, r in prof_l], hint=(0.0, 1.0, 0.0), n=28, warp=warp_l, exponent=0.89)
    fwm = 1.055 if front else 1.04
    flm = 1.14 if front else 1.08
    fhm = 1.10 if front else 1.06
    fw = row["foot"][0] * sx * fwm
    fl = row["foot"][1] * sy * flm
    fh = row["foot"][2] * sz * fhm
    foot_pad(mesh, "pad." + k, F, "hide", sole, 0.0, 0.0, -0.68 * fl, 1.16 * fl,
             fw, 0.62 * fh, 0.57, 0.4 + (2.0 if front else 5.0))
    count = 4 if front else 3
    for i, f in enumerate(np.linspace(-1.0, 1.0, count)):
        x = 0.735 * f * fw
        y = (-1.12 + 0.15 * f * f) * fl
        w = fw * (0.285 if front else 0.360)
        foot_pad(mesh, "digit." + k + "." + str(i), F, "hide", sole, x, x * 0.62,
                 y, -0.055 * fl, w, 0.39 * fh, 0.36,
                 1.7 + 0.9 * i + (2.0 if front else 5.0))
        mesh.oval("nail." + k + "." + str(i), F, "nail",
                  sole + np.array([x * 0.93, y + 0.045 * fl, 0.365 * fh]),
                  (w * 0.62, 0.135 * fl, 0.195 * fh), n=12, m=7, exponent=0.82, priority=0.93)
    if not front:
        mesh.oval("heel." + k, F, "hide", ankle + np.array([0.0, 0.0, -0.050 * sz]),
                  (0.126 * sx, 0.138 * sy, 0.138 * sz), n=20, m=10, exponent=0.90, priority=0.90)


def sculpt(mesh, a):
    torso(mesh, a)
    for k in a.limbs:
        limb(mesh, a, k)
    shield(mesh, a)
    humps(mesh, a)
    yoke(mesh, a)
    jaw(mesh, a)


def push_steps(tick, prog, count, order, initial, c, shift_y, lift, ease):
    N = len(tick)
    wx = np.full(N, float(initial[0]))
    wy = np.full(N, float(initial[1]))
    wz = np.full(N, float(initial[2]))
    planted = np.ones(N, dtype=bool)
    gap = count // 2
    steps = [order, order + gap]
    prev_frac = 0.0
    for jn, st in enumerate(steps):
        st_f = float(st)
        if jn == len(steps) - 1:
            target_frac = 1.0
        else:
            mid = (st_f + 1.0 + float(st + gap)) * 0.5
            target_frac = float(ramp(mid, count, ease))
        w0x = float(initial[0]) if jn == 0 else float(c[0])
        w0y = float(c[1]) + shift_y * prev_frac
        w0z = float(c[2])
        w1x = float(c[0])
        w1y = float(c[1]) + shift_y * target_frac
        w1z = float(c[2])
        vv = np.clip(tick - st_f, 0.0, 1.0)
        sv = smooth(vv)
        inside = (tick >= st_f - 1e-12) & (tick <= st_f + 1.0 + 1e-12)
        xj = w0x + (w1x - w0x) * sv
        yj = w0y + (w1y - w0y) * sv
        zj = w0z + (w1z - w0z) * sv + lift * np.sin(PI * vv) ** 2
        wx = np.where(inside, xj, wx)
        wy = np.where(inside, yj, wy)
        wz = np.where(inside, zj, wz)
        moving = inside & (vv > 1e-8) & (vv < 1.0 - 1e-8)
        planted = planted & (~moving)
        after = tick > st_f + 1.0 + 1e-12
        wx = np.where(after, w1x, wx)
        wy = np.where(after, w1y, wy)
        wz = np.where(after, w1z, wz)
        prev_frac = target_frac
    delta = np.broadcast_to(np.eye(4), (N, 4, 4)).copy()
    delta[:, 0, 3] = wx - float(c[0])
    delta[:, 1, 3] = wy - prog * shift_y - float(c[1])
    delta[:, 2, 3] = wz - float(c[2])
    return delta, planted


def motion(a, name, stride):
    if name != "Push":
        return basic(a, name, stride)
    cfg = a.spec
    l = cfg["trigger"]
    scale = a.scale
    clip = cfg["clips"].get("Push", [cfg["action"]["frames"], "ready", "rest"])
    n, start, end = clip
    motion_cfg = cfg["travel"]["Push"]
    count = int(motion_cfg["swings"])
    advance = float(motion_cfg["advance"])
    lift = float(motion_cfg["rise"]) * scale[2]
    ease = float(motion_cfg["ease"])
    f = np.arange(n * stride + 1, dtype=float) / stride
    u = f / n
    tick = u * count
    prog = ramp(tick, count, ease)
    shift = np.array([0.0, -advance, 0.0])
    route = path(prog, shift, 0.0)
    yaw = u * 0.0
    eye = np.broadcast_to(np.eye(4), (len(f), 4, 4)).copy()
    ev = cfg["action"]["events"]
    brace = keys(f, [(0.0, 1.0), (float(ev["release"]), 1.0), (float(n), 0.0)])
    wind = keys(f, [(0.0, 0.0), (float(ev["set"]), 0.85), (float(ev["load"]), 0.0), (float(n), 0.0)])
    effort = keys(f, [(0.0, 0.0), (float(ev["set"]), 0.16), (float(ev["load"]), 0.55),
                      (float(ev["hit"]), 0.90), (float(ev["drive"]), 1.0), (float(ev["plant"]), 0.94),
                      (float(ev["release"]), 0.72), (float(ev["recover"]), 0.28),
                      (float(ev["clear"]), 0.07), (float(n), 0.0)])
    env = smooth(tick) * smooth(count - tick)
    roll = 0.055 * np.sin(PI * tick + 0.35) * env
    sway = 0.045 * np.sin(PI * tick + 0.55) * env
    bounce = 0.026 * np.sin(2.0 * PI * tick - 0.55) * env
    twist = 0.018 * np.sin(PI * tick + 0.20) * env
    ox = sway
    oy = 0.076 * brace + 0.040 * wind - 0.055 * effort
    oz = -0.058 * brace - 0.014 * effort + 0.020 * wind + bounce
    offset = np.stack((ox, oy, oz), 1) * scale
    hips = a.home("hips")
    hip_r = rotate(Y, -0.60 * roll) @ rotate(UP, -0.35 * roll) @ rotate(X, 0.02 * brace + 0.005 * effort)
    m = {"root": eye, "hips": pose(hip_r, hips, hips + offset)}
    spine = a.home("chest")
    chest_r = (rotate(X, 0.015 * brace - 0.007 * effort) @ rotate(Y, roll * 1.10)
               @ rotate(UP, roll * 0.42 + 0.70 * twist))
    m["chest"] = pose(chest_r, spine, apply(m["hips"], spine))
    pivot = a.home("wedge")
    head_r = (rotate(X, l["tilt"] * brace - 0.016 * effort) @ rotate(UP, twist)
              @ rotate(Y, roll * 0.34))
    m["wedge"] = pose(head_r, pivot, apply(m["chest"], pivot))
    jaw_pos = a.home("jaw")
    m["jaw"] = m["wedge"] @ pose(rotate(X, 0.008 * effort + 0.006 * twist), jaw_pos, jaw_pos)
    tail_pos = a.home("tail")
    tail_r = rotate(UP, 2.6 * roll + 0.8 * twist) @ rotate(X, -0.18 * brace + 0.05 * effort + 0.05 * bounce)
    m["tail"] = m["hips"] @ pose(tail_r, tail_pos, tail_pos)
    if "tail_tip" in a.bones:
        tip = a.home("tail_tip")
        m["tail_tip"] = m["tail"] @ pose(rotate(UP, 1.2 * roll), tip, tip)
    orders = {"L1": 0, "R2": 1, "R1": 2, "L2": 3}
    on = {}
    for k, limb_row in a.limbs.items():
        base, elbow, ankle, sole, pole, side, lengths, row, cohort = limb_row
        first = k[1:] == "1"
        initial = sole.copy()
        if first:
            initial[0] = sole[0] + l["spread"] * scale[0] * side
        delta, planted = push_steps(tick, prog, count, orders[k], initial, sole,
                                    float(shift[1]), lift, ease)
        on["foot." + k] = planted
        A = apply(m[row["parent"]], base)
        C = apply(delta, ankle)
        extra = np.array([side * 0.32, 0.0, -0.17]) if first else np.zeros(3)
        flex = pole + brace[:, None] * extra
        B = hinge(A, C, lengths[0], lengths[1], flex, row["flex"])
        rest_p = plane(base, elbow, ankle)
        p = plane(A, B, C)
        m["upper." + k] = segment(base, elbow, A, B, rest_p, p)
        m["lower." + k] = segment(elbow, ankle, B, C, rest_p, p)
        m["foot." + k] = delta
    return np.stack([m[bn] for bn in a.bones], 1), route, yaw, on


def hide_pass(chart, look, u, v, col, height, rough, ao):
    kind = chart["kind"]
    label = chart["label"]
    hide = rgb(look["hide"])
    back = rgb(look["back"])
    shadow = rgb(look["shadow"])
    edge = rgb(look["edge"])
    dry = back * 0.58 + edge * 0.42
    tau = 2.0 * PI
    limb_pat = label.startswith("shoulder.") or label.startswith("forearm.")
    hump_pat = label.startswith("hump")
    tail_pat = label.startswith("tail")
    soft = label.startswith("pad") or label.startswith("digit") or label.startswith("heel")
    yoke_pat = label.startswith("plate")
    if hump_pat:
        ku, amp_v, amp_w, twist = 9.2, 0.25, 0.15, 0.0
    elif limb_pat:
        ku, amp_v, amp_w, twist = 7.2, 0.23, 0.13, 0.55
    elif tail_pat:
        ku, amp_v, amp_w, twist = 5.2, 0.18, 0.11, 0.18
    elif soft:
        ku, amp_v, amp_w, twist = 4.6, 0.12, 0.08, 0.30
    elif yoke_pat:
        ku, amp_v, amp_w, twist = 7.0, 0.24, 0.14, 0.12
    else:
        ku, amp_v, amp_w, twist = 8.0, 0.24, 0.14, 0.12
    wob = (amp_v * np.sin(tau * (v * 1.35 + 0.17))
           + amp_w * np.sin(tau * (v * 3.10 + u * 0.65 + 0.29))
           + 0.040 * np.sin(37.0 * v + 17.0 * u + 0.6)
           + 0.045 * np.sin(tau * (v * 5.2 - u * 0.5 + 0.8))
           + 0.060 * np.sin(tau * (v * 0.6 + u * 1.2 + 0.3)))
    wave = tau * (u * ku + twist * v + wob)
    round1 = 0.5 + 0.5 * np.cos(wave)
    depthvar = 0.72 + 0.28 * np.sin(tau * (v * 2.4 + u * 1.8 + 0.25))
    groove = np.exp(-5.0 * (1.0 + np.cos(wave))) * depthvar
    wob2 = 0.18 * np.sin(tau * (v * 2.3 + u * 0.3 + 0.4)) + 0.09 * np.sin(41.0 * v - 15.0 * u + 0.2)
    wave2 = tau * (u * (ku * 2.15) + (twist * 2.0 + 0.16) * v + wob2)
    fine = np.exp(-5.8 * (1.0 + np.cos(wave2))) * (0.72 + 0.28 * np.sin(tau * (v * 4.3 + u * 2.6 + 0.1)))
    cos2 = np.cos(wave2)
    wave3 = tau * (u * (ku * 4.4) + (twist * 3.3 + 0.28) * v
                   + 0.17 * np.sin(tau * (v * 4.2 + u * 0.7)) + 0.07 * np.sin(53.0 * v - 23.0 * u + 0.5))
    micro = np.exp(-6.5 * (1.0 + np.cos(wave3)))
    cos3 = np.cos(wave3)
    cr = tau * (v * (3.6 if not soft else 4.4) + 0.38 * np.sin(tau * (u * 1.7 + v * 0.5 + 0.2))
                + 0.14 * np.sin(tau * (u * 3.3 - v * 0.7)))
    crease = np.exp(-6.5 * (1.0 + np.cos(cr)))
    peb = ((0.5 + 0.5 * np.sin(53.0 * u + 37.0 * v + 1.4 * np.sin(17.0 * v - 9.0 * u)))
           * (0.5 + 0.5 * np.sin(41.0 * v - 47.0 * u + 0.6)))
    pits = np.clip((peb - 0.72) / 0.16, 0.0, 1.0)
    if label == "mantle":
        spine = np.exp(-((np.minimum(u, 1.0 - u)) / 0.040) ** 2)
        groove = np.maximum(groove, 0.86 * spine)
    ridge_top = round1 ** 2
    val = 0.42 + 0.44 * round1 + 0.16 * cos2 + 0.08 * cos3 + 0.10 * peb
    val = np.clip(val + 0.05 * np.sin(tau * (v * 1.6 + u * 0.7)), 0.0, 1.0)
    cus = mix(shadow, hide, val)
    cus = mix(cus, back, np.clip(0.58 * (ridge_top ** 2) + 0.20 * np.maximum(cos2, 0.0)
                                 + 0.10 * np.maximum(cos3, 0.0) + 0.10 * peb, 0.0, 1.0))
    cus = mix(cus, shadow, np.clip(0.60 * groove + 0.40 * fine + 0.34 * micro + 0.28 * crease
                                   + 0.22 * pits, 0.0, 1.0))
    cus = mix(cus, dry, np.clip(0.26 * (ridge_top ** 3) + 0.06 * np.maximum(peb - 0.3, 0.0), 0.0, 1.0))
    if soft:
        cus = mix(cus, shadow, np.clip(0.12 + 0.10 * peb, 0.0, 1.0))
    if label.startswith("mandible"):
        cus = mix(cus, rgb(look["mouth"]), np.clip(0.26 + 0.06 * peb, 0.0, 1.0))
    if yoke_pat:
        cus = mix(cus, shadow, np.clip(0.12 + 0.05 * peb, 0.0, 1.0))
    col_out = 0.90 * cus + 0.10 * col
    hnew = (0.26 * (round1 - 0.5) + 0.10 * cos2 + 0.03 * cos3 - 0.94 * groove
            - 0.48 * fine - 0.34 * micro - 0.28 * crease + 0.055 * peb - 0.08 * pits
            - 0.025 * np.abs(np.sin(tau * (v * 0.7 + u * 0.4))))
    height_out = 0.12 * height + hnew
    rough_out = 0.15 * rough + 0.85 * (0.89 + 0.060 * groove + 0.045 * fine + 0.030 * micro
                                       - 0.030 * ridge_top + 0.030 * peb + 0.03 * pits)
    ao_out = 0.25 * ao + 0.75 * (0.97 - 0.26 * groove - 0.13 * fine - 0.06 * micro
                                 - 0.08 * crease + 0.02 * ridge_top - 0.05 * pits
                                 - 0.02 * np.maximum(0.0, -hnew))
    return (np.clip(col_out, 0.0, 255.0), height_out,
            np.clip(rough_out, 0.0, 1.0), np.clip(ao_out, 0.0, 1.0))


def plate_pass(chart, look, u, v, col, height, rough, ao):
    tau = 2.0 * PI
    ivory = rgb(look["ivory"])
    edge = rgb(look["edge"])
    root = rgb(look["root"])
    deep = root * 0.62
    du = np.abs(u - 0.5)
    front = np.clip((0.262 - du) / 0.060, 0.0, 1.0)
    front = front * front * (3.0 - 2.0 * front)
    q = (15.0 * (u - 0.5) + 0.52 * v + 0.22 * np.sin(tau * (v * 0.95 + u * 1.35))
         + 0.18 * np.sin(tau * (u * 2.1 + 0.2)) + 0.11 * np.sin(43.0 * v + 17.0 * u + 0.3)
         + 0.06 * np.sin(71.0 * v - 29.0 * u + 1.1))
    c1 = np.floor(q)
    f1 = q - c1
    h1 = np.sin(c1 * 12.9898 + 0.6) * 43758.5453
    h1 = h1 - np.floor(h1)
    off = 0.45 * np.sin(c1 * 2.71 + 0.8) + 0.28 * np.sin(c1 * 5.83 + 1.7) + 0.15 * np.cos(c1 * 9.1 + 0.3)
    q2 = (3.2 * v + 0.60 * np.sin(2.2 * u + c1 * 1.15 + 0.4) + 0.42 * c1 + off
          + 0.45 * (f1 - 0.5) + 0.10 * np.sin(23.0 * u + 17.0 * v + 0.5))
    c2 = np.floor(q2)
    f2 = q2 - c2
    hs = np.sin(c1 * 12.9898 + c2 * 78.233 + c1 * c2 * 0.37) * 43758.5453
    hs = hs - np.floor(hs)
    tilt_u = np.sin(c1 * 7.1 + c2 * 3.3 + 0.5)
    tilt_v = np.sin(c1 * 3.7 + c2 * 9.1 + 0.8)
    facet = ((f1 - 0.5) * 0.62 * tilt_u + (f2 - 0.5) * 0.72 * tilt_v
             + 0.58 * (hs - 0.5) + 0.18 * (1.0 - np.abs(2.0 * f1 - 1.0)))
    edge1 = np.minimum(f1, 1.0 - f1)
    cr1 = np.exp(-((edge1 / 0.032) ** 2)) * (0.68 + 0.32 * h1)
    cliff = np.exp(-((f2 / 0.042) ** 2)) * (0.35 + 0.65 * hs)
    lip2 = np.exp(-(((1.0 - f2) / 0.075) ** 2))
    q3 = 5.2 * v - 1.8 * (u - 0.5) + 0.45 * np.sin(c1 * 1.9 + 0.4) + 0.18 * np.sin(19.0 * u + 11.0 * v)
    c3 = np.floor(q3)
    f3 = q3 - c3
    edge3 = np.minimum(f3, 1.0 - f3)
    dline = np.exp(-((edge3 / 0.032) ** 2))
    sub = 3.0 * f1
    sf = sub - np.floor(sub)
    vg = np.exp(-((np.minimum(sf, 1.0 - sf) / 0.10) ** 2))
    stri2 = 0.5 + 0.5 * np.cos(tau * (7.0 * f1 + 0.28 * np.sin(tau * (v * 2.8 + 0.2))))
    n1 = 0.5 + 0.5 * np.sin(89.0 * u + 57.0 * v + 2.6 * np.sin(31.0 * u - 43.0 * v))
    n2 = 0.5 + 0.5 * np.sin(127.0 * v - 73.0 * u + 1.4)
    chip = np.clip((n1 * n2 - 0.18) / 0.25, 0.0, 1.0)
    grain = (0.10 * np.sin(67.0 * u + 43.0 * v + 2.4 * np.sin(23.0 * u - 31.0 * v))
             + 0.07 * np.sin(101.0 * u - 79.0 * v + 1.7) + 0.04 * np.sin(157.0 * u + 113.0 * v))
    fh = facet + 1.10 * grain + 0.05 * (vg - 0.5) - 0.10 * chip
    light = np.clip(0.50 + 0.58 * facet + 0.16 * (hs - 0.5) + 0.12 * (vg - 0.5)
                    + 0.08 * (stri2 - 0.5) + 0.10 * (n1 - 0.5), 0.0, 1.0)
    fcol = mix(root, ivory, np.clip(0.08 + 0.95 * light, 0.0, 1.0))
    zone = 0.5 + 0.5 * np.sin(tau * (u * 3.2 + 0.15 * np.sin(tau * (v * 0.9 + 0.3))))
    fcol = mix(fcol, root, np.clip(0.26 * np.maximum(0.44 - zone, 0.0) * 2.2 + 0.12 * (1.0 - n1), 0.0, 1.0))
    fcol = mix(fcol, root, np.clip(0.14 * vg + 0.10 * (0.5 - stri2), 0.0, 1.0))
    lip = (0.50 * lip2 * (0.35 + 0.65 * h1) + 0.36 * np.maximum(light - 0.60, 0.0)
           + 0.25 * chip * (0.4 + 0.6 * n1))
    fcol = mix(fcol, edge, np.clip(lip, 0.0, 1.0))
    crk = np.clip(0.68 * cr1 + 0.36 * cliff + 0.24 * dline, 0.0, 1.0)
    fcol = mix(fcol, root, 0.62 * crk)
    fcol = mix(fcol, deep, np.clip(0.40 * crk + 0.24 * np.maximum(-facet - 0.12, 0.0), 0.0, 1.0))
    border = (np.exp(-((v / 0.048) ** 2)) + np.exp(-(((1.0 - v) / 0.048) ** 2))) * 0.36
    sidew = np.exp(-(((du - 0.225) / 0.038) ** 2)) * 0.32
    edge_wear = np.clip(border + sidew, 0.0, 1.0) * (0.45 + 0.55 * n1)
    fcol = mix(fcol, edge, 0.46 * edge_wear)
    fcol = fcol * np.clip(0.86 + 0.18 * (hs - 0.5) + 0.08 * grain, 0.72, 1.12)[..., None]
    layer_ph = tau * (u * 9.0 + 0.35 * np.sin(tau * (v * 2.2 + 0.3)) + 0.16 * np.sin(53.0 * v + 3.0 * u)
                      + 0.10 * np.sin(91.0 * v - 5.0 * u))
    lay = 0.5 + 0.5 * np.cos(layer_ph)
    bcrack = np.exp(-6.0 * (1.0 + np.cos(layer_ph)))
    lam = np.exp(-6.4 * (1.0 + np.cos(tau * (v * 7.0 + 0.28 * np.sin(tau * u * 4.0 + 0.4)
                                             + 0.10 * np.sin(31.0 * u + 13.0 * v)))))
    bvar = 0.5 + 0.5 * np.cos(tau * (u * 2.0 + v * 1.4 + 0.19 * np.sin(19.0 * v)))
    bcol = mix(root, ivory, np.clip(0.14 + 0.42 * lay + 0.18 * bvar, 0.0, 1.0))
    bcol = mix(bcol, edge, np.clip(1.0 * np.maximum(lay - 0.58, 0.0) + 0.22 * lam, 0.0, 1.0))
    bcol = mix(bcol, root, np.clip(0.72 * bcrack + 0.40 * lam, 0.0, 1.0))
    bcol = mix(bcol, deep, np.clip(0.36 * bcrack + 0.28 * lam, 0.0, 1.0))
    bcol = bcol * np.clip(0.74 + 0.16 * bvar, 0.64, 1.05)[..., None]
    ft = front[..., None]
    pcol = fcol * ft + bcol * (1.0 - ft)
    col_out = 0.92 * pcol + 0.08 * col
    h_front = (1.55 * facet - 0.58 * cr1 - 0.36 * cliff - 0.22 * dline - 0.28 * vg
               + 0.06 * (stri2 - 0.5) + 0.08 * chip + 0.11 * grain)
    h_back = (0.54 * lay - 0.68 * bcrack - 0.44 * lam
              + 0.15 * np.sin(tau * (v * 8.0 + u * 2.0)))
    height_out = 0.10 * height + front * h_front + (1.0 - front) * h_back + 0.05 * grain
    rough_out = 0.20 * rough + 0.80 * (0.71 + 0.10 * (cr1 + cliff + dline + lam)
                                       + 0.05 * np.clip(grain, -1.0, 1.0)
                                       - 0.05 * np.clip(fh, -0.6, 0.6))
    ao_out = 0.30 * ao + 0.70 * (0.95 - 0.30 * (cr1 + cliff + dline + lam)
                                 - 0.08 * np.clip(-fh, 0.0, 1.0) + 0.02 * hs)
    return (np.clip(col_out, 0.0, 255.0), height_out,
            np.clip(rough_out, 0.0, 1.0), np.clip(ao_out, 0.0, 1.0))


def finish(chart, look, u, v, col, height, rough, ao):
    kind = chart["kind"]
    if kind == "ivory" or kind == "horn":
        return plate_pass(chart, look, u, v, col, height, rough, ao)
    tau = 2.0 * PI
    if kind == "mouth":
        m = rgb(look["mouth"])
        shade = 0.80 + 0.20 * (0.5 + 0.5 * np.sin(tau * (u * 2.0 + v * 3.0 + 0.2)))
        col_out = m * shade[..., None]
        height_out = 0.25 * height
        rough_out = 0.42 + 0.10 * shade
        ao_out = 0.74 + 0.10 * shade
        return (np.clip(col_out, 0.0, 255.0), height_out,
                np.clip(rough_out, 0.0, 1.0), np.clip(ao_out, 0.0, 1.0))
    if kind == "nail":
        base = rgb(look["nail"])
        tipc = rgb(look["edge"])
        dark = rgb(look["shadow"])
        tip = np.clip(v, 0.0, 1.0)
        wear = 0.5 + 0.5 * np.cos(tau * (u * 1.0 + 0.25 * np.sin(v * 4.0 + 0.4)))
        col_out = mix(base * 0.82, dark, 0.20 + 0.10 * (1.0 - tip))
        col_out = mix(col_out, tipc, np.clip(0.15 * tip + 0.08 * wear, 0.0, 1.0))
        height_out = 0.35 * height + 0.03 * wear
        rough_out = 0.56 + 0.08 * wear - 0.06 * tip
        ao_out = 0.88 + 0.04 * wear
        return (np.clip(col_out, 0.0, 255.0), height_out,
                np.clip(rough_out, 0.0, 1.0), np.clip(ao_out, 0.0, 1.0))
    return hide_pass(chart, look, u, v, col, height, rough, ao)
