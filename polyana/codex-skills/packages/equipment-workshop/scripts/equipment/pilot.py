"""E18 pilot01. The historical, angle-based cut."""

from .mount import Mount, steps


def design(p, low):
    m = Mount(p, low)
    L = p["arm"]
    lo = L * (0.197 if max(p["circumference"][0]) > 440 else 0.144)
    hi = L * p["end"]
    m.band("cuff", "Hide", "body", lo, hi, -109, 108, 0, 4.8, 8, 7 if low else 12)
    for k, z in enumerate([lo, hi - 5]):
        m.band("rim", "Edge", "hem" + str(k), z, z + 5, -96, 95, 4.15, 1.8)
    for side in (-1, 1):
        a = side * 101
        if not low:
            m.band(
                "rim",
                "Iron",
                "welt" + str(side + 1),
                lo + 9,
                hi - 9,
                a - 2.6,
                a + 2.6,
                4.3,
                1.45,
                0,
                10,
            )
            for i, z in enumerate(steps(lo + 12, hi - 12, 14)):
                if any(abs(z - b) < 11 for b in [lo + 26, hi - 28]):
                    continue
                m.band(
                    "stitch",
                    "Edge",
                    "st" + str(side + 1) + "x" + str(i),
                    z - 2.25,
                    z + 2.25,
                    a - 1.6,
                    a + 1.6,
                    5.25,
                    1.25,
                    0,
                    1,
                )
    for j, z in enumerate([lo + 26, hi - 28]):
        key = str(j)
        w = p["strap"]
        # The two ends anchor on leather. The clasp bridges the open inner face.
        for i, (start, end) in enumerate([(77, 121), (143, 283)]):
            m.band(
                "strap",
                "Wrap",
                "strap" + key + str(i),
                z - w * 0.5,
                z + w * 0.5,
                start,
                end,
                4.0,
                3.4,
                1.6,
                2,
            )
        m.band("strap", "Wrap", "bridge" + key, z - w * 0.5, z + w * 0.5, 116, 150, 3.7, 2.4, 0, 1)
        m.clasp(key, z, 132, 7.3, w)
        m.band("strap", "Hide", "tail" + key, z - w * 0.43, z + w * 0.43, 142, 201, 6.6, 2.7, 3, 1)
        m.band(
            "keeper", "Iron", "loop" + key, z - w * 0.61, z + w * 0.61, 155, 162, 6.5, 4.5, 1.4, 2
        )
        for s in (-1, 1):
            m.stud("anchor" + key + str(s + 1), z, s * 85, 7.1, 3.7)
    for i, (start, end, a, span, h) in enumerate(
        [(6, 5, 0, 51, 10.6), (14, 26, 50, 43, 8.5), (24, 12, -51, 45, 8.9)]
    ):
        m.leaf("leaf" + str(i), i, lo + start, hi - end, a, span, 4.23, h * p["crest"])
    return m
