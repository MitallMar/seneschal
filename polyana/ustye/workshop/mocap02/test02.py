"""Run with the lab path. Does not write to the source assets or to sealed observations."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import Stage, arrayfile, json, mv, norm, np, rotation, skin_matrix, tr
import unittest
from bundle import Model, Equations
from motionfit import block_fit, rays, complete
from observations import load, choose, ANCHORS
from asymmetry import compare
from readfilm import sync
from scipy.linalg import block_diag
from copy import deepcopy


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stage = Stage(root)
        cls.rig = cls.stage.rig
        cls.g = arrayfile(root / "vault/dev/c00.npz")
        cls.d = load(root / "dev/obs/perfect/c00.npz", cls.rig)

    def test_jacobians(self):
        m = Model(self.rig, self.g["G"][:5], self.g["P"][:5])
        self.assertLess(float(norm(m.P - self.g["P"][:5]).max()), 2e-6)
        P = tr(skin_matrix(*m.state(), self.rig)).reshape(5, -1)
        J = m.skin_jac()
        A, j = m.markers()
        h = np.random.default_rng(42).standard_normal((5, 117)) * 1e-7
        m.update(h)
        d = tr(skin_matrix(*m.state(), self.rig)).reshape(5, -1) - P
        self.assertLess(abs(mv(J, h) - d).max(), 2e-12)
        self.assertLess(abs(mv(j, h[:, None]) - (m.markers()[0] - A)).max(), 2e-12)

    def test_dense_equivalence(self):
        rng = np.random.default_rng(27)
        H = rng.standard_normal((7, 4, 3, 3))
        H = tr(H) @ H + np.eye(3) * 0.1
        b = rng.normal(size=H.shape[:-1])
        lam = rng.random((5, 4))
        actual = block_fit(H, b, lam)
        D = np.kron(np.diff(np.eye(7), 2, 0), np.eye(3))
        for j in range(4):
            mat = block_diag(*H[:, j]) + D.T @ np.diag(lam[:, j].repeat(3)) @ D
            self.assertTrue(np.allclose(actual[:, j].ravel(), np.linalg.solve(mat, b[:, j].ravel())))
        m = Model(self.rig, self.g["G"][:4], self.g["P"][:4])
        eq = Equations(m)
        eq.landmarks({k: (v[:4] if k in ("uv", "conf") else v) for k, v in self.d.items()}, 0.03)
        eq.regularize()
        h = eq.H.copy() + 0.01 * np.diag(np.r_[np.full(93, 0.14**2), np.ones(24)])
        b = eq.b.copy()
        self.assertTrue(np.allclose(eq.solve(0.01, 0), np.linalg.solve(h, b[..., None])[..., 0]))

    def test_rays_and_known_masks(self):
        self.assertLess(abs(rays(self.rig, self.d, "raw") - self.g["X"]).max(), 1e-8)
        d = deepcopy(self.d)
        d["conf"][8:11, 0, 17] = 0
        a = rays(self.rig, d, "gap")
        d["uv"][8:11, 0, 17] = 1e6
        self.assertTrue(np.array_equal(a, rays(self.rig, d, "gap")))
        d["conf"][:] = 0
        for mode in ("raw", "gap", "filtered"):
            self.assertTrue(np.isfinite(rays(self.rig, d, mode)).all())

    def test_positions_do_not_set_twist(self):
        g = self.g["G"].copy()
        p = self.g["P"]
        x = self.rig.points(g, p)
        g[:, 14] = g[:, 14] @ rotation("y", 30.0)
        y = self.rig.points(g, p)
        self.assertLess(norm(x[:, :40] - y[:, :40]).max(), 2e-6)
        self.assertGreater(norm(x[:, 40:] - y[:, 40:]).max(), 0.03)

    def test_forbidden_markers(self):
        m = arrayfile(root / "dev/sync/c00_448.npz")
        d = choose(self.rig, m, "anchors", 0.70)
        self.assertEqual(int(d["admitted"].sum()), len(ANCHORS))
        a = rays(self.rig, d, "filtered")
        b = a.copy()
        b[:, ~d["admitted"]] = 1e5
        a, b = [complete(self.rig, u, d["admitted"]) for u in (a, b)]
        self.assertTrue(np.array_equal(a, b))
        inactive = ~np.tile(d["admitted"], 2)
        m["uv"][:, :, inactive] = 1e5
        m["conf"][:, :, inactive] = 1.0
        changed = choose(self.rig, m, "anchors", 0.70)
        for k in ("uv", "conf", "seen", "guess"):
            self.assertTrue(np.array_equal(changed[k], d[k]))

    def test_synchronization(self):
        raw = arrayfile(root / "dev/raw/c00_448.npz")
        seconds = raw["shutter"][:, 0].copy()
        initial = sync(raw, seconds)
        u = raw["uv"].copy()
        for k in ("uv", "conf", "shutter"):
            raw[k][:-1, 1] = raw[k][1:, 1]
        raw["shutter"][-1, 1] += 1 / 60
        fixed = sync(raw, seconds)
        self.assertFalse(fixed["valid"][0, 1])
        self.assertEqual(fixed["source_row"][0, 1], -1)
        self.assertTrue(np.array_equal(fixed["uv"][1:], initial["uv"][1:]))
        self.assertGreater(norm(u[:-1, 1] - raw["uv"][:-1, 1]).max(), 2)
        raw["shutter"][2, 1] = 0
        with self.assertRaisesRegex(ValueError, "shutters"):
            sync(raw, seconds)

    def test_invalid_inputs(self):
        # Exercise the actual NPZ loader in memory through BytesIO.
        from io import BytesIO

        for field, msg in [
            ("conf", "Confidence"),
            ("seconds", "Confidence"),
            ("A", "Underdetermined"),
            ("seen", "Mask"),
            ("views", "camera"),
            ("kps", "keypoint"),
        ]:
            a = arrayfile(root / "dev/obs/perfect/c00.npz")
            if field == "conf":
                a[field][0, 0, 0] = 1.01
            if field == "seconds":
                a[field][2] += 1
            if field == "A":
                a[field][1] = a[field][0]
            if field == "seen":
                a[field][0, 0, 1] = False
            if field == "views":
                a[field] = a[field][::-1]
            if field == "kps":
                a[field] = json.dumps(self.rig.kps[::-1])
            f = BytesIO()
            np.savez(f, **a)
            f.seek(0)
            with self.assertRaisesRegex(ValueError, msg):
                load(f, self.rig)

    def test_phase_not_copy(self):
        n = 39
        f = np.arange(n)
        feet = np.zeros((n, 2, 3))
        feet[:, :, 1] = 0.1
        arms = np.zeros((n, 2, 5, 3))
        bend = np.zeros((n, 2))
        for j, start in enumerate((5, 18)):
            feet[start : start + 6, j, 1] = 0
            k = (f - start + 4) * 2 * np.pi / n
            arms[:, j, 3, 1] = 0.32 * np.cos(k)
            arms[:, j, 3, 2] = -0.52
            bend[:, j] = 30 - 20 * np.cos(k)
        self.assertEqual(compare(feet, arms, bend)["flag"], "-")
        arms[:, 1] *= 0.64
        self.assertEqual(compare(feet, arms, bend)["flag"], "-")
        bend[:, 1] += 38
        self.assertEqual(compare(feet, arms, bend)["flag"], "R")
        self.assertEqual(compare(feet[:, ::-1], arms[:, ::-1], bend[:, ::-1])["flag"], "L")
        feet[:, 0, 1] = 1.0
        self.assertIsNone(compare(feet, arms, bend)["flag"])

    def test_visible_self_occlusion(self):
        r = self.rig
        v = self.stage.deform(r.G, r.P)
        X = r.points(r.G[None], r.P[None])[0]
        vis = [self.stage.exposure(v, X, 448, i)[2] for i in range(3)]
        self.assertTrue(vis[0][13] and vis[0][18])
        self.assertTrue(vis[1][18] and not vis[1][13])
        self.assertTrue(vis[2][13])


if __name__ == "__main__":
    root = Path(sys.argv.pop(1))
    unittest.main(verbosity=2)
