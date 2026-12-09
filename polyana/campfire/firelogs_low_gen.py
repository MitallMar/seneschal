# firelogs_low_gen.py — низкая «звёздочка» для готовки (Полянка), 08.12.2026.
# Чистый Python (numpy), OBJ в сантиметрах, Z вверх, центр костра в (0, 0), земля z = 0.
# Пять поленьев лучами: внешний конец на земле, внутренний приподнят и обуглен тоньше; сверху в центре — тонкие
# сучья накрест. Высота кладки ~12 см (котелок висит низом на ~20 см).
#   SM_FireLogsLow.obj — видимые дрова, слот BurntWood (MI_CharredLogs);
#   SM_FireSourceLow.obj — источник огня для Niagara: только ближние к центру куски тех же поленьев и сучья
#     (пламя идёт из середины кладки и сквозь неё, а не по всей длине поленьев).
# Запуск: python firelogs_low_gen.py <папка>
import math
import os
import sys

import numpy as np

SRC_R = float(os.environ.get('SRC_R', 7.5))   # радиус (см) зоны, из которой идёт огонь (09.12: 15 → 7,5 — пламя вдвое уже)


def _basis(d):
    up = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.95 else np.array([1.0, 0.0, 0.0])
    s1 = np.cross(up, d); s1 /= np.linalg.norm(s1)
    s2 = np.cross(d, s1)
    return s1, s2


class Mesh:
    def __init__(self):
        self.V, self.VT, self.F = [], [], []

    def log(self, a, b, r, seed, t0=0.0, t1=1.0, seg=20, rings=24, char_in=0.3):
        """Полено от a (наружный конец) к b (внутренний, обугленный); берётся участок t0…t1."""
        rng = np.random.default_rng(seed)
        a = np.asarray(a, float); b = np.asarray(b, float)
        axis = b - a; L = np.linalg.norm(axis); d = axis / L
        s1, s2 = _basis(d)
        ph = rng.uniform(0, 2 * math.pi, 3)
        ts = np.linspace(t0, t1, rings + 1)
        grid = []
        for t in ts:
            k = max(0.0, (t - (1 - char_in)) / char_in)          # 0…1 к обугленному концу
            rr = r * (1 - 0.45 * k * k)
            row = []
            for j in range(seg + 1):
                al = 2 * math.pi * (j % seg) / seg
                n = 1 + 0.06 * math.sin(3 * al + ph[0] + 7 * t) + 0.04 * math.sin(7 * al + ph[1] - 11 * t) \
                    + 0.05 * k * math.sin(5 * al + ph[2] + 23 * t)
                p = a + axis * t + (s1 * math.cos(al) + s2 * math.sin(al)) * rr * n
                self.V.append(tuple(p)); self.VT.append((al / (2 * math.pi) * 2 * math.pi * r / 100.0, t * L / 100.0))
                row.append(len(self.V))
            grid.append(row)
        for i in range(rings):
            for j in range(seg):
                q = (grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j])
                self.F.append(q)
        for i, flip in ((0, True), (rings, False)):              # торцы веером
            c = a + axis * ts[i]
            self.V.append(tuple(c)); self.VT.append((0.5, 0.5)); c0 = len(self.V)
            ring = grid[i][:seg]
            for j in range(seg):
                v1, v2 = ring[j], ring[(j + 1) % seg]
                self.F.append((c0, v2, v1) if flip else (c0, v1, v2))

    def write(self, path, mat):
        with open(path, 'w') as f:
            f.write('# campfire low, cm, Z up\n')
            for v in self.V:
                f.write('v %.3f %.3f %.3f\n' % v)
            for t in self.VT:
                f.write('vt %.5f %.5f\n' % t)
            f.write('o Logs\nusemtl %s\n' % mat)
            for q in self.F:
                f.write('f ' + ' '.join('%d/%d' % (i, i) for i in q) + '\n')


def layout():
    """[(a, b, r, seed)] — поленья и сучья."""
    rng = np.random.default_rng(5)
    items = []
    n = 5
    for k in range(n):
        ang = 2 * math.pi * k / n + rng.uniform(-0.18, 0.18)
        r = rng.uniform(3.6, 4.6)                                   # Ø 7–9 см
        ro = rng.uniform(38, 46); ri = rng.uniform(4, 7)
        u = np.array([math.cos(ang), math.sin(ang), 0.0])
        side = np.array([-u[1], u[0], 0.0]) * rng.uniform(-3, 3)    # концы не сходятся в точку
        a = u * ro + side * 0.3 + np.array([0, 0, r * 0.9])         # на земле
        b = u * ri + side + np.array([0, 0, r + rng.uniform(3.5, 6.0)])   # приподнят: лежит на соседях/углях
        items.append((a, b, r, 100 + k))
    for k in range(3):                                              # сучья накрест в центре
        ang = rng.uniform(0, math.pi) + k * math.pi / 3
        u = np.array([math.cos(ang), math.sin(ang), 0.0])
        L = rng.uniform(13, 17); z = rng.uniform(8.5, 10.5)
        r = rng.uniform(1.3, 1.9)
        c = np.array([rng.uniform(-3, 3), rng.uniform(-3, 3), z])
        items.append((c - u * L + np.array([0, 0, -1.5]), c + u * L, r, 200 + k))
    return items


def build(out):
    vis, src = Mesh(), Mesh()
    for i, (a, b, r, seed) in enumerate(layout()):
        twig = seed >= 200
        vis.log(a, b, r, seed, char_in=0.15 if twig else 0.3, seg=12 if twig else 20)
        if twig:
            # участок сучка ближе SRC_R к центру (по горизонтали)
            ts = [t for t in np.linspace(0, 1, 201) if math.hypot(*(a + (b - a) * t)[:2]) < SRC_R]
            if ts:
                src.log(a, b, r, seed, t0=ts[0], t1=ts[-1], seg=10, rings=8, char_in=0.15)
        else:
            # участок полена ближе SRC_R к центру
            da = math.hypot(a[0], a[1]); db = math.hypot(b[0], b[1])
            t0 = max(0.0, min(1.0, (da - SRC_R) / (da - db)))
            src.log(a, b, r, seed, t0=t0, t1=1.0, seg=14, rings=10)
    os.makedirs(out, exist_ok=True)
    vis.write(os.path.join(out, 'SM_FireLogsLow.obj'), 'BurntWood')
    src.write(os.path.join(out, 'SM_FireSourceLow.obj'), 'FireSource')
    for nm, m in (('vis', vis), ('src', src)):
        A = np.array(m.V)
        print(nm, len(m.V), 'v', len(m.F), 'f', 'min', np.round(A.min(0), 1), 'max', np.round(A.max(0), 1))


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else '.')
