# gen_bird.py — простая птица-силуэт для дальней стаи (журавль/гусь, размах 2 м). Координаты Unreal, см:
# +X — вперёд (полёт), +Y — вправо, Z — вверх. UV.x = доля размаха от оси (0 у тела, 1 на концах крыльев):
# по ней материал машет крыльями (WPO). Один объект, один материал.
import numpy as np
V, UV, F = [], [], []
def add(p, u):
    V.append(p); UV.append((u, 0.0)); return len(V) - 1
def quad(a, b, c, d):
    F.append((a, b, c)); F.append((a, c, d))
# тело: вытянутый ромб в двух плоскостях (видно сбоку и сверху), длина 110 см с шеей
L = [(-55, 0, 0), (-20, 0, 7), (20, 0, 6), (45, 0, 2), (62, 0, 3)]   # хвост → голова
W = [3, 9, 8, 3, 2]
ring = []
for (x, y, z), w in zip(L, W):
    r = [add((x, -w, z), 0.0), add((x, 0, z + w * 0.7), 0.0), add((x, w, z), 0.0), add((x, 0, z - w * 0.7), 0.0)]
    ring.append(r)
for i in range(len(ring) - 1):
    for k in range(4):
        a, b = ring[i][k], ring[i][(k + 1) % 4]
        c, d = ring[i + 1][(k + 1) % 4], ring[i + 1][k]
        quad(a, d, c, b)
# крылья: три ряда по размаху (0, 0,45, 1), хорда сужается к концу, концы чуть отведены назад
for s in (1, -1):
    span = [(0.0, 8.0, 34.0, 0.0), (0.45, 45.0, 30.0, -4.0), (1.0, 100.0, 14.0, -18.0)]  # (u, y, хорда, сдвиг назад)
    rows = []
    for u, y, ch, sw in span:
        lead = 12.0 + sw; trail = lead - ch
        rows.append((add((lead, s * y, 5.0), u), add((trail, s * y, 5.0), u)))
    for i in range(2):
        a, b = rows[i]; c, d = rows[i + 1]
        if s > 0: quad(a, c, d, b)
        else: quad(a, b, d, c)
with open('bird.obj', 'w') as f:
    f.write('o SM_Bird\nusemtl M_Bird\n')
    for v in V: f.write('v %.2f %.2f %.2f\n' % v)
    for t in UV: f.write('vt %.4f %.4f\n' % t)
    for a, b, c in F: f.write('f %d/%d %d/%d %d/%d\n' % (a + 1, a + 1, b + 1, b + 1, c + 1, c + 1))
print(len(V), 'verts', len(F), 'tris')
