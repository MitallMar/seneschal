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
        (-0.80, 0.24, 0.77, 1.15, 0.85), (-0.74, 0.44, 0.60, 1.33, 0.96),
        (-0.63, 0.58, 0.53, 1.47, 1.0), (-0.54, 0.650, 0.52, 1.54, 1.02),
        (-0.48, 0.683, 0.49, 1.56, 1.0), (-0.405, 0.71, 0.475, 1.582, 1.0),
        (-0.35, 0.687, 0.49, 1.566, 0.98), (-0.325, 0.651, 0.521, 1.531, 0.78),
        (-0.29, 0.666, 0.51, 1.55, 1.0), (-0.217, 0.676, 0.51, 1.58, 1.04),
        (-0.125, 0.63, 0.54, 1.568, 1.0), (-0.081, 0.591, 0.558, 1.537, 0.84),
        (-0.054, 0.592, 0.55, 1.545, 0.98), (0.035, 0.57, 0.566, 1.53, 1.0),
        (0.125, 0.515, 0.59, 1.516, 0.99), (0.175, 0.49, 0.611, 1.51, 0.91),
        (0.197, 0.455, 0.631, 1.49, 0.72), (0.225, 0.475, 0.606, 1.521, 0.97),
        (0.26, 0.471, 0.62, 1.55, 1.0), (0.286, 0.45, 0.63, 1.54, 0.81),
        (0.31, 0.459, 0.62, 1.57, 0.96), (0.35, 0.476, 0.615, 1.631, 1.03),
        (0.394, 0.48, 0.607, 1.645, 0.99), (0.419, 0.45, 0.627, 1.616, 0.78),
        (0.46, 0.49, 0.59, 1.662, 1.0), (0.525, 0.51, 0.57, 1.693, 1.03),
        (0.574, 0.503, 0.552, 1.681, 0.95), (0.598, 0.479, 0.571, 1.666, 0.81),
        (0.628, 0.508, 0.55, 1.699, 1.0), (0.702, 0.524, 0.546, 1.705, 1.03),
        (0.785, 0.513, 0.567, 1.68, 1.0), (0.883, 0.478, 0.598, 1.605, 0.92),
        (0.96, 0.41, 0.685, 1.504, 1.0), (1.03, 0.319, 0.839, 1.417, 0.99),
        (1.084, 0.20, 0.984, 1.333, 0.91), (1.102, 0.105, 1.07, 1.269, 0.86)
    ]
    rings, tones = [], []
    t = circle(44)
    for j, row in enumerate(rows):
        y, w, lo, hi, val = row
        top = np.cos(t)
        x = w * power(np.sin(t), 0.92) * (1.0 + 0.019 * np.sin(5 * t + y * 13.0) + 0.015 * np.cos(9 * t - y * 8.0))
        z = (hi + lo) * 0.5 + (hi - lo) * 0.5 * power(top, 0.951)
        z = z + 0.008 * np.cos(6 * t + 7.0 * y) + 0.006 * np.sin(11 * t + 3.0 * y)
        z = z - (0.017 + 0.012 * np.sin(6.0 * y)) * np.exp(-30.0 * (1.0 - top))
        zc = torso_z(z)
        band = y + 0.029 * np.sin(t * 2.0 + 0.16) * np.cos(y * 7.0) + 0.018 * np.sin(t * 3.0 - y * 2.0)
        rings.append(np.stack([x, band, zc], 1) * a.scale)
        tones.append((0.905 + 0.122 * top + 0.031 * np.cos(3 * t + y * 5.0)) * val)
    skin = lambda p: torso_owner(p, a)
    start = a.scale * np.array([0.0, -0.856, torso_z(0.964)])
    end = a.scale * np.array([0.0, 1.128, torso_z(1.193)])
    mesh.loft("mantle", skin, "back", start, rings, end, tone=tones)
    tail_prof = [(0.08, 0.098), (0.23, 0.137), (0.36, 0.121), (0.42, 0.095), (0.48, 0.108),
                 (0.58, 0.095), (0.78, 0.069), (0.91, 0.042), (0.97, 0.021)]
    tstart = a.scale * np.array([0.0, 0.92, torso_z(1.176)])
    tend = a.scale * np.array([0.0, 1.26, torso_z(1.296)])
    tprof = [(tt, rr * a.scale[0], rr * a.scale[2] * 0.92) for tt, rr in tail_prof]
    mesh.sweep("tail", lambda p: tail_owner(p, a), "hide", tstart, tend, tprof, n=18, exponent=0.89)


