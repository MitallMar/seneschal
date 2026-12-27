"""Sculta construction primitives shared by handles and surface-mounted parts."""

from math import cos, pi, sin, tau


def mm(x):
    return f"{float(x) / 1000:.7f}".rstrip("0").rstrip(".") if abs(x) >= 0.0001 else "0"


def coords(*p):
    return "(" + ",".join(map(mm, p)) + ")"


def shift(x=0, y=0, z=0):
    return " | move" + coords(x, y, z)


def spin(x=0, y=0, z=0):
    return f" | rot({x:.5f},{y:.5f},{z:.5f})"


def box(d, p, b=0):
    return "box" + coords(*d) + (f" | bevel(all,{mm(b)},1)" if b else "") + shift(*p)


def circle(x, y, n, angle=0):
    return [(x * cos(tau * i / n + angle), y * sin(tau * i / n + angle)) for i in range(n)]


def rect(w, h, r):
    w *= 0.5
    h *= 0.5
    return [
        (-w + r, -h),
        (w - r, -h),
        (w, -h + r),
        (w, h - r),
        (w - r, h),
        (-w + r, h),
        (-w, h - r),
        (-w, -h + r),
    ]


def loft(sections):
    return (
        "loft(["
        + ",".join(
            "(" + mm(a) + ",[" + ",".join(coords(*v) for v in pts) + "])" for a, pts in sections
        )
        + "])"
    )


def tidy(p):
    return [(round(x, 4), round(y, 4)) for x, y in p]


def prism(p, y, depth, cham=0):
    # outline in XZ. Length of extrusion in Y.
    a = 0.5 * depth
    shape = tidy(p)
    if cham:
        cx = sum(x for x, z in p) / len(p)
        cz = sum(z for x, z in p) / len(p)
        edge = [(x + (cx - x) * cham, z + (cz - z) * cham) for x, z in p]
        sec = [(-a, edge), (-a + min(2, a * 0.45), shape), (a - min(2, a * 0.45), shape), (a, edge)]
    else:
        sec = [(-a, shape), (a, shape)]
    return loft(sec) + spin(x=90) + shift(y=y)


class HandTool:
    def __init__(self, recipe, low=False):
        self.r = recipe
        self.low = low
        self.z = recipe["reach"]
        self.parts = {}
        self.n = 8 if low else 16
        self.bore = box((33, 27, 160), (0, 0, self.z))
        self.anchors = {"grip": [0, 0, 0], "socket": [0, 0, self.z]}

    def put(self, name, formula):
        if name in self.parts:
            raise ValueError(name)
        self.parts[name] = formula + " | flat()"

    def block(self, name, d, p, b=0):
        self.put(name, box(d, p, 0 if self.low else b))

    def collar(self, name, zs, n=None):
        n = n or self.n
        self.put(name, loft([(z, circle(x, y, n, pi / n)) for z, x, y in zs]))

    def rivet(self, name, x, y, z, r, depth=4, metal="Bronze"):
        n = 6 if self.low else 12
        h = depth
        for sign, label in [(-1, "a"), (1, "b")]:
            rows = (
                [(-1.6, r), (h * 0.56, r), (h, r * 0.74)]
                if not self.low
                else [(-2, r), (h, r * 0.76)]
            )
            self.put(
                metal + "_" + name + label,
                loft([(s, circle(k, k, n)) for s, k in rows])
                + spin(x=-sign * 90)
                + shift(x, sign * y, z),
            )

    def xloft(self, name, sections, rounded=False, bore=False):
        # x, width along Y, height along Z, corner cut, height above centre
        rows = []
        for x, w, h, c, dz in sorted(sections):
            p = circle(h / 2, w / 2, self.n, pi / self.n) if rounded else rect(h, w, c)
            rows.append((x, [(u - dz, v) for u, v in p]))
        geom = loft(rows) + spin(y=90) + shift(z=self.z)
        if bore:
            geom += " | cut(" + self.bore + ")"
        self.put(name, geom)

    def build(self):
        self.shaft()
        getattr(self, self.r["shape"])()
        return 'units("m")\n' + "\n".join(n + " = " + f for n, f in self.parts.items()) + "\n"
