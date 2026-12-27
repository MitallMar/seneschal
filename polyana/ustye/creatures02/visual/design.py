def torso_z(z):
    return 0.30 + 0.92 * (z - 0.30)


def torso_owner(p, a):
    k = float(smooth((p[1] / a.scale[1] + 0.17) / 0.54))
    return {"hips": k, "chest": 1.0 - k}


def tail_owner(p, a):
    if "tail_tip" not in a.bones:
        return "tail"
    mix = float(smooth(0.5 + (p[1] - a.home("tail_tip")[1]) / (0.105 * a.scale[1])))
    return {"tail": 1.0 - mix, "tail_tip": mix}


def torso(mesh, a):
    rows = [
        (-0.82, 0.255, 0.765, 1.155, 0.86), (-0.76, 0.435, 0.595, 1.315, 0.96),
        (-0.67, 0.585, 0.515, 1.435, 1.00), (-0.57, 0.665, 0.475, 1.505, 1.02),
        (-0.47, 0.722, 0.448, 1.545, 1.00), (-0.38, 0.742, 0.438, 1.562, 1.00),
        (-0.29, 0.733, 0.448, 1.550, 1.00), (-0.20, 0.708, 0.472, 1.552, 1.00),
        (-0.11, 0.670, 0.502, 1.556, 1.00), (-0.02, 0.632, 0.536, 1.552, 1.00),
        (0.07, 0.602, 0.566, 1.550, 1.00), (0.16, 0.588, 0.590, 1.560, 1.00),
        (0.25, 0.588, 0.608, 1.574, 0.99), (0.34, 0.606, 0.620, 1.596, 1.00),
        (0.43, 0.626, 0.627, 1.610, 1.02), (0.52, 0.636, 0.632, 1.616, 1.02),
        (0.61, 0.632, 0.636, 1.618, 1.00), (0.70, 0.608, 0.651, 1.612, 1.00),
        (0.79, 0.566, 0.671, 1.594, 0.99), (0.88, 0.492, 0.700, 1.562, 0.96),
        (0.96, 0.402, 0.742, 1.505, 0.95), (1.03, 0.300, 0.820, 1.415, 0.93),
        (1.085, 0.182, 0.960, 1.312, 0.88), (1.105, 0.098, 1.060, 1.246, 0.84)
    ]
    rings, tones = [], []
    theta = circle(48)
    top = np.cos(theta)
    sn = np.sin(theta)
    for j, row in enumerate(rows):
        y, w, lo, hi, val = row
        sh = np.exp(-((y + 0.30) / 0.58) ** 2)
        fold = 0.018 * np.sin(11.0 * y + 2.7 * theta + 0.6) + 0.010 * np.sin(17.0 * y - 4.0 * theta + 0.2)
        x = w * power(sn * (1.0 + fold), 0.90)
        x = x * (1.0 + 0.015 * np.sin(5.0 * theta + 11.0 * y) + 0.011 * np.cos(9.0 * theta - 8.0 * y))
        zc = (hi + lo) * 0.5
        hh = (hi - lo) * 0.5
        z = zc + hh * power(top, 0.95)
        z = z + 0.009 * np.cos(6.0 * theta + 8.0 * y) + 0.006 * np.sin(11.0 * theta - 4.0 * y)
        z = z + 0.016 * fold * (0.35 + 0.65 * top)
        groove = 0.035 + 0.060 * sh
        z = z - groove * np.exp(-30.0 * (1.0 - top))
        z = z - 0.010 * np.exp(-16.0 * (1.0 - top)) * np.sin(7.0 * y + 2.0 * theta)
        band = y + 0.036 * np.sin(2.0 * theta + 0.16) * np.cos(5.0 * y + 0.4) + 0.020 * np.sin(3.0 * theta - 1.2 * y + 0.3)
        rings.append(np.stack([x, band, z], 1) * a.scale)
        tones.append((0.905 + 0.122 * top + 0.031 * np.cos(3.0 * theta + 5.0 * y)) * val)
    skin = lambda p: torso_owner(p, a)
    start = a.scale * np.array([0.0, -0.856, torso_z(0.964)])
    end = a.scale * np.array([0.0, 1.128, torso_z(1.193)])
    mesh.loft("mantle", skin, "back", start, rings, end, tone=tones)
    tail_prof = [(0.08, 0.108), (0.23, 0.148), (0.36, 0.130), (0.42, 0.101), (0.48, 0.112),
                 (0.58, 0.097), (0.78, 0.070), (0.91, 0.042), (0.97, 0.021)]
    tstart = a.scale * np.array([0.0, 0.92, torso_z(1.176)])
    tend = a.scale * np.array([0.0, 1.26, torso_z(1.296)])
    tprof = [(tt, rr * a.scale[0], rr * a.scale[2] * 0.92) for tt, rr in tail_prof]
    mesh.sweep("tail", lambda p: tail_owner(p, a), "hide", tstart, tend, tprof, n=18, exponent=0.89)