def plate_rings(a):
    ts = [0.0, 0.06, 0.14, 0.24, 0.36, 0.48, 0.60, 0.72, 0.82, 0.90, 0.96, 1.0]
    ws = [0.760, 0.783, 0.801, 0.811, 0.813, 0.808, 0.800, 0.790, 0.779, 0.768, 0.758, 0.748]
    n = 48
    theta = circle(n)
    rings, tones = [], []
    for j, t in enumerate(ts):
        w = ws[j]
        depth = 0.30 + 0.052 * np.sin(PI * t)
        yfront = -1.84 + 0.10 * t
        ycen = yfront + depth * 0.5
        xx = w * power(np.sin(theta), 0.82)
        xx = xx * (1.0 + 0.008 * np.sin(5.0 * theta + 3.0 * t))
        yy = ycen + depth * 0.5 * power(np.cos(theta), 0.58)
        yy = yy + 0.040 * (xx / w) ** 2
        yy = yy + 0.006 * np.sin(7.0 * theta - 4.0 * t)
        zz = 0.42 + 1.14 * t - 0.100 * (t ** 4) * (1.0 - (xx / w) ** 2)
        zz = zz + 0.004 * np.cos(5.0 * theta + 2.0 * t) * np.sin(PI * t)
        rings.append(np.stack([xx, yy, zz], 1) * a.scale)
        tones.append(0.94 + 0.055 * np.cos(theta) + 0.032 * np.cos(4.0 * theta + 5.0 * t))
    return rings, tones


def shield(mesh, a):
    rings, tones = plate_rings(a)
    top = a.scale * np.array([0.0, -1.47, 1.485])
    mesh.loft("plate", "wedge", "ivory", a.points["edge"], rings, top, tone=tones, priority=1.35)


def humps(mesh, a):
    for side, letter in [(-1, "R"), (1, "L")]:
        base = a.scale * np.array([side * 0.42, -0.34, 1.22])
        peak = a.scale * np.array([side * 0.48, -0.34, 1.72])
        prof = [(0.08, 0.14, 0.15), (0.22, 0.25, 0.25), (0.40, 0.295, 0.31),
                (0.58, 0.305, 0.33), (0.74, 0.285, 0.30), (0.87, 0.225, 0.23),
                (0.95, 0.13, 0.13)]
        mesh.sweep("hump." + letter, "chest", "back", base, peak, prof,
                   hint=(0.0, 1.0, 0.0), n=28, exponent=0.90, priority=1.15)


def neck(mesh, a):
    start = a.scale * np.array([0.0, -1.56, 1.10])
    end = a.scale * np.array([0.0, -0.68, 1.12])
    prof = [(0.06, 0.26, 0.25), (0.18, 0.38, 0.33), (0.34, 0.455, 0.375),
            (0.52, 0.47, 0.385), (0.68, 0.43, 0.37), (0.82, 0.36, 0.34),
            (0.93, 0.26, 0.29)]
    mesh.sweep("plate.skull", "wedge", "hide", start, end, prof,
               hint=(0.0, 0.0, 1.0), n=28, exponent=0.93, priority=1.0)


def jaw(mesh, a):
    scale = a.scale
    ma = scale * np.array([0.0, -1.80, 0.30])
    mb = scale * np.array([0.0, -0.72, 0.74])
    mouth_prof = [(0.04, 0.085, 0.022, 0.0, -0.004), (0.12, 0.165, 0.027, 0.0, -0.005),
                  (0.26, 0.235, 0.032, 0.0, -0.004), (0.45, 0.275, 0.038, 0.0, -0.001),
                  (0.64, 0.265, 0.044, 0.0, 0.002), (0.80, 0.220, 0.050, 0.0, 0.006),
                  (0.93, 0.140, 0.044, 0.0, 0.002)]
    mouth_prof = [(tt, ww * scale[0], hh * scale[2], dx, dz * scale[2])
                  for tt, ww, hh, dx, dz in mouth_prof]
    pa = scale * np.array([0.0, -1.805, 0.335])
    pb = scale * np.array([0.0, -0.78, 0.62])
    mesh.sweep("mouth", "jaw", "mouth", pa, pb, mouth_prof, n=24)
    jaw_prof = [(0.05, 0.10, 0.026, 0.0, 0.0), (0.15, 0.19, 0.040, 0.0, -0.004),
                (0.30, 0.255, 0.065, 0.0, -0.008), (0.48, 0.295, 0.095, 0.0, -0.008),
                (0.66, 0.290, 0.130, 0.0, 0.0), (0.82, 0.245, 0.160, 0.0, 0.006),
                (0.95, 0.160, 0.135, 0.0, 0.010)]
    jaw_prof = [(tt, ww * scale[0], hh * scale[2], dx, dz * scale[2])
                for tt, ww, hh, dx, dz in jaw_prof]
    mesh.sweep("mandible", "jaw", "hide", ma, mb, jaw_prof, n=26, exponent=0.875)


