"""Small counterexamples and end-to-end controls. No library writes."""

import unittest
from copy import deepcopy

from audit import validate_crossings
from bake import keyframes, metadata
from cross import hits
from kinetic import X, act, contact_pitch, hinge, norm, three_link, unit
from morph import HERE, LEGS, Body, np, read
from motion import Motion


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = Body()
        cls.score = read(HERE / "over.json")
        cls.m = Motion(cls.b, cls.score).solve()

    def test_reverse_order(self):
        other = Motion(self.b, self.score, LEGS[::-1]).solve()
        np.testing.assert_array_equal(keyframes(other), keyframes(self.m))
        self.assertEqual(metadata(other), metadata(self.m))

    def test_change_one_leg_prior_to_body_coupling(self):
        s = deepcopy(self.score)
        s["limbs"]["FR"][2][2] += 8
        u = Motion(self.b, self.score)
        v = Motion(self.b, s)
        self.assertGreater(norm(u.p - v.p).max(), 0.03)
        for leg in ("HL", "HR", "FL"):
            ids = self.b.chain[leg]
            np.testing.assert_array_equal(u.p[:, ids], v.p[:, ids])
            np.testing.assert_array_equal(u.q[:, ids], v.q[:, ids])

    def test_body_mass(self):
        b, m = self.b, self.m
        pos = m.p.copy()
        pos[:, 1:] += np.array([0.12, -0.033, 0.05])
        com = b.center(pos, m.q)
        self.assertLess(abs(com - b.center(m.p, m.q) - [0.12, -0.033, 0.05]).max(), 1.0e-10)
        self.assertGreater(np.ptp(com[:, 1]), 0.32)

    def test_unreachable_and_singular(self):
        a, b, d = hinge(np.zeros(3), np.array([1.0, 0, 0]), np.array([0.0, 1.0, 0]), 0.25, 0.25)
        self.assertGreater(d, 0.49)
        self.assertAlmostEqual(norm(b - a), 0.25)
        with self.assertRaisesRegex(ValueError, "degenerate"):
            hinge(np.zeros(3), np.array([0.0, 0.4, 0]), np.array([0.0, 1, 0]), 0.3, 0.3)

    def test_three_links(self):
        rng = np.random.default_rng(42)
        lengths = np.array([0.32, 0.37, 0.22])
        end = unit(rng.normal(size=(500, 3))) * rng.uniform(0.35, 0.68, (500, 1))
        alpha = rng.uniform(35, 110, 500)
        k, h, toe, dev = three_link(np.zeros_like(end), end, rng.normal(size=end.shape), lengths, alpha)
        self.assertLess(abs(dev).max(), 1.0e-10)
        self.assertLess(norm(end - toe).max(), 1.0e-10)
        d = np.stack([k, h - k, toe - h], 1)
        self.assertLess(abs(norm(d) - lengths).max(), 1.0e-10)
        self.assertLess(
            abs((unit(d[:, 1]) * unit(d[:, 2])).sum(1) - np.cos(np.radians(alpha))).max(), 1.0e-9
        )

    def test_uneven_support(self):
        cloud = np.array([[[0, 0.1, -0.5], [0.4, 0.02, 0.5]]])
        k, res = contact_pitch(cloud, [0], [1], steps=26)
        y = act(X(k)[:, None], cloud)[0, :, 1]
        self.assertLess(abs(y[1] - y[0]), 2.0e-8)
        self.assertLess(abs(res[0]), 2.0e-8)

    def test_bvh(self):
        rest = np.array(
            [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0.1, 0.1, -1], [0.3, 0.1, 1], [0.1, 0.5, 1]], float
        )
        other = rest.copy()
        other[3:, 0] += 3
        out = hits(rest, [[0, 1, 2], [3, 4, 5]], np.arange(6), np.stack([other, rest, other]))
        self.assertEqual(out.tolist(), [[1, 0, 1]])

    def test_duplicate_path(self):
        m = self.m
        j = np.searchsorted(m.t, self.score["support"]["steps"]["FL"]["times"][1])
        pad = m.b.pads(m.p, m.q)[j:, 0]
        self.assertLess(norm(pad - pad[0]).max(), 0.00001)
        bad = pad[:, [0, 2]] + m.route[j:]
        self.assertGreater(norm(bad - bad[0]).max(), 0.1)

    def test_crossing_rejections(self):
        with self.assertRaisesRegex(ValueError, "late fold"):
            validate_crossings({"cross": {"groups": {"self": {"ranges": [[300, 301]]}}}})
        with self.assertRaisesRegex(ValueError, "new crossing"):
            validate_crossings({"cross": {"groups": {"legs": {"ticks": 1}}}})

    def test_spring_boundary(self):
        from launch import spring

        m = spring(self.b)
        other = spring(self.b, LEGS[::-1])
        np.testing.assert_array_equal(keyframes(m), keyframes(other))
        np.testing.assert_allclose(m.p[0], self.b.start[0][0], atol=1.0e-6)
        c = m.s["connect"]
        p, q = self.b.sample(c["clip"], [c["key"] - 1, c["key"]])
        p[:, 1:] += np.r_[m.route[-1, 0], 0.0, m.route[-1, 1]]
        np.testing.assert_allclose(m.p[-2:], p, atol=2.0e-6)
        np.testing.assert_allclose(m.q[-2:], q, atol=2.0e-6)

    def test_rest_and_seams(self):
        m = self.m
        np.testing.assert_allclose(m.p[0], m.b.start[0][0], atol=1.0e-6)
        np.testing.assert_allclose(m.q[-1], m.b.end[1][0], atol=1.0e-6)
        self.assertGreater(m.route[-1, 0], 1.0)
        self.assertGreater(m.roll[-1, 0] - m.roll[0, 0], 270)


if __name__ == "__main__":
    unittest.main()