def plate_rings(a):
    ts = [0.0, 0.055, 0.12, 0.20, 0.29, 0.39, 0.49, 0.59, 0.69, 0.78, 0.86, 0.92, 0.96, 1.0]
    ws = [0.785, 0.806, 0.821, 0.831, 0.837, 0.840, 0.840, 0.838, 0.836, 0.833, 0.830, 0.826, 0.822, 0.816]
    theta = circle(56)
    s = np.sin(theta)
    c = np.cos(theta)
    rings, tones = [], []
    for j, t in enumerate(ts):
        w = ws[j]
        yfront = -1.832 + 0.050 * t - 0.010 * smooth((t - 0.72) / 0.28)
        depth = 0.205 + 0.110 * np.sin(PI * t) + 0.020 * smooth(t / 0.35)
        ycen = yfront + depth * 0.5
        chip = (1.0 + 0.018 * np.sin(7.0 * theta + 5.0 * t + 0.8)
                + 0.011 * np.sin(13.0 * theta - 8.0 * t)
                + 0.007 * np.sin(23.0 * theta + 3.0 * t))
        xx = w * power(s, 0.78) * chip
        yy = ycen + depth * 0.5 * power(c, 0.48)
        yy = yy - 0.018 * (1.0 - (xx / w) ** 2) * np.maximum(0.0, -c)
        yy = yy + 0.005 * np.sin(5.0 * theta + 7.0 * t) * (0.35 + 0.65 * np.abs(c))
        yy = yy - 0.004 * t * np.sin(3.0 * theta + 2.0 * t)
        env = smooth((t - 0.55) / 0.45)
        lat = power(np.abs(s), 1.20)
        zz = 0.345 + 0.875 * t + 0.235 * (env ** 1.30) * lat
        rings.append(np.stack([xx, yy, zz], 1) * a.scale)
        tones.append(0.955 + 0.045 * np.cos(theta) + 0.026 * np.cos(4.0 * theta + 5.0 * t)
                     + 0.018 * np.sin(3.0 * theta - 2.0 * t))
    return rings, tones


def shield(mesh, a):
    rings, tones = plate_rings(a)
    top = a.scale * np.array([0.0, -1.688, 1.245])
    mesh.loft("plate", "wedge", "ivory", a.points["edge"], rings, top, tone=tones, priority=1.40)