def throat(mesh, a):
    start = a.scale * np.array([0.0, -1.50, 0.70])
    end = a.scale * np.array([0.0, -0.76, 0.82])
    prof = [(0.08, 0.22, 0.19), (0.22, 0.29, 0.22), (0.40, 0.32, 0.24),
            (0.58, 0.32, 0.24), (0.76, 0.30, 0.23), (0.90, 0.26, 0.21)]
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
        sway = 0.18 * np.sin(tau * (v * 3.1 + u * 2.3))
        seams = np.exp(-6.5 * (1.0 + np.cos(tau * (u * 11.0 + v * 1.7 + sway))))
        fracture = np.exp(-5.5 * (1.0 + np.cos(tau * (u * 17.0 + v * 0.9 + 0.22 * np.sin(v * 6.0)))))
        cross = np.exp(-7.5 * (1.0 + np.cos(tau * (v * 5.0 + u * 0.7 + 0.13 * np.sin(u * 19.0)))))
        grain = np.sin(u * 91.0 + v * 43.0) * np.sin(v * 117.0 - u * 37.0)
        low = np.exp(-((v - 0.055) / 0.060) ** 2)
        rim = np.exp(-((v - 0.935) / 0.050) ** 2)
        chips = low * (0.50 + 0.50 * np.sin(u * 47.0 + v * 31.0))
        chips = chips + 0.55 * rim * (0.55 + 0.45 * np.sin(u * 53.0 - v * 37.0))
        chips = np.clip(chips, 0.0, 1.0)
        col = mix(col, root, np.clip(0.24 * seams + 0.20 * fracture + 0.16 * cross + 0.12 * chips, 0.0, 1.0))
        col = mix(col, edge, np.clip(0.34 * chips + 0.10 * low + 0.08 * rim, 0.0, 1.0))
        col = col + (ivory - col) * (0.10 * np.clip(1.0 - fracture - seams, 0.0, 1.0))[..., None]
        height = height + 0.15 * fracture - 0.32 * chips + 0.05 * grain + 0.07 * cross
        rough = rough + 0.10 * chips - 0.06 * np.clip(1.0 - fracture, 0.0, 1.0)
        ao = ao - 0.10 * chips - 0.04 * fracture - 0.03 * seams
    else:
        shadow = rgb(look["shadow"])
        back = rgb(look["back"])
        edge = rgb(look["edge"])
        if label.startswith("hump"):
            wob = 0.16 * np.sin(tau * (v * 1.4 + u * 2.0)) + 0.08 * np.sin(u * 17.0 + v * 9.0)
            folds = np.exp(-6.5 * (1.0 + np.cos(tau * (v * 7.5 + wob))))
            ridge = np.exp(-8.0 * (1.0 + np.cos(tau * (v * 7.5 + wob) + PI)))
            pebble = 0.5 + 0.5 * np.sin(u * 83.0 + v * 57.0) * np.sin(v * 71.0 - u * 39.0)
            col = mix(col, shadow, np.clip(0.50 * folds + 0.06 * (1.0 - pebble), 0.0, 1.0))
            col = mix(col, back, np.clip(0.20 * ridge + 0.07 * pebble, 0.0, 1.0))
            height = height - 0.40 * folds + 0.13 * ridge + 0.05 * pebble
            rough = rough + 0.06 * folds + 0.02 * pebble
            ao = ao - 0.13 * folds - 0.02 * pebble
        elif label.startswith("plate"):
            folds = np.exp(-6.0 * (1.0 + np.cos(tau * (v * 9.0 + 0.12 * np.sin(u * 13.0)))))
            col = mix(col, shadow, np.clip(0.38 * folds, 0.0, 1.0))
            height = height - 0.28 * folds
            ao = ao - 0.10 * folds
        elif label == "mantle":
            groove = np.exp(-18.0 * (u * u)) + np.exp(-18.0 * ((u - 1.0) * (u - 1.0)))
            valley = 0.5 + 0.5 * np.cos(tau * u)
            col = mix(col, shadow, np.clip(0.20 * groove + 0.10 * valley, 0.0, 1.0))
            height = height - 0.10 * groove
            ao = ao - 0.07 * groove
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
            col = mix(col, edge, 0.08 * tip)
            rough = rough - 0.08 * tip
    return np.clip(col, 0.0, 255.0), height, np.clip(rough, 0.0, 1.0), np.clip(ao, 0.0, 1.0)
