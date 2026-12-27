"""Independent geometry, negative controls and leakage tests. No files are modified."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coupling as law
import reach
import rhythm
import transfer
from query import probe
from tracks import HERE, KEYS, OUT, Rig, act, angle, loaded, norm, np, read, rotate, sha


class Geometry(unittest.TestCase):
    def test_preflight_mm(self):
        x = (322.645363, 344.824645, 109.767938, 768.685266, 18.215523)
        self.assertTrue(probe(*x, 12.0)["compatible"])
        self.assertFalse(probe(*x, 25.0)["compatible"])
        self.assertTrue(probe(100.0, 100.0, 80.0, 80.0, 180.0, 45.0)["compatible"])
        self.assertFalse(probe(100.0, 100.0, 80.0, 82.0, 180.0)["compatible"])
        self.assertFalse(probe(100.0, 400.0, 80.0, 50.0)["reachable"])
        self.assertAlmostEqual(probe(100.0, 400.0, 80.0, 50.0)["gap_mm"], 170.0)
        with self.assertRaises(ValueError):
            probe(1.0, 1.0, 1.0, float("nan"))
        with self.assertRaises(ValueError):
            probe(1.0, 1.0, 1.0, 2.0, -4.0)

    def test_m3_angle_convention(self):
        # M3 flex uses the interior angle of the elbow triangle, hence zero here is 180 there.
        upper = np.array([-0.31, 0.02, -0.4])
        lower = np.array([0.38, 0.05, -0.27])
        self.assertAlmostEqual(float(angle(upper, lower) + angle(-upper, lower)), 180.0)

    def test_interior_and_impossible_angles(self):
        D, a, b, c = 0.768685266, 0.322645363, 0.344824645, 0.109767938
        ok, _, marg = law.angle_domain(D, c, b, a)
        self.assertTrue(ok)
        self.assertGreater(marg, 25.0)
        valid, lo, hi = law.conditioned(D, a, b, c, 18.21552347)
        self.assertTrue(valid)
        self.assertAlmostEqual(lo, 5.60, places=2)
        self.assertAlmostEqual(hi, 12.0, places=2)
        self.assertAlmostEqual(law.violation(D, a, b, c, 18.21552347, 25.0), 3.597, places=3)
        self.assertFalse(law.conditioned(D, a, b, c, 40.0)[0])
        self.assertFalse(law.angle_domain(D, 0.95 * a, 0.95 * b, c)[0])

    def test_random_chains(self):
        # Direct 3D assembly independent of the analytic inversion.
        rng = np.random.default_rng(2212)
        n = 5000
        a, b, c = 0.381, 0.274, 0.13
        u, v, w = (reach.unit(rng.normal(size=(n, 3))) for _ in range(3))
        al, be = angle(u, v), angle(v, w)
        D = norm(u * a + v * b + w * c)
        valid, low, hi = law.conditioned(D, a, b, c, al)
        self.assertTrue(valid.all() and (be >= low - 1e-8).all() and (be <= hi + 1e-8).all())
        ok, g0, g1, _ = reach.band(D, a, b, c)
        gamma = angle(u * a + v * b + w * c, w)
        self.assertTrue(ok.all() and (gamma >= g0 - 1e-7).all() and (gamma <= g1 + 1e-7).all())
        trial = rng.uniform(0.0, 180.0, n)
        inside = (trial >= low) & (trial <= hi)
        np.testing.assert_array_equal(law.violation(D, a, b, c, al, trial) < 1e-8, inside)
        # Each endpoint of the allowed wrist interval can also be constructed directly.
        for beta in (low, hi):
            mn, mx = law.bounds(a, b, c, al, beta)
            self.assertLess(float(np.minimum(abs(mn - D), abs(mx - D)).max()), 1e-8)

    def test_false_clamps_and_singularity(self):
        self.assertFalse(reach.band(0.1, 0.8, 0.2, 0.1)[0])
        self.assertFalse(reach.band(1.11, 0.8, 0.2, 0.1)[0])
        self.assertTrue(reach.band(1.10, 0.8, 0.2, 0.1)[0])
        self.assertFalse(reach.band(1.10, 0.8, 0.2, 0.1, 15)[0])
        with self.assertRaises(ValueError):
            reach.band(0.0, 0.3, 0.3, 0.2)
        with self.assertRaises(ValueError):
            reach.band(0.3, 0.3, 0.3, 0.2, 90, 30)
        v = np.array(
            [
                [[0.0, 0.0, 1.0], [0.0, 0.0, 1.0], [0.0, 0.0, 1.0]],
                [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
            ]
        )
        self.assertEqual(law.regular_rank(v)[0, 0], 2)
        self.assertEqual(law.regular_rank(v)[1].tolist(), [3, 5, 6])

    def test_rigid_equivariance(self):
        rng = np.random.default_rng(6811)
        p = rng.normal(size=(21, 3))
        q = rng.normal(size=(21, 3))
        z = rotate(np.array([0.0, 1.0, 0.0]), np.linspace(0.0, 4 * np.pi, 21))
        np.testing.assert_allclose(angle(p, q), angle(act(z, p), act(z, q)), atol=1.0e-10)

    def test_wrapped_phase(self):
        hold = np.zeros((17, 4), bool)
        hold[[0, 1, 2, 14, 15, 16], 0] = True
        p = SimpleNamespace(hold=hold)
        a = rhythm.phase(p, 0, False)
        self.assertEqual(np.argsort(a)[:5].tolist(), [14, 15, 0, 1, 2])
        self.assertAlmostEqual(rhythm.phase(p, 0, True)[2], 0.5)
        hold[7, 0] = True
        with self.assertRaises(ValueError):
            rhythm.phase(p, 0, False)

    def test_nonconstant_phase(self):
        x = np.arange(120) / 120.0
        y = np.column_stack([np.cos(2 * np.pi * x), np.sin(6 * np.pi * x)])
        np.testing.assert_allclose(rhythm.fit(x, y, x, 3), y, atol=1.0e-12)
        self.assertGreater(abs(rhythm.fit(x, y, x, 1) - y).max(), 0.95)


class Inputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pairs = loaded()
        cls.rigs = {k: Rig(pairs[v], k) for k, v in KEYS.items()}
        cls.ref = cls.rigs["Hound"]

    def test_no_hidden_pose(self):
        # Leave only the documented fields visible. No reference animation survives.
        target = self.ref
        others = [self.rigs[k] for k in ("Matron", "Flanker")]
        empty = SimpleNamespace(
            hold=target.clips["run"].hold.copy(),
            path=target.clips["run"].path.copy(),
            time=target.clips["run"].time.copy(),
        )
        blind = SimpleNamespace(
            rest=target.rest.copy(),
            ix=target.ix.copy(),
            book={"paw_rest": target.book["paw_rest"]},
            clips={"run": empty},
        )
        for j in range(4):
            q0, pt0 = rhythm.predict(target, others, "run", j, False, 3)
            q1, pt1 = rhythm.predict(blind, others, "run", j, False, 3)
            np.testing.assert_array_equal(q0, q1)
            np.testing.assert_array_equal(pt0, pt1)
            for fix in (False, True):
                a, _ = transfer.generate(*transfer.input_only(target, "run"), others, "run", j, correct=fix)
                b, _ = transfer.generate(*transfer.input_only(blind, "run"), others, "run", j, correct=fix)
                np.testing.assert_array_equal(a, b)

    def test_reject_literal_wrist_limits(self):
        """A gait-specific observation on one side would reject both relatives, even with 5° slack."""

        def wrist(rig, leg):
            v = np.diff(rig.clips["run"].chain(leg), axis=1)
            u, w = v[:, 1], v[:, 2]
            cos = np.sum(u * w, axis=1) / (norm(u) * norm(w))
            return np.degrees(np.arccos(np.clip(cos, -1.0, 1.0)))

        ref = read(OUT / "study.json")["archive"]["data"]
        base = wrist(self.ref, "FR")
        lo, hi = base.min() - 5.0, base.max() + 5.0
        for name, rig in self.rigs.items():
            trial = wrist(rig, "FR")
            np.testing.assert_allclose(
                [trial.min(), trial.max()], ref[KEYS[name]]["wrist_deg"], atol=1.0e-6
            )
            if name != "Hound":
                self.assertTrue((trial[:-1] > hi).all())
        left = wrist(self.ref, "FL")[:-1]
        self.assertEqual(int(((left < lo) | (left > hi)).sum()), 81)

    def test_plant_both_sides_of_seam_and_negative(self):
        donors = [self.rigs[k] for k in ("Matron", "Flanker")]
        rig = self.ref
        rest, s = transfer.input_only(rig, "walk")
        z, _ = transfer.generate(rest, s, donors, "walk", 1)
        self.assertTrue(transfer.evaluate_pose(rig.clips["walk"], 1, z)["pass5"])
        z[10, -1, 2] += 0.030
        self.assertFalse(transfer.evaluate_pose(rig.clips["walk"], 1, z)["pass5"])
        with self.assertRaisesRegex(ValueError, "unreachable"):
            transfer.project(
                np.zeros((1, 3)),
                np.array([[2.0, 0.2, 0.0]]),
                np.array([[0.0, 1.0, 0.0]]),
                0.3,
                0.3,
                0.1,
                0.0,
                np.ones(1, bool),
            )

    def test_reference(self):
        ref = read(OUT / "study.json")
        self.assertEqual(ref["inputs"], sha(HERE / "inputs.json"))
        self.assertEqual(ref["order"]["keys"], 1305)
        self.assertEqual(ref["order"]["changed_clips"], 19)
        self.assertEqual(ref["checks"]["Hound"]["samples"], 6725)
        self.assertEqual(ref["coupling"]["Hound"]["ranks"], {"3/5/6": 26900})
        self.assertEqual(ref["transfer"]["models"]["plain"]["pass5"], 0)
        self.assertEqual(ref["transfer"]["models"]["held"]["pass5"], 36)
        self.assertEqual(ref["risk"]["summary"]["Hound"]["run"], [83, 0])
        self.assertGreater(ref["trunk"]["gait_only"]["interrupt_deg"], 25.0)
        self.assertLess(ref["trunk"]["with_look"]["interrupt_deg"], 0.001)
        self.assertEqual(ref["stress"]["Hound"]["0.95/0"]["whole"]["all"]["impossible"], 53)


if __name__ == "__main__":
    unittest.main(verbosity=2)
