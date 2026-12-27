def strips(poly, pitch, width, lift):
    n = len(poly)
    result = []
    half = width / 2.0
    eps_scale = 0.00000000000001
    eps_len = 0.0000001
    eps_break = 0.000001
    for axis in range(2):
        u_idx = axis
        v_idx = 1 - axis
        p0 = poly[0]
        min_u = p0[u_idx]
        max_u = p0[u_idx]
        min_v = p0[v_idx]
        max_v = p0[v_idx]
        for k in range(n):
            pk = poly[k]
            uk = pk[u_idx]
            vk = pk[v_idx]
            if uk < min_u:
                min_u = uk
            if uk > max_u:
                max_u = uk
            if vk < min_v:
                min_v = vk
            if vk > max_v:
                max_v = vk
        eps_v = eps_scale * max(1.0, abs(min_v), abs(max_v))
        if max_u - min_u < pitch - eps_len:
            continue
        if max_v - min_v < width - eps_v:
            continue
        i_lo = int((min_v + half) / pitch) - 2
        i_hi = int((max_v - half) / pitch) + 2
        for i in range(i_lo, i_hi + 1):
            chord_lo = []
            chord_hi = []
            valid = True
            for side in range(2):
                if side == 0:
                    c = i * pitch - half
                else:
                    c = i * pitch + half
                hits = []
                for k in range(n):
                    pk = poly[k]
                    m = k + 1
                    if m == n:
                        m = 0
                    qk = poly[m]
                    u1 = pk[u_idx]
                    v1 = pk[v_idx]
                    u2 = qk[u_idx]
                    v2 = qk[v_idx]
                    d1 = v1 - c
                    d2 = v2 - c
                    eps_edge = eps_scale * max(1.0, abs(v1), abs(v2), abs(c))
                    if abs(v1 - v2) <= eps_edge and abs(d1) <= eps_edge and abs(d2) <= eps_edge:
                        list.append(hits, u1)
                        list.append(hits, u2)
                    elif (d1 < 0.0 and d2 > 0.0) or (d1 > 0.0 and d2 < 0.0):
                        uu = u1 + (c - v1) * (u2 - u1) / (v2 - v1)
                        list.append(hits, uu)
                    elif abs(d1) <= eps_edge:
                        list.append(hits, u1)
                    elif abs(d2) <= eps_edge:
                        list.append(hits, u2)
                if len(hits) == 0:
                    valid = False
                    break
                list.append(chord_lo, min(hits))
                list.append(chord_hi, max(hits))
            if valid == False:
                continue
            a = max(chord_lo[0], chord_lo[1])
            b = min(chord_hi[0], chord_hi[1])
            if b < a:
                continue
            if b - a < pitch - eps_len:
                continue
            us = []
            list.append(us, a)
            j_lo = int((a - half) // pitch) - 1
            j_hi = int((b + half) // pitch) + 2
            for j in range(j_lo, j_hi + 1):
                ql = j * pitch - half
                if ql - a >= eps_break and b - ql >= eps_break:
                    list.append(us, ql)
                qr = j * pitch + half
                if qr - a >= eps_break and b - qr >= eps_break:
                    list.append(us, qr)
            list.append(us, b)
            stations = []
            for u in us:
                cell = int((u + half) // pitch)
                if (i + cell + axis) % 2 == 0:
                    sign = 1.0
                else:
                    sign = 0.0 - 1.0
                right = cell * pitch + half
                if u <= right:
                    off = sign * lift
                else:
                    t = (u - right) / (pitch - width)
                    off = sign * lift * (1.0 - 2.0 * t)
                list.append(stations, [u, off])
            list.append(result, [axis, i, stations])
    return result
