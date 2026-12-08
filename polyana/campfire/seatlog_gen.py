# seatlog_gen.py — брёвна-сиденья у костра (Полянка), 08.12.2026.
# Чистый Python (без Blender): цилиндр с лёгким сбегом, изгибом и неровностью коры, торцы срублены топором
# (два скоса «клином»). OBJ в сантиметрах, Z вверх, ось бревна — X, низ бревна на z = 0, центр по X/Y.
# Слоты: Bark (UV: окружность / 100 см × длина / 100 см — тайл коры 1 м), LogEnd (торцы, UV по сечению / 40 см).
# Запуск: python seatlog_gen.py <папка>  → SM_SeatLog_A.obj, SM_SeatLog_B.obj
import math
import os
import sys

import numpy as np


def noise1(x, seed, n=6):
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 2 * math.pi, n); fr = rng.uniform(0.6, 2.4, n); am = rng.uniform(0.3, 1.0, n)
    return sum(a * np.sin(f * x + p) for a, f, p in zip(am, fr, ph)) / n


def make_log(length, dia, seed, seg=56, rings=70, taper=0.9, bend=2.5, chop=5.0):
    rng = np.random.default_rng(seed)
    r0 = dia / 2
    V, VT, F_bark, F_end = [], [], [], []
    xs = np.linspace(-length / 2, length / 2, rings + 1)
    ang = np.linspace(0, 2 * math.pi, seg + 1)
    bend_y = bend * np.sin(np.pi * (xs + length / 2) / length)
    chop_a = rng.uniform(0, math.pi)                     # плоскость клина на торцах
    def radius(i, a):
        t = (xs[i] + length / 2) / length
        r = r0 * (1 - (1 - taper) * t)
        r *= 1 + 0.035 * noise1(a * 3 + t * 2, seed) + 0.02 * noise1(a * 7 + t * 9, seed + 1)
        return r
    def end_dx(sign, a):
        # торец срублен двумя скосами: середина выступает на chop, края — на 0
        return sign * chop * (1 - abs(math.cos(a - chop_a)))
    grid = []
    for i in range(rings + 1):
        row = []
        for j in range(seg + 1):
            a = ang[j % seg] if j < seg else ang[0]
            r = radius(i, a)
            x = xs[i]
            if i == 0:
                x += end_dx(-1, a)
            if i == rings:
                x += end_dx(1, a)
            y = r * math.cos(a) + bend_y[i]; z = r * math.sin(a)
            V.append((x, y, z)); circ = 2 * math.pi * r
            VT.append((ang[j] / (2 * math.pi) * circ / 100.0, (xs[i] + length / 2) / 100.0))
            row.append(len(V))
        grid.append(row)
    for i in range(rings):
        for j in range(seg):
            a, b, c, d = grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]
            F_bark.append(((a, a), (b, b), (c, c), (d, d)))
    # торцы: веер из центра; центр смещён наружу на chop*0.5 (клин)
    for i, sign in ((0, -1), (rings, 1)):
        cx = xs[i] + sign * chop * 0.5
        V.append((cx, bend_y[i], 0.0)); VT.append((0.5, 0.5)); c0 = len(V)
        ring_vt = []
        for j in range(seg):
            x, y, z = V[grid[i][j] - 1]
            VT.append((0.5 + (y - bend_y[i]) / 40.0, 0.5 + z / 40.0)); ring_vt.append(len(VT))
        for j in range(seg):
            j2 = (j + 1) % seg
            va, vb = grid[i][j], grid[i][j2]
            ta, tb = ring_vt[j], ring_vt[j2]
            if sign > 0:
                F_end.append(((c0, c0), (va, ta), (vb, tb)))
            else:
                F_end.append(((c0, c0), (vb, tb), (va, ta)))
    # низ на z = 0
    zmin = min(v[2] for v in V)
    V = [(x, y, z - zmin) for x, y, z in V]
    return V, VT, F_bark, F_end


def write_obj(path, V, VT, F_bark, F_end):
    with open(path, 'w') as f:
        f.write('# seat log, cm, Z up\n')
        for v in V:
            f.write('v %.3f %.3f %.3f\n' % v)
        for t in VT:
            f.write('vt %.5f %.5f\n' % t)
        f.write('o SeatLog\n')
        f.write('usemtl Bark\n')
        for face in F_bark:
            f.write('f ' + ' '.join('%d/%d' % p for p in face) + '\n')
        f.write('usemtl LogEnd\n')
        for face in F_end:
            f.write('f ' + ' '.join('%d/%d' % p for p in face) + '\n')


LOGS = {
    'SM_SeatLog_A': dict(length=190.0, dia=32.0, seed=11),
    'SM_SeatLog_B': dict(length=168.0, dia=29.0, seed=23, bend=-2.0),
}

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    for name, kw in LOGS.items():
        V, VT, Fb, Fe = make_log(**kw)
        p = os.path.join(out, name + '.obj')
        write_obj(p, V, VT, Fb, Fe)
        a = np.array(V)
        print(name, len(V), 'verts', len(Fb) + len(Fe), 'faces', 'size', np.round(a.max(0) - a.min(0), 1))
