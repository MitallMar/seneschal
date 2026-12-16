from pathlib import Path
import numpy as np, json

w = Path(__file__).parent
globals().update(np.load(w / "data.npz"))
D, J, M = [
    {k: np.array(p) for k, p in j.items()}
    for j in json.loads((w / "joints.json").read_text())
]


def section(A, T, h, cut=100):
    a, b = A[T].reshape(-1, 3), A[T[:, [1, 2, 0]]].reshape(-1, 3)
    ok = (a[:, 2] < h) & (b[:, 2] >= h)
    a, b = a[ok], b[ok]
    q = a + (b - a) * ((h - a[:, 2]) / (b[:, 2] - a[:, 2]))[:, None]
    q = q[abs(q[:, 0]) < cut]
    if len(q):
        return np.round(
            [
                np.ptp(q[:, 0]),
                np.ptp(q[:, 1]),
                q[:, 0].min(),
                q[:, 0].max(),
                q[:, 1].min(),
                q[:, 1].max(),
            ],
            2,
        )


off = -B[:, 2].min()
rows = []


def row(label, a, b):
    rows.append([label, float(a), float(b), float(b - a), float(100 * (b - a) / a)])


def span(j, k):
    return np.linalg.norm(j[k + "_l"] - j[k + "_r"])


def length(j, keys):
    return np.mean(
        [
            sum(np.linalg.norm(j[a + s] - j[b + s]) for a, b in zip(keys, keys[1:]))
            for s in ["_l", "_r"]
        ]
    )


def height(k):
    return J[k][2], M[k][2] + off


eye = Q[np.isin(ids, [7593, 21630]), 2]
row("Макушка без волос¹", float((w / "crown.txt").read_text()), H[:, 2].max() + off)
row("Центр глаз ≈", (eye.max() + eye.min()) / 2, M["FACIAL_L_Eye"][2] + off)
row("Основание шеи", *height("neck_01"))
row(
    "Шея по цепи рига",
    *[
        sum(
            np.linalg.norm(j[a] - j[b])
            for a, b in [("neck_01", "neck_02"), ("neck_02", "head")]
        )
        for j in [J, M]
    ],
)
row("Плечевой сустав", *height("upperarm_l"))
row("Между плечевыми суставами", *[span(j, "upperarm") for j in [J, M]])
row("Тазобедренный сустав", *height("thigh_l"))
row("Между суставами таза", *[span(j, "thigh") for j in [J, M]])
for name, k in [
    ("Плечо", "upperarm lowerarm"),
    ("Предплечье", "lowerarm hand"),
    ("Рука до запястья", "upperarm lowerarm hand"),
    ("Бедро", "thigh calf"),
    ("Голень", "calf foot"),
    ("Нога до голеностопа", "thigh calf foot"),
]:
    row(name, *[length(j, k.split()) for j in [J, M]])
for label, id_, a, b, cut, axis in [
    ("Грудь · глубина²", 3021, 115, 125, 13, 1),
    ("Талия · ширина²", 3021, 102, 111, 17, 0),
    ("Талия · глубина²", 3021, 102, 111, 17, 1),
    ("Бёдра · ширина²", 1379, 79, 79, 24, 0),
    ("Бёдра · глубина²", 1379, 79, 79, 24, 1),
]:
    row(
        label,
        section(Q, F[ids[F[:, 0]] == id_], a, cut)[axis],
        section(B, G, b - off, cut)[axis],
    )
for name, a, b, d, r in rows:
    print(f"| {name} | {a:.2f} | {b:.2f} | {d:+.2f} | {r:+.1f} |")
(w / "table.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf8")