def humps(mesh, a):
    th = circle(32)
    nodes = [0.0, 0.08, 0.18, 0.30, 0.43, 0.56, 0.70, 0.83, 0.93, 1.0]
    sxc = [0.470, 0.515, 0.545, 0.558, 0.566, 0.563, 0.550, 0.520, 0.486, 0.460]
    szc = [1.200, 1.290, 1.355, 1.390, 1.402, 1.386, 1.345, 1.295, 1.245, 1.200]
    srx = [0.085, 0.210, 0.295, 0.335, 0.350, 0.345, 0.325, 0.285, 0.205, 0.080]
    srz = [0.065, 0.165, 0.235, 0.283, 0.298, 0.280, 0.245, 0.195, 0.130, 0.060]
    ss = [0.06, 0.115, 0.18, 0.255, 0.335, 0.415, 0.495, 0.575, 0.655, 0.735, 0.81, 0.875, 0.93, 0.97]
    for side, letter in [(-1, "R"), (1, "L")]:
        if side > 0:
            y0, y1 = -0.955, 0.225
            xb, zb, rxm = 0.0, 0.012, 1.025
        else:
            y0, y1 = -0.915, 0.275
            xb, zb, rxm = -0.018, -0.004, 0.985
        rings, tones = [], []
        for s in ss:
            y_ring = y0 + (y1 - y0) * s
            cx = side * (float(np.interp(s, nodes, sxc)) + xb)
            cz = float(np.interp(s, nodes, szc)) + zb
            wx = float(np.interp(s, nodes, srx)) * rxm
            wz = float(np.interp(s, nodes, srz)) * (1.0 + 0.30 * zb)
            r_fac = 1.0 + 0.032 * np.sin(3.0 * th + 6.5 * s + 0.7) + 0.018 * np.cos(5.0 * th - 3.5 * s)
            xx = cx + wx * power(np.sin(th), 0.86) * r_fac
            zz = cz + wz * power(np.cos(th), 0.88) * (1.0 + 0.020 * np.sin(4.0 * th - 5.0 * s))
            yb = y_ring + 0.012 * np.sin(2.0 * th + 4.0 * s)
            rings.append(np.stack([xx, yb, zz], 1) * a.scale)
            tones.append(0.90 + 0.16 * np.cos(th) + 0.035 * np.cos(3.0 * th + 3.0 * s) + 0.020 * np.sin(5.0 * s + th))
        cx0 = side * (sxc[0] + xb)
        cx1 = side * (sxc[-1] + xb)
        start = a.scale * np.array([cx0, y0, szc[0] + zb])
        end = a.scale * np.array([cx1, y1, szc[-1] + zb])
        mesh.loft("hump." + letter, "chest", "back", start, rings, end, tone=tones, priority=1.20)


def neck(mesh, a):
    start = a.scale * np.array([0.0, -1.64, 1.055])
    end = a.scale * np.array([0.0, -0.64, 1.145])
    prof = [(0.04, 0.24, 0.18), (0.14, 0.36, 0.26), (0.28, 0.45, 0.32),
            (0.44, 0.51, 0.365), (0.60, 0.52, 0.395), (0.75, 0.48, 0.385),
            (0.88, 0.39, 0.34), (0.96, 0.28, 0.27)]
    mesh.sweep("plate.skull", "wedge", "hide", start, end, prof,
               hint=(0.0, 0.0, 1.0), n=30, exponent=0.94, priority=1.0)


def jaw(mesh, a):
    scale = a.scale
    pa = scale * np.array([0.0, -1.80, 0.31])
    pb = scale * np.array([0.0, -0.72, 0.735])
    mouth_prof = [(0.04, 0.080, 0.017, 0.0, -0.004), (0.12, 0.155, 0.023, 0.0, -0.005),
                  (0.26, 0.225, 0.028, 0.0, -0.004), (0.45, 0.265, 0.033, 0.0, -0.001),
                  (0.64, 0.255, 0.038, 0.0, 0.002), (0.80, 0.215, 0.043, 0.0, 0.006),
                  (0.93, 0.140, 0.037, 0.0, 0.002)]
    mouth_prof = [(tt, ww * scale[0], hh * scale[2], dx, dz * scale[2])
                  for tt, ww, hh, dx, dz in mouth_prof]
    mesh.sweep("mouth", "jaw", "mouth", pa, pb, mouth_prof, n=24)
    ma = scale * np.array([0.0, -1.805, 0.335])
    mb = scale * np.array([0.0, -0.78, 0.62])
    jaw_prof = [(0.05, 0.10, 0.025, 0.0, 0.0), (0.15, 0.19, 0.038, 0.0, -0.004),
                (0.30, 0.255, 0.060, 0.0, -0.008), (0.48, 0.295, 0.088, 0.0, -0.008),
                (0.66, 0.290, 0.120, 0.0, 0.0), (0.82, 0.245, 0.150, 0.0, 0.006),
                (0.95, 0.160, 0.128, 0.0, 0.010)]
    jaw_prof = [(tt, ww * scale[0], hh * scale[2], dx, dz * scale[2])
                for tt, ww, hh, dx, dz in jaw_prof]
    mesh.sweep("mandible", "jaw", "hide", ma, mb, jaw_prof, n=26, exponent=0.875)


