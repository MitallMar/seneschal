"""E31 heads and grip. Origin at grip, +Z to socket, front -Y."""

from math import cos, pi, sin, tau

from .primitives import HandTool, box, circle, loft, prism, rect, shift, spin


class Hammer(HandTool):
    def shaft(self):
        z = self.z
        low = self.low
        # Square tenon fitted to the eye. Lower part tapers into an oval handgrip.
        stations = [
            (-84, 14.4, 11.4),
            (-55, 14.2, 11.7),
            (68, 14.8, 11.8),
            (88, 17.1, 13.8),
            (162, 15.8, 12.9),
            (z - 130, 17, 14.2),
            (z - 42, 20.2, 16.9),
            (z - 25, 18.3, 15.2),
        ]
        if low:
            stations = [stations[i] for i in (0, 2, 3, 5, 7)]
        self.collar("Wood_haft", stations)
        self.block("Wood_tenon", (32.7, 26.7, 75), (0, 0, z + 1.5), 1)
        self.block("Iron_key", (6, 25, 11), (0, 0, z + 38), 1)
        if not low:
            self.block("Bronze_keycap", (4, 17, 2), (0, 0, z + 43), 0.45)
        # The circular sleeve and bindings use the same zero as the accepted E02.
        grip = [
            (-66, 18.2, 15),
            (-55, 18, 14.7),
            (0, 17.8, 14.45),
            (55, 18.1, 14.6),
            (68, 18.8, 15.6),
        ]
        self.collar("Hide_grip", [grip[0], grip[-1]] if low else grip)
        if not low:
            # Raised seam wound once around each turn, a single sectioned helical strip.
            turns = self.r["turns"]
            rows = []
            for i in range(24 * turns + 1):
                t = i / (24 * turns)
                a = t * turns * tau
                z0 = -63 + 126 * t
                pts = [
                    (x * cos(a + b), y * sin(a + b))
                    for x, y, b in [
                        (17.15, 13.75, -0.10),
                        (18.7, 15.45, -0.08),
                        (18.8, 15.5, 0.075),
                        (17.12, 13.75, 0.10),
                    ]
                ]
                rows.append((z0, pts))
            self.put("Wrap_seam", loft(rows))
        for s, tag in [(1, "up"), (-1, "down")]:
            a = s * 66
            self.collar(
                "Bronze_ferrule" + tag,
                [(a - 5, 20, 16.7), (a + 5, 20, 16.7)]
                if low
                else [
                    (a - 5, 19, 16),
                    (a - 3.7, 20.6, 17.3),
                    (a + 3.7, 20.6, 17.3),
                    (a + 5, 19, 16),
                ],
            )
        self.collar(
            "Iron_butt",
            [(-97, 16, 13), (-89, 23, 19), (-70, 19, 15.4)]
            if low
            else [
                (-97, 15.6, 12.1),
                (-94, 20, 16.4),
                (-90, 22.3, 18.2),
                (-85, 22.3, 18.2),
                (-76, 18.6, 15.6),
                (-70, 19, 15.5),
            ],
        )
        self.collar("Bronze_end", [(-100, 14, 10), (-95, 16, 12.4)], 8)
        self.collar(
            "Iron_gripstop",
            [(70, 20, 17), (80, 20, 16.5), (94, 17.7, 14.6)]
            if low
            else [
                (70, 19.5, 16),
                (73, 21.5, 18),
                (80, 20.4, 17.1),
                (92, 18.4, 15.2),
                (94, 17.8, 14.7),
            ],
        )
        # Tapered cheeks follow the tool shaft.
        drop = self.r["cheek"]
        self.collar("Iron_socket", [(z - 62, 21, 18), (z - 35, 25, 21), (z - 24, 24, 21)])
        self.collar("Bronze_neck", [(z - 65, 21.5, 18.6), (z - 57, 21.5, 18.6)])
        if not low:
            self.collar("Inlay_neck", [(z - 55, 21.9, 18.6), (z - 52, 22.7, 19)])
        for s, tag in [(-1, "front"), (1, "back")]:
            # V-shaped shoe tapers along the length of the wood.
            sec = [
                (z - drop, 6, 13),
                (z - drop + 16, 16, 14),
                (z - 66, 23, 16.3),
                (z - 51, 24, 17.5),
            ]
            self.put(
                "Iron_cheek" + tag,
                loft(
                    [
                        (k, [(x, y + s * cy) for x, y in rect(w, 4, min(1.2, w / 5))])
                        for k, w, cy in sec
                    ]
                ),
            )
        self.rivet("pin", 0, 15, z - drop + 20, 3.8, 2.4)
        if not low:
            self.rivet("lock", 0, 17.5, z - 84, 4.2, 2.1)

    def badge(self, y, z):
        # A clipped bronze frame and two diagonal stamped marks on each cheek.
        p = rect(46, 45, 9)
        q = rect(30, 31, 6)
        for s, tag in [(-1, "front"), (1, "back")]:
            self.put(
                "Bronze_seal" + tag,
                prism([(x, z + h) for x, h in p], s * (y + 0.6), 4, 0.08 if not self.low else 0),
            )
            self.put("Iron_table" + tag, prism([(x, z + h) for x, h in q], s * (y + 3.1), 2.6))
            if not self.low:
                for j, u in enumerate([-5, 5]):
                    self.put(
                        f"Edge_mark{tag}{j}",
                        box((4, 2, 20), (0, 0, 0), 0.55) + spin(y=24) + shift(u, s * (y + 4.4), z),
                    )

    def brus(self):
        z = self.z
        w = self.r["half"]
        k = self.r["bulk"]
        a = w
        b = w * 0.68
        self.xloft(
            "Steel_body",
            [
                (-a + 9, 69 * k, 78 * k, 11, 0),
                (-a + 24, 69 * k, 78 * k, 11, 0),
                (-43, 48, 54, 6, 0),
                (-23, 52, 60, 8, 0),
                (23, 52, 60, 8, 0),
                (b - 16, 40, 44, 5, 0),
                (b - 5, 49, 56, 7, 0),
            ],
            bore=True,
        )
        self.xloft(
            "Edge_strike",
            [
                (-a - 3, 63 * k, 70 * k, 8, 0),
                (-a + 2, 74 * k, 82 * k, 12, 0),
                (-a + 11, 71 * k, 80 * k, 11, 0),
            ],
        )
        self.xloft("Edge_poll", [(b - 7, 50, 56, 6, 0), (b, 51, 58, 8, 0), (b + 4, 42, 49, 6, 0)])
        self.xloft(
            "Iron_cuff", [(-a + 11, 71 * k, 80 * k, 11, 0), (-a + 20, 71 * k, 80 * k, 11, 0)]
        )
        if not self.low:
            self.xloft(
                "Bronze_lip", [(-a + 20, 70 * k, 79 * k, 11, 0), (-a + 23, 70 * k, 79 * k, 11, 0)]
            )
            self.rivet("stud", -a + 15, 35 * k, z, 3, 1.9)
        self.badge(26, z)
        self.anchors["strike"] = [-a - 3, 0, z]

    def svod(self):
        r = self.r
        w = r["half"]
        z = self.z
        s = r["span"] / 2
        h = r["rise"]
        n = 6 if self.low else 18
        # The arch is a continuous iron bow with two wide feet. The visible opening
        # and both seats share the same span. A larger opening moves the seats too.
        self.xloft(
            "Steel_body",
            [
                (-w + 11, 53, 70, 10, 3),
                (-s - 9, 46, 63, 8, 2),
                (-s * 0.58, 36, 47, 5, 4),
                (-22, 52, 60, 8, 0),
                (22, 52, 60, 8, 0),
                (s * 0.58, 36, 47, 5, 4),
                (s + 9, 46, 63, 8, 2),
                (w - 11, 53, 70, 10, 3),
            ],
            bore=True,
        )
        for sign, side in [(-1, "left"), (1, "right")]:
            self.xloft(
                "Edge_" + side,
                [
                    (sign * (w - 15), 58, 78, 10, 4),
                    (sign * (w - 3), 61, 82, 11, 4),
                    (sign * w, 53, 73, 9, 4),
                ],
            )
            self.xloft(
                "Iron_ring" + side,
                [(sign * (w - 22), 55, 72, 8, 3), (sign * (w - 14), 55, 75, 8, 3)],
            )
            if not self.low:
                self.xloft(
                    "Bronze_ring" + side,
                    [(sign * (w - 25), 52, 70, 8, 3), (sign * (w - 21), 53, 72, 8, 3)],
                )
            self.block("Iron_foot" + side, (29, 42, 23), (sign * (s + 8), 0, z + 34), 3)
            self.rivet("ear" + side, sign * (s + 8), 21, z + 38, 5.5, 3.8)
        # One continuous concave profile from the front to the back face.
        outer = [(-s - 19, z + 30)]
        for i in range(n + 1):
            t = pi * i / n
            outer.append((-(s + 19) * cos(t), z + 39 + (h + 9) * sin(t)))
        outer += [(s + 19, z + 30), (s - 2, z + 30)]
        for i in reversed(range(n + 1)):
            t = pi * i / n
            outer.append((-(s - 2) * cos(t), z + 39 + (h - 9) * sin(t)))
        outer += [(-s + 2, z + 30)]
        self.put("Steel_arch", prism(outer[::-1], 0, 33))
        # Bronze spine traces the bridge on its two faces.
        if not self.low:
            rib = [
                (-(s + 10) * cos(pi * i / n), z + 39 + (h + 2.25) * sin(pi * i / n))
                for i in range(n + 1)
            ]
            rib += [
                (-(s + 6) * cos(pi * i / n), z + 39 + (h - 2.25) * sin(pi * i / n))
                for i in reversed(range(n + 1))
            ]
            for sign, side in [(-1, "f"), (1, "b")]:
                self.put("Bronze_ridge" + side, prism(rib[::-1], sign * 16.6, 2.4))
        self.badge(26, z)
        self.anchors.update(
            strike=[-w, 0, z + 4],
            opening=[0, 0, z + 39 + h * 0.56],
            opening_span=2 * s,
            arch_height=z + 48 + h,
        )

    def barrel(self):
        z = self.z
        w = self.r["half"]
        k = self.r["bulk"]
        self.xloft(
            "Steel_body",
            [
                (-w + 11, 102 * k, 102 * k, 0, 0),
                (-w + 36, 94 * k, 94 * k, 0, 0),
                (-36, 70, 70, 0, 0),
                (0, 68, 68, 0, 0),
                (36, 70, 70, 0, 0),
                (w - 36, 94 * k, 94 * k, 0, 0),
                (w - 11, 102 * k, 102 * k, 0, 0),
            ],
            True,
            True,
        )
        for s, tag in [(-1, "left"), (1, "right")]:
            self.xloft(
                "Edge_cap" + tag,
                [
                    (w * s, 90 * k, 90 * k, 0, 0),
                    ((w - 6) * s, 109 * k, 109 * k, 0, 0),
                    ((w - 16) * s, 108 * k, 108 * k, 0, 0),
                ],
                True,
            )
            self.xloft(
                "Iron_hoop" + tag,
                [((w - 16) * s, 108 * k, 108 * k, 0, 0), ((w - 30) * s, 106 * k, 106 * k, 0, 0)],
                True,
            )
            self.xloft(
                "Bronze_collar" + tag,
                [((w - 31) * s, 104 * k, 104 * k, 0, 0), ((w - 36) * s, 101 * k, 101 * k, 0, 0)],
                True,
            )
            if not self.low:
                for j in range(6):
                    self.put(
                        f"Bronze_boss{tag}{j}",
                        loft(
                            [
                                (48 * k, circle(4, 4, 8)),
                                (54 * k, circle(4.5, 4.5, 8)),
                                (57 * k, circle(2, 2, 8)),
                            ]
                        )
                        + spin(x=30 + 60 * j)
                        + shift(s * (w - 23), 0, z),
                    )
        self.badge(33, z)
        self.anchors["strike"] = [-w, 0, z]

    def ledge(self):
        z = self.z
        w = self.r["half"]
        b = 0.72 * w
        # Stair-step back and a deep, slightly dropped square face.
        self.xloft(
            "Steel_body",
            [
                (-w + 11, 69, 129, 9, -9),
                (-w + 37, 69, 129, 9, -9),
                (-w + 39, 61, 97, 8, -2),
                (-w + 60, 61, 97, 8, -2),
                (-w + 62, 53, 70, 6, 0),
                (-30, 53, 70, 6, 0),
                (26, 53, 61, 7, 0),
                (b - 27, 39, 39, 5, 4),
                (b, 26, 32, 5, 11),
            ],
            bore=True,
        )
        self.xloft(
            "Edge_face",
            [(-w, 60, 121, 8, -9), (-w + 5, 73, 137, 12, -9), (-w + 14, 73, 137, 12, -9)],
        )
        self.xloft(
            "Iron_back", [(b - 20, 40, 47, 5, 6), (b + 6, 30, 40, 5, 10), (b + 9, 26, 33, 5, 10)]
        )
        for j, (x, h, y) in enumerate([(-w + 30, 132, 72), (-w + 53, 100, 64)]):
            dz = [-9, -2][j]
            self.xloft("Iron_step" + str(j), [(x - 5, y, h, 8, dz), (x + 5, y, h, 8, dz)])
            if not self.low:
                self.xloft(
                    "Bronze_band" + str(j),
                    [(x - 1.6, y + 1, h + 1, 8, dz), (x + 1.6, y + 1, h + 1, 8, dz)],
                )
                for i in (-1, 1):
                    self.rivet(
                        "step" + str(2 * j + (i + 1) // 2),
                        x,
                        y * 0.5,
                        z + dz + i * h * 0.30,
                        3.8,
                        2,
                    )
        self.badge(26, z)
        self.anchors["strike"] = [-w, 0, z - 9]

    def fork(self):
        z = self.z
        w = self.r["half"]
        g = self.r["split"] / 2
        self.xloft(
            "Steel_body",
            [
                (-w + 63, 64, 96, 10, 0),
                (-w + 81, 62, 82, 9, 0),
                (-27, 52, 61, 7, 0),
                (26, 52, 61, 7, 0),
                (62, 36, 39, 6, 0),
                (91, 47, 52, 8, 2),
            ],
            bore=True,
        )
        for s, tag in [(-1, "low"), (1, "high")]:
            dz = (g + 21) * s
            self.xloft(
                "Steel_jaw" + tag,
                [
                    (-w + 9, 56, 41, 5, dz),
                    (-w + 42, 54, 38, 5, dz),
                    (-w + 62, 61, 46, 6, dz * 0.74),
                    (-w + 69, 61, 39, 6, dz * 0.67),
                ],
            )
            self.xloft(
                "Edge_face" + tag,
                [(-w - 1, 53, 39, 4, dz), (-w + 4, 65, 46, 6, dz), (-w + 14, 63, 46, 6, dz)],
            )
            self.xloft("Bronze_lip" + tag, [(-w + 14, 58, 43, 5, dz), (-w + 21, 58, 42, 5, dz)])
            if not self.low:
                self.rivet("fork" + tag, -w + 36, 26, z + dz, 5.5, 3.8)
        self.xloft("Iron_mid", [(-w + 68, 68, 94, 10, 0), (-w + 76, 66, 88, 10, 0)])
        self.xloft("Edge_back", [(87, 49, 56, 8, 1), (96, 52, 61, 7, 3), (102, 44, 52, 7, 3)])
        self.badge(26, z)
        self.anchors.update(strike=[-w - 1, 0, z + g + 21], opening=[-w + 33, 0, z])

    def wave(self):
        z = self.z
        w = self.r["half"]
        h = self.r["crest"]
        # A scalloped top edge. The forward face is a broad vertical rectangle.
        data = [
            (-w + 9, 61, 88, 9, 16),
            (-w + 31, 65, 108, 11, 26),
            (-w + 45, 60, 115, 9, 32),
            (-w + 60, 55, 94, 8, 23),
            (-w + 76, 50, 73, 7, 10),
            (-27, 49, 60, 7, 0),
            (23, 49, 60, 7, 0),
            (49, 47, 55, 7, -12),
            (78, 45, 63, 7, -26),
            (92, 44, 68, 7, -27),
            (104, 41, 62, 7, -23),
            (115, 36, 52, 7, -14),
            (124, 29, 30, 6, -5),
        ]
        self.xloft("Steel_body", data, bore=True)
        self.xloft(
            "Edge_surf", [(-w, 52, 79, 6, 16), (-w + 5, 67, 94, 8, 16), (-w + 14, 67, 96, 8, 16)]
        )
        self.xloft(
            "Iron_tail", [(91, 48, 74, 7, -27), (101, 45, 70, 7, -25), (107, 44, 66, 7, -20)]
        )
        self.xloft("Bronze_tail", [(107, 42, 62, 6, -20), (112, 40, 60, 6, -16)])
        # Swept crest at the shoulder. The inner curl stays blunt.
        blade = [
            (-w + 13, 53),
            (-w + 23, 77),
            (-w + 38, h - 8),
            (-w + 63, h),
            (-w + 90, h - 6),
            (-w + 109, h - 17),
            (-w + 86, h - 18),
            (-w + 72, h - 29),
            (-w + 63, 55),
            (-w + 41, 49),
        ]
        self.put(
            "Iron_crest",
            prism([(x, z + y) for x, y in reversed(blade)], 0, 36, 0.04 if not self.low else 0),
        )
        if not self.low:
            ribbon = [
                (-w + 23, 68),
                (-w + 34, h - 16),
                (-w + 56, h - 6),
                (-w + 79, h - 9),
                (-w + 59, h - 12),
                (-w + 43, h - 21),
                (-w + 31, 66),
            ]
            for s, k in [(-1, "a"), (1, "b")]:
                self.put(
                    "Bronze_crest" + k, prism([(x, z + y) for x, y in reversed(ribbon)], s * 18, 3)
                )
        self.rivet("wave", -w + 40, 30, z + 40, 9, 5)
        self.badge(24, z)
        self.anchors["strike"] = [-w, 0, z + 16]
