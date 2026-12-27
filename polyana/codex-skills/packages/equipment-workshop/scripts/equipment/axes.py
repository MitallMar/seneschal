"""E05 heads and curved haft. The socket and hand share E31 anchors."""

from math import cos, pi, sin, tau

from .primitives import HandTool, circle, loft, prism


class Axe(HandTool):
    def shaft(self):
        # The hand stays fixed. The rest of the shaft is free to bend and taper.
        z = self.z
        typ = self.r["shape"]

        def handle(name, rows, n=None):
            n = n or self.n
            self.put(
                name,
                loft(
                    [(h, [(dx + x, y) for x, y in circle(a, b, n, pi / n)]) for h, dx, a, b in rows]
                ),
            )

        base = [(-78, 0, 15, 12), (-44, 0, 14.2, 11.7), (68, 0, 14.8, 11.8), (79, 0, 17.4, 14)]
        if typ == "river":
            b = self.r["bend"]
            base += [
                (102, -3, 17, 13.8),
                (0.46 * z, -b * 0.59, 15.7, 12.7),
                (0.6 * z, -b * 0.29, 16, 13),
                (0.76 * z, b * 0.45, 17.7, 14),
                (0.82 * z, b * 0.23, 18, 14.7),
                (z - 53, 0, 18, 15.7),
                (z - 31, 0, 19, 16),
                (z - 25, 0, 18, 14),
            ]
            handle(
                "Wood_heel",
                [
                    (-105, 10, 16, 13),
                    (-101, 10, 20, 16),
                    (-94, 8, 21, 17),
                    (-83, 4, 19, 15),
                    (-70, 0, 17, 14),
                ],
            )
            if not self.low:
                self.rivet("peg", 9, 15.7, -95, 3, 1.3, "Iron")
        elif typ == "rift":
            base += [
                (93, 0, 18, 15),
                (z - 178, 9, 16, 13),
                (z - 97, 4, 18, 15),
                (z - 39, 0, 18, 15),
                (z - 26, 0, 17, 14),
            ]
            handle(
                "Iron_heel",
                [(-104, -5, 18, 14), (-98, -5, 24, 17), (-86, -3, 24, 18), (-71, 0, 19, 15)],
                8,
            )
            handle("Edge_butt", [(-106, -6, 16, 11), (-101, -5, 21.5, 16)], 8)
            self.rivet("heel", -4, 16, -92, 5, 2)
            handle(
                "Iron_spine",
                [
                    (z - 164, 8, 17, 14),
                    (z - 154, 8, 19, 15),
                    (z - 112, 5, 19, 16),
                    (z - 62, 1, 24, 19),
                    (z - 29, 0, 24, 19.5),
                ],
                8,
            )
            handle("Bronze_spring", [(z - 160, 8, 19, 15.5), (z - 148, 8, 20, 16)], 8)
            handle("Steel_splice", [(83, 0, 19, 16), (96, 0, 20, 16), (122, 1.7, 18.3, 14.8)], 8)
        else:
            self.branch(base, handle)
        handle("Wood_haft", base, 8 if typ == "rift" else self.n)
        grip = [
            (-66, 18.2, 15),
            (-55, 18, 14.7),
            (0, 17.8, 14.45),
            (55, 18.1, 14.6),
            (68, 18.8, 15.6),
        ]
        self.collar("Hide_grip", [grip[0], grip[-1]] if self.low else grip)
        if not self.low:
            turns = self.r["turns"]
            rows = []
            for i in range(24 * turns + 1):
                t = i / (24 * turns)
                a = t * turns * tau
                pts = [
                    (x * cos(a + b), y * sin(a + b))
                    for x, y, b in [
                        (17.15, 13.75, -0.10),
                        (18.7, 15.45, -0.08),
                        (18.8, 15.5, 0.075),
                        (17.12, 13.75, 0.10),
                    ]
                ]
                rows.append((-63 + 126 * t, pts))
            self.put("Wrap_seam", loft(rows))
        for h, tag in [(67, "up"), (-67, "down")]:
            metal = "Hide" if typ == "river" else "Iron"
            self.collar(metal + "_stop" + tag, [(h - 6, 19.4, 16), (h, 20, 16.75), (h + 7, 19, 16)])
            if not self.low:
                self.collar(
                    ("Wrap" if typ == "river" else "Bronze") + "_rim" + tag,
                    [(h - 2, 20.2, 16.9), (h + 1, 20.3, 17.1)],
                )
        self.block("Wood_tenon", (32.7, 26.7, 72), (0, 0, z + 2), 1)
        self.block("Iron_key", (6, 25, 10), (0, 0, z + 36), 1)

    def cut(self, rows, name="Edge_hone"):
        # Horizontal cross-sections. Polished double grind, continuous edge.
        sec = []
        for h, x, w, t in rows:
            pts = [
                (x, -0.38),
                (x + w * 0.21, -t * 0.37),
                (x + w, -t),
                (x + w, t),
                (x + w * 0.21, t * 0.37),
                (x, 0.38),
            ]
            if self.low:
                pts = [pts[i] for i in (0, 2, 3, 5)]
            sec.append((self.z + h, pts))
        self.put(name, loft(sec))

    def plate(self, name, rows):
        # z, cutting/inner x, thickness there, rear x, thickness there
        self.put(
            name, loft([(self.z + h, [(a, -u), (b, -v), (b, v), (a, u)]) for h, a, u, b, v in rows])
        )

    def side(self, name, p, y, d=2.8, bevel=0):
        p = [(x, self.z + dz) for x, dz in p]
        if sum(a * d - b * c for (a, b), (c, d) in zip(p, p[1:] + p[:1])) < 0:
            p.reverse()
        for s, tag in [(-1, "a"), (1, "b")]:
            self.put(name + tag, prism(p, s * y, d, bevel if not self.low else 0))

    def mark(self, x, y, h):
        # One clipped strap with a light return and the two local chisel cuts.
        self.side(
            "Iron_stamp",
            [
                (x - 12, h - 11),
                (x + 12, h - 11),
                (x + 12, h + 6),
                (x + 7, h + 11),
                (x - 7, h + 11),
                (x - 12, h + 6),
            ],
            y,
            3,
            0.08,
        )
        if not self.low:
            for i in (-4, 4):
                self.side(
                    "Edge_mark" + str(i + 5),
                    [
                        (x + i - 4, h - 6),
                        (x + i - 1, h - 6),
                        (x + i + 4, h + 6),
                        (x + i + 1, h + 6),
                    ],
                    y + 1.6,
                    1.2,
                )

    def river(self):
        w = self.r["blade"]
        b = self.r["beard"]
        z = self.z
        # A continuous forged socket. The eye is removed from the steel before the wedge is fitted.
        self.xloft(
            "Steel_eye",
            [
                (-57, 14, 39, 4, 0),
                (-38, 27, 51, 5, 2),
                (-22, 45, 65, 6, 0),
                (21, 45, 65, 6, 0),
                (32, 34, 56, 4, 2),
                (47, 34, 57, 4, 3),
            ],
            bore=True,
        )
        self.xloft("Iron_poll", [(43, 35, 58, 4, 3), (51, 36, 59, 5, 3), (55, 31, 53, 3, 3)])
        rows = []
        cut = []
        arc = [
            (-b, 0.15, 0.03),
            (-b * 0.9, 0.10, 0.135),
            (-b * 0.72, 0.049, 0.22),
            (-b * 0.55, 0.022, 0.30),
            (-b * 0.47, 0.013, 0.39),
            (-b * 0.39, 0.006, 0.56),
            (-b * 0.31, 0.002, 0.68),
            (0, 0, 0.7),
            (19, 0.013, 0.68),
            (27, 0.024, 0.68),
            (31, 0.032, 0.58),
            (36, 0.044, 0.39),
            (43, 0.067, 0.21),
            (47, 0.079, 0.13),
        ]
        for i, (h, dx, tail) in enumerate(arc):
            if self.low and i in (1, 4, 6, 9, 11):
                continue
            x = -w + w * dx
            width = 11 if i in (0, len(arc) - 1) else 15
            cut.append((h, x, width, 4.4))
            rows.append(
                (h, x + width - 0.7, 4.27, min(-21, x + width + tail * w), 4.6 + tail * 8.6)
            )
        self.plate("Steel_bit", rows)
        self.cut(cut)
        self.mark(0, 23, 1)
        self.collar(
            "Hide_lashing",
            [(z - 55, 21, 17.2), (z - 46, 21, 17.4), (z - 33, 20, 16.5), (z - 31, 19.3, 16)],
        )
        if not self.low:
            for i in range(3):
                a = z - 53 + 6 * i
                self.collar("Wrap_tie" + str(i), [(a, 21.2, 17.4), (a + 2, 21.4, 17.65)])
        self.anchors["strike"] = [-w, 0, z]

    def branch(self, base, handle):
        z = self.z
        base += [
            (105, 5, 17, 14),
            (137, 14, 16, 13),
            (z * 0.48, 22, 15.4, 12.9),
            (z * 0.6, 24, 16, 13.4),
            (z * 0.73, 18, 17, 14),
            (z - 66, 8, 19.5, 15),
            (z - 48, 2, 20, 16.3),
            (z - 29, 0, 18, 14),
        ]
        handle(
            "Wood_heel",
            [
                (-117, -26, 5, 7),
                (-114, -23, 10, 9),
                (-107, -14, 16, 12),
                (-98, -7, 19, 15),
                (-85, -3, 19.5, 16),
                (-70, 0, 18, 14),
            ],
        )
        handle("Bronze_root", [(-100, -8, 20, 15.7), (-96, -6, 20.4, 16.3), (-91, -5, 20, 16.5)])
        handle(
            "Iron_calyx",
            [
                (z - 115, 20, 17, 14),
                (z - 92, 14, 19, 15.2),
                (z - 72, 10, 21, 16.5),
                (z - 52, 4, 23, 19),
                (z - 29, 0, 23, 20),
            ],
        )
        handle("Bronze_ring", [(z - 109, 19, 18.3, 15), (z - 104, 17, 19, 15.6)])
        if not self.low:
            for i, (h, x) in enumerate([(94, 3), (100, 4), (106, 5)]):
                handle("Wrap_bind" + str(i), [(h, x, 18, 14.7), (h + 3, x + 0.6, 18, 14.7)])
        # Long vein running up the side of the haft, rooted in the socket.
        for s, tag in [(-1, "a"), (1, "b")]:
            rows = [
                (109, 7, 13, 1),
                (140, 15, 12, 2.4),
                (z * 0.48, 23, 12.4, 3.8),
                (z * 0.6, 24, 13.3, 4),
                (z * 0.73, 17, 14.8, 5.3),
                (z - 66, 8, 16.8, 7.2),
                (z - 30, 0, 20, 10),
            ]
            self.put(
                "Bronze_tendril" + tag,
                loft(
                    [
                        (
                            h,
                            [
                                (x + dx, y * s + dy)
                                for dx, dy in circle(w, 2.4, 8 if not self.low else 4)
                            ],
                        )
                        for h, x, y, w in rows
                    ]
                ),
            )

    def grove(self):
        z = self.z
        s = self.r["blade"] / 167
        d = self.r["drop"] / 164
        u = self.r["bud"] / 80

        def H(h):
            return h * (u if h > 0 else d)

        # One continuous hook folds back towards the hand. Its opening is bounded
        # by a spear-shaped top rail and a lower tendon forged into the eye.
        blade = [
            (-164, -69, -63, 4),
            (-161, -82, -70, 8),
            (-154, -96, -77, 12),
            (-143, -112, -88, 15),
            (-128, -127, -96, 17),
            (-109, -141, -101, 18),
            (-88, -152, -103, 19),
            (-67, -159, -103, 19),
            (-46, -164, -105, 19),
            (-24, -166, -109, 18),
            (0, -167, -111, 18),
            (19, -166, -108, 17),
            (35, -163, -103, 16),
            (50, -159, -98, 14),
            (63, -154, -103, 12),
            (73, -148, -117, 10),
            (80, -142, -132, 7),
        ]
        rows = []
        cut = []
        for i, (h, x, b, t) in enumerate(blade):
            if self.low and i in (1, 3, 5, 7, 9, 11, 13, 15):
                continue
            cut.append((H(h), x * s, t * s, 4.35))
            rows.append((H(h), (x + t - 0.6) * s, 4.17, b * s, 5.1 + min(5.0, (b - x) * 0.094)))
        self.plate("Steel_leaf", rows)
        self.cut(cut)
        self.xloft(
            "Iron_eye",
            [
                (-44, 28, 47, 5, -2),
                (-24, 43, 61, 6, 0),
                (-18, 46, 66, 6, 0),
                (20, 46, 66, 7, 0),
                (35, 33, 49, 6, 0),
                (49, 28, 36, 6, 2),
                (61, 25, 24, 5, 10),
                (72, 20, 14, 3, 21),
                (79, 12, 7, 2, 32),
            ],
            bore=True,
        )
        for tag, sections in [
            (
                "brow",
                [
                    (-137, 50, 73),
                    (-120, 37, 74),
                    (-98, 34, 65),
                    (-79, 31, 55),
                    (-58, 23, 46),
                    (-43, 11, 39),
                    (-32, -3, 34),
                    (-20, -8, 29),
                ],
            ),
            (
                "vein",
                [
                    (-129, -88, -34),
                    (-118, -76, -26),
                    (-101, -61, -28),
                    (-84, -54, -28),
                    (-68, -46, -26),
                    (-53, -36, -20),
                    (-39, -30, -9),
                    (-23, -28, 3),
                ],
            ),
        ]:
            rows = []
            for j, (x, a, b) in enumerate(sections):
                w = 18 + j * 1.35
                rows.append((x * s, w, H(b) - H(a), 3.7, (H(a) + H(b)) / 2))
            self.xloft(("Steel_" if tag == "brow" else "Iron_") + tag, rows)
        # Raised vein follows the concave side of the cutting leaf.
        rib = [
            (-140, 65),
            (-135, 40),
            (-131, 14),
            (-130, -19),
            (-125, -57),
            (-116, -91),
            (-105, -119),
            (-93, -139),
        ]
        for side, tag in [(-1, "a"), (1, "b")]:
            self.put(
                "Bronze_vine" + tag,
                loft(
                    [
                        (z + H(h), [(x * s + a, b + side * 7.15) for a, b in circle(w, 2.55, 6)])
                        for (x, h), w in zip(reversed(rib), [0.9, 1.8, 2.8, 3.3, 3.3, 3.0, 2, 1.1])
                    ]
                ),
            )
        self.mark(0, 23.5, 0)
        self.rivet("heart", -119 * s, 9, z + H(46), 6, 3)
        if not self.low:
            self.rivet("spring", -111 * s, 10, z + H(-49), 4.3, 2)
            self.rivet("bud", 46, 14, z + 4, 3.6, 2)
        self.anchors.update(
            strike=[-167 * s, 0, z], opening=[-77 * s, 0, z], heel=[-69 * s, 0, z - 164 * d]
        )

    def rift(self):
        z = self.z
        w = self.r["blade"]
        s = w / 178
        up = self.r["rise"] / 114
        p = self.r["poll"]

        def pt(x, h):
            return x * s, h * (up if h > 0 else 1)

        # Three staggered slabs. The polished lip is continuous from heel to toe.
        front = [(-78, -149, 13), (-54, -176, 20), (26, -182, 18), (114, -161, 14)]
        back = [-133, -107, -93, -126]
        self.cut([(pt(x, h)[1], x * s, t * s, 4.2) for h, x, t in front])
        self.plate(
            "Steel_keel",
            [
                (pt(x, h)[1], (x + t - 1) * s, 4.02, (b + 2) * s, 10)
                for (h, x, t), b in zip(front, back)
            ],
        )
        self.plate(
            "Inlay_joint",
            [
                (-71, -130 * s, 9.5, -120 * s, 9.5),
                (-54, -111 * s, 10, -97 * s, 10),
                (26 * up, -97 * s, 10, -83 * s, 10),
                (98 * up, -123 * s, 10, -113 * s, 10),
            ],
        )
        self.plate(
            "Steel_plate",
            [
                (-69, -122 * s, 10, -113 * s, 10.5),
                (-54, -101 * s, 10.3, -82 * s, 12.5),
                (-29, -96.625 * s, 10.3, -61 * s, 13.8),
                (26 * up, -87 * s, 10.3, -60 * s, 13.8),
                (70 * up, -103 * s, 10.3, -66 * s, 13.5),
                (94 * up, -112 * s, 10.3, -75 * s, 12.5),
                (98 * up, -114 * s, 10.3, -81 * s, 12),
            ],
        )
        self.plate(
            "Iron_bed",
            [
                (-43, -79 * s, 12, -70 * s, 13.2),
                (-27, -76 * s, 13, -29, 15.2),
                (27, -74 * s, 13, -25, 16),
                (68 * up, -81 * s, 13, -38 * s, 15),
                (73 * up, -82 * s, 13, -44 * s, 14),
            ],
        )
        self.xloft(
            "Iron_eye",
            [(-43, 34, 65, 6, 5), (-24, 50, 73, 6, 0), (24, 50, 73, 6, 0), (41, 38, 53, 4, -3)],
            bore=True,
        )
        self.xloft(
            "Steel_counter",
            [
                (32, 40, 54, 5, -3),
                (p - 27, 36, 56, 4, -13),
                (p - 26, 36, 40, 4, -22),
                (p, 30, 40, 4, -35),
            ],
        )
        self.xloft(
            "Iron_poll",
            [(p - 11, 36, 45, 5, -30), (p - 2, 36, 45, 5, -34), (p + 5, 29, 39, 4, -38)],
        )
        # Forked bridle over the front and back faces. One eye pin retains both straps.
        for j, (h, hh) in enumerate([(54, 19), (-26, -13)]):
            a = pt(-105 if j == 0 else -115, h)
            c = (a[0] + 16, a[1] + (2 if j == 0 else -2))
            self.side(
                "Iron_ear" + str(j),
                [
                    (a[0] - 12, a[1]),
                    (a[0] - 4, a[1] + 12),
                    (c[0] + 4, c[1] + 11),
                    (-34, hh + 10),
                    (-27, hh - 8),
                    (c[0] + 1, c[1] - 11),
                    (a[0] - 6, a[1] - 9),
                ],
                14.5,
                9,
                0.045,
            )
            self.side(
                "Bronze_dog" + str(j),
                [
                    (a[0] - 9, a[1]),
                    (a[0] - 3, a[1] + 8),
                    (c[0], c[1] + 7),
                    (-29, hh + 6),
                    (-25, hh - 5),
                    (c[0], c[1] - 7),
                    (a[0] - 3, a[1] - 7),
                ],
                19,
                4,
                0.055,
            )
            self.rivet("pin" + str(j), a[0] + 2, 21, z + a[1], 5.4, 3.8, "Edge")
        self.side(
            "Steel_yoke",
            [
                (-44, 28),
                (-30, 37),
                (16, 37),
                (30, 24),
                (30, -20),
                (13, -43),
                (12, -96),
                (5, -121),
                (-7, -95),
                (-21, -47),
                (-45, -21),
            ],
            21.6,
            11,
            0.05,
        )
        self.side(
            "Iron_seat",
            [
                (-33, 18),
                (-21, 28),
                (14, 28),
                (22, 18),
                (22, -15),
                (6, -37),
                (-4, -78),
                (-12, -37),
                (-34, -15),
            ],
            27.2,
            3.8,
            0.072,
        )
        self.side(
            "Bronze_lock",
            [(-18, -12), (-18, 10), (-7, 21), (9, 21), (18, 12), (18, -12), (6, -23), (-7, -23)],
            29,
            5,
            0.08,
        )
        self.mark(0, 32, 0)
        self.rivet("peg", 1, 27, z - 88, 4.35, 2.9)
        self.block("Iron_fillet", (16, 47, 56), (2, 0, z - 67), 3)
        if not self.low:
            self.rivet("rear", p - 20, 17, z - 25, 4, 2.5)
            self.side(
                "Edge_lip", [(-28, 22), (-19, 31), (15, 31), (24, 22), (14, 28), (-18, 28)], 28, 2
            )
            self.side("Bronze_latch", [(-11, -40), (-1, -72), (9, -41), (-2, -56)], 29.25, 2.4)
        self.anchors["strike"] = [-182 * s, 0, z + 26 * up]