def throat(mesh, a):
    start = a.scale * np.array([0.0, -1.50, 0.70])
    end = a.scale * np.array([0.0, -0.76, 0.82])
    prof = [(0.08, 0.20, 0.16), (0.22, 0.27, 0.20), (0.40, 0.31, 0.22),
            (0.58, 0.32, 0.22), (0.76, 0.30, 0.21), (0.90, 0.26, 0.20)]
    mesh.sweep("plate.throat", "wedge", "mouth", start, end, prof,
               hint=(0.0, 0.0, 1.0), n=24, exponent=0.92, priority=0.9)


def sculpt(mesh, a):
    torso(mesh, a)
    for k in a.limbs:
        leg(mesh, a, k)
    shield(mesh, a)
    humps(mesh, a)
    neck(mesh, a)
    jaw(mesh, a)
    throat(mesh, a)


def push_foot(tick, prog, count, groups, cohort, c, initial, shift_y, lift, ease):
    N = len(tick)
    wx = np.full(N, float(initial[0]))
    wy = np.full(N, float(initial[1]))
    wz = np.full(N, float(initial[2]))
    planted = np.ones(N, dtype=bool)
    total = count // groups
    for j in range(total):
        st = float(j * groups + cohort)
        start_frac = 0.0 if j == 0 else ramp(st - (groups - 1) * 0.5, count, ease)
        next_frac = 1.0 if j == total - 1 else ramp(st + 1.0 + (groups - 1) * 0.5, count, ease)
        w0x = float(initial[0]) if j == 0 else float(c[0])
        w0y = float(initial[1]) if j == 0 else float(c[1]) + shift_y * start_frac
        w0z = float(initial[2]) if j == 0 else float(c[2])
        w1x = float(c[0])
        w1y = float(c[1]) + shift_y * next_frac
        w1z = float(c[2])
        vv = np.clip(tick - st, 0.0, 1.0)
        s = smooth(vv)
        inside = (tick >= st - 1e-12) & (tick <= st + 1.0 + 1e-12)
        xj = w0x + (w1x - w0x) * s
        yj = w0y + (w1y - w0y) * s
        zj = w0z + (w1z - w0z) * s + lift * np.sin(PI * vv) ** 2
        wx = np.where(inside, xj, wx)
        wy = np.where(inside, yj, wy)
        wz = np.where(inside, zj, wz)
        moving = inside & (vv > 1e-8) & (vv < 1.0 - 1e-8)
        planted = planted & (~moving)
        after = tick > st + 1.0 + 1e-12
        wx = np.where(after, w1x, wx)
        wy = np.where(after, w1y, wy)
        wz = np.where(after, w1z, wz)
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
    on = {}
    for k, limb in a.limbs.items():
        base, elbow, ankle, sole, pole, side, lengths, row, cohort = limb
        first = k[1:] == "1"
        initial = sole.copy()
        if first:
            initial[0] = sole[0] + l["spread"] * scale[0] * side
        delta, planted = push_foot(tick, prog, count, 2, int(cohort), sole, initial,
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


def finish(chart, look, u, v, col, height, rough, ao):
    kind = chart["kind"]
    label = chart["label"]
    col = col.copy()
    height = height.copy()
    rough = rough.copy()
    ao = ao.copy()
    tau = 2.0 * PI
    if kind == "ivory":
        ivory = rgb(look["ivory"])
        edge = rgb(look["edge"])
        root = rgb(look["root"])
        streak = np.exp(-4.5 * (1.0 + np.cos(tau * (u * 6.0 + v * 0.35 + 0.14 * np.sin(tau * (v * 1.3 + u * 2.0))
                                                      + 0.06 * np.sin(v * 17.0)))))
        lam = np.exp(-4.5 * (1.0 + np.cos(tau * (v * 4.2 + 0.16 * np.sin(tau * u * 1.5 + 0.4)
                                                + 0.07 * np.sin(u * 19.0 + v * 3.0)))))
        diag = np.exp(-6.0 * (1.0 + np.cos(tau * (u * 4.0 - v * 2.6 + 0.18 * np.sin(v * 8.0 + u * 7.0)))))
        cross = np.exp(-7.0 * (1.0 + np.cos(tau * (u * 8.0 + v * 3.5 + 0.25 * np.sin(u * 11.0 - v * 4.0)))))
        du = np.minimum(np.abs(u - 0.25), np.abs(u - 0.75))
        side = np.exp(-((du / 0.055) ** 2)) * (0.55 + 0.45 * np.sin(tau * (v * 8.0 + u * 5.0) + 0.7))
        low = np.exp(-((v - 0.045) / 0.060) ** 2)
        rim = np.exp(-((v - 0.950) / 0.050) ** 2)
        chips = (0.82 * side + low * (0.55 + 0.45 * np.sin(tau * (u * 13.0 + v * 7.0)))
                 + 0.62 * rim * (0.50 + 0.50 * np.cos(tau * (u * 10.0 - v * 5.0))))
        chips = np.clip(chips, 0.0, 1.0)
        dark = np.clip(0.24 * lam + 0.28 * diag + 0.16 * streak + 0.14 * cross + 0.12 * chips, 0.0, 1.0)
        col = mix(col, root, dark)
        col = mix(col, ivory, 0.26 * np.clip(1.0 - 0.55 * lam - 0.60 * diag - 0.40 * cross, 0.0, 1.0))
        col = mix(col, edge, np.clip(0.40 * chips + 0.16 * side + 0.10 * low, 0.0, 1.0))
        height = height + 0.14 * diag + 0.10 * streak - 0.34 * chips + 0.06 * lam - 0.08 * cross
        rough = rough + 0.10 * chips + 0.04 * diag - 0.05 * streak
        ao = ao - 0.12 * chips - 0.05 * diag - 0.03 * lam
    else:
        shadow = rgb(look["shadow"])
        back = rgb(look["back"])
        edge = rgb(look["edge"])
        if label.startswith("hump"):
            wob = 0.20 * np.sin(tau * (u * 1.3 + v * 0.9 + 0.3)) + 0.09 * np.sin(tau * (u * 2.6 - v * 1.1))
            folds = np.exp(-5.8 * (1.0 + np.cos(tau * (v * 6.2 + wob))))
            crease = np.exp(-7.0 * (1.0 + np.cos(tau * (u * 3.0 + v * 1.5 + 0.22 * np.sin(v * 8.0 + u * 4.0)))))
            pebble = 0.5 + 0.5 * np.sin(u * 71.0 + v * 49.0) * np.sin(v * 67.0 - u * 37.0)
            col = mix(col, shadow, np.clip(0.44 * folds + 0.20 * crease + 0.05 * (1.0 - pebble), 0.0, 1.0))
            col = mix(col, back, np.clip(0.18 * (1.0 - folds) + 0.08 * pebble, 0.0, 1.0))
            col = mix(col, edge, np.clip(0.045 * (1.0 - folds) + 0.04 * pebble, 0.0, 1.0))
            height = height - 0.36 * folds - 0.15 * crease + 0.045 * pebble
            rough = rough + 0.055 * folds + 0.035 * crease + 0.02 * pebble
            ao = ao - 0.12 * folds - 0.05 * crease - 0.02 * pebble
        elif label == "mantle":
            d = np.minimum(u, 1.0 - u)
            groove = np.exp(-70.0 * d * d)
            flank = np.exp(-5.5 * (1.0 + np.cos(tau * (u * 4.0 + v * 2.4 + 0.18 * np.sin(v * 7.0 + u * 3.0)))))
            streak = np.exp(-6.0 * (1.0 + np.cos(tau * (u * 9.0 - v * 0.8 + 0.14 * np.sin(v * 11.0)))))
            col = mix(col, shadow, np.clip(0.34 * groove + 0.20 * flank + 0.10 * streak, 0.0, 1.0))
            col = mix(col, back, np.clip(0.10 * flank + 0.06 * (1.0 - groove), 0.0, 1.0))
            height = height - 0.20 * groove - 0.16 * flank - 0.06 * streak
            rough = rough + 0.04 * groove + 0.035 * flank
            ao = ao - 0.09 * groove - 0.065 * flank - 0.025 * streak
        elif label.startswith("shoulder.") or label.startswith("forearm."):
            wob = 0.14 * np.sin(tau * (u * 1.2 + v * 0.7 + 0.2))
            folds = np.exp(-5.8 * (1.0 + np.cos(tau * (v * 7.2 + wob))))
            brawn = np.exp(-4.8 * (1.0 + np.cos(tau * (u * 1.0 + v * 0.8 + 0.28 * np.sin(v * 5.0)))))
            col = mix(col, shadow, np.clip(0.33 * folds + 0.15 * brawn, 0.0, 1.0))
            col = mix(col, back, np.clip(0.14 * (1.0 - folds) + 0.05 * np.sin(tau * (u * 2.0 + v * 5.0)), 0.0, 1.0))
            height = height - 0.30 * folds - 0.07 * brawn
            rough = rough + 0.045 * folds
            ao = ao - 0.10 * folds - 0.03 * brawn
        elif label.startswith("plate"):
            if kind == "mouth":
                col = col * 0.80
                rough = rough * 0.74
                ao = ao * 0.88
            else:
                folds = np.exp(-6.0 * (1.0 + np.cos(tau * (v * 7.0 + 0.20 * np.sin(tau * (u * 1.5 + v * 0.8))))))
                crease = np.exp(-7.0 * (1.0 + np.cos(tau * (u * 2.5 + v * 1.1 + 0.15 * np.sin(v * 6.0)))))
                col = mix(col, shadow, np.clip(0.34 * folds + 0.16 * crease, 0.0, 1.0))
                height = height - 0.26 * folds - 0.10 * crease
                ao = ao - 0.10 * folds - 0.04 * crease
        elif kind == "mouth":
            col = col * 0.82
            rough = rough * 0.76
            ao = ao * 0.90
        elif label.startswith("pad") or label.startswith("digit"):
            dust = 0.5 + 0.5 * np.sin(u * 31.0 + v * 23.0)
            col = mix(col, back, 0.06 + 0.07 * dust)
            height = height + 0.04 * dust
            rough = rough + 0.04 * dust
        elif kind == "nail":
            tip = np.clip(v, 0.0, 1.0)
            col = mix(col, edge, 0.10 * tip)
            rough = rough - 0.08 * tip
        elif label == "tail":
            folds = np.exp(-6.0 * (1.0 + np.cos(tau * (v * 5.5 + 0.20 * np.sin(tau * (u * 1.5 + v * 0.7))))))
            col = mix(col, shadow, np.clip(0.32 * folds, 0.0, 1.0))
            height = height - 0.26 * folds
            ao = ao - 0.09 * folds
    return np.clip(col, 0.0, 255.0), height, np.clip(rough, 0.0, 1.0), np.clip(ao, 0.0, 1.0)
