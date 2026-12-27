"""Independent observations, known failures, repeatability and geometric counterexamples."""

import os

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"
import sys
import io
import unittest
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from studio import read, write, Rig, CORE, norm, mv, pose_path, C, load_obs, cases
from reconstruct import restore_sides, triangulate, estimate
from evaluate import Archive, mask_report, angle
from summary import runs_of
from pack import METHODS
from limits import reach
from episodes import CONTROLS


class Lab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = root
        cls.r = Rig(root)
        cls.archive = Archive(archive)
        cls.result = read(root / "trials/results.json")

    def obs(self, mode="clean", clip="run"):
        return load_obs(root / "obs" / mode / f"{clip}.npz")

    def test_domain_and_neutral(self):
        r = self.r
        self.assertEqual(len(set(r.alias.values())), 32)
        self.assertEqual(len([s for s in r.alias.values() if s.endswith((".L", ".R"))]), 20)
        self.assertEqual(read(root / "fixture/creature.json")["facing"], "+Y")
        self.assertGreater(r.P[r.index("Head"), 1], r.P[r.index("Pelvis"), 1])
        self.assertEqual(self.result["controls"], len(CONTROLS))
        self.assertEqual(len(cases(root)), 137)
        self.assertEqual(self.result["checks"], 855)

    def test_corrupt_packets(self):
        path = root / "obs/clean/run.npz"
        with np.load(path) as src:
            for field, problem in [
                ("seconds", "Confidence/time"),
                ("A", "Underdetermined"),
                ("conf", "Confidence/time"),
                ("uv", "Malformed"),
            ]:
                packet = {k: src[k].copy() for k in src.files}
                packet[field][0] = {"A": 0, "seconds": 3.0, "conf": -1.0, "uv": np.nan}[field]
                f = io.BytesIO()
                np.savez(f, **packet)
                f.seek(0)
                with self.assertRaisesRegex(ValueError, problem):
                    load_obs(f)

    def test_gauge(self):
        # A non-symmetric point, including both signs, with no view at or near the origin.
        d = self.obs()
        expected = np.array([0.213, -0.543, 0.715])
        observed = np.array([[-0.213, -0.715], [-0.543, -0.715]]) * 280 + d["b"]
        d["uv"][:] = observed[:, None]
        self.assertLess(float(abs(triangulate(d, False)[0] - expected).max()), 1.0e-10)
        d["conf"][:] = 0
        with self.assertRaisesRegex(ValueError, "No observable"):
            triangulate(d)

    def test_paired_views(self):
        for clip in CORE:
            a = self.obs("clean", clip)
            b = self.obs("three", clip)
            np.testing.assert_array_equal(a["uv"], b["uv"][:, :2])
            c = self.obs("noise3", clip)["uv"]
            np.testing.assert_array_equal(c, self.obs("noise3x3", clip)["uv"][:, :2])
            np.testing.assert_array_equal(c, self.obs("noise3tag", clip)["uv"][:, :, :56])
            x = self.obs("blind", clip)
            assert int((x["conf"] == 0).sum()) == 28
            self.assertEqual(np.count_nonzero(x["uv"][x["conf"] == 0]), 0)
            for mode in ("clean", "side_top", "three"):
                d = self.obs(mode, clip)
                adopted = self.r.markers(d["kps"])
                observed = adopted.points(*adopted.truth(root, clip))
                self.assertLess(float(norm(triangulate(d, False)[0] - observed).max()), 1e-10)

    def test_swaps(self):
        raw = self.obs("swap")
        fixed, frames = restore_sides(raw)
        self.assertEqual(frames, list(range(19, 26)))
        np.testing.assert_array_equal(fixed, self.obs()["uv"])
        self.assertEqual(restore_sides(self.obs())[1], [])

    def test_independent_twist(self):
        # Rotate only the forearm about elbow-wrist. Hold the wrist and hand
        # fixed by the child's inverse turn. No extra point lies on this radius.
        r = self.r.markers(self.obs()["kps"])
        g, p = r.truth(root, "run")
        G, P = g[22:23], p[22:23]
        k = r.index("RadiusR")
        other = G.copy()
        rot = Rotation.from_rotvec(G[0, k, :, 1] * np.pi / 6).as_matrix()
        other[:, k] = rot @ G[:, k]
        y = norm(r.points(G, P) - r.points(other, P)).max()
        self.assertLess(y, 1e-9)
        self.assertAlmostEqual(float(angle(G[:, k], other[:, k])[0]), 30.0, places=3)
        r.markers(self.obs("tagged")["kps"])
        z = norm(r.points(G, P) - r.points(other, P)).max() * 1000
        self.assertAlmostEqual(float(z), 80 * np.sin(np.pi / 12), places=3)
        A = self.archive
        ids = A.patch("R")[0]
        j = A.bones.index("RadiusR")
        mat = A.mat[A.clips["run"][0] + 22 * 4].copy().reshape(32, 4, 3)
        skin = A.weights[ids]
        original = skin @ mat.reshape(128, 3)
        path, translation = pose_path(A.book["clips"]["run"], 35)
        axis = C @ path[22]
        pivot = (path[22] @ P[0, k] + translation[22]) @ C.T
        R = axis @ rot @ axis.T
        mat[j, :3] = mat[j, :3] @ R.T
        mat[j, 3] = (mat[j, 3] - pivot) @ R.T + pivot
        skin_mm = norm(skin @ mat.reshape(128, 3) - original).max() * 1000
        self.assertGreater(float(skin_mm), 1.0)
        write(
            root / "trials/twist.json",
            dict(
                clip="run",
                frame=22,
                bone="RadiusR",
                deg=30,
                baseline_mm=float(y * 1000),
                tag_mm=float(z),
                patch_max_mm=float(skin_mm),
            ),
        )

    def test_half_frame_from_local_rotations(self):
        # A half-frame interpolation independent of Godot, using slerp as the
        # normalized chord midpoint. No raw skeleton poses are blended in world space.
        from pack import tracks

        r = self.r
        with np.load(root / "stock/world/leapLeft360.npz") as data:
            track = tracks(r, data["G"], data["P"]).astype(float)
        p, q = np.split((track[61] + track[62]) / 2, [3], axis=-1)
        global_rot = Rotation.from_quat(q).as_matrix()
        for i, j in enumerate(r.parent[1:], 1):
            p[i] = p[j] + global_rot[j] @ p[i]
            global_rot[i] = global_rot[j] @ global_rot[i]
        folder = root / "logs" / read(root / "measure/coverage.json")["source"]
        hdr = read(folder / "skin.json")
        offset = hdr["clips"]["world/leapLeft360/stock"][0] + 246
        m = np.memmap(folder / "skin.bin", dtype="<f4", mode="r").reshape(-1, 32, 4, 3)[offset]
        mat = m[[hdr["names"].index(b) for b in r.names]]
        heads = np.einsum("ij,ijk->ik", r.P @ C.T, mat[:, :3]) + mat[:, 3]
        self.assertLess(float(norm(p - heads).max()), 0.00001)
        z = np.load(root / "measure/world/leapLeft360/stock.npz")
        self.assertGreater(z["marker"][246].max(), 1000.0)
        self.assertLess(z["marker"][::4].max(), 300.0)

    def test_cannot_reach(self):
        points = self.archive.chain("run", "R")[0].copy()
        lengths = norm(np.diff(points[0], axis=0))
        reach(points, lengths)
        points[1, 2, 0] += 2.0
        with self.assertRaisesRegex(ValueError, "Unreachable"):
            reach(points, lengths)

    def test_status_not_subtraction(self):
        f = np.array([1, 4, 0, 6], dtype=int)
        ref = np.array([1, 1, 6, 2], dtype=int)
        report = mask_report(f, ref)
        self.assertEqual(report["kept"]["total"], 2)
        self.assertEqual(report["gone"]["total"], 2)
        self.assertEqual(report["new"]["total"], 2)
        self.assertEqual(runs_of(np.array([2, 0, 0, 2, 2]), True), [[3, 0, 2]])

    def test_anchor_once(self):
        # If the game path is applied twice, the run endpoint moves by metres.
        d = self.obs("world")
        raw_local = self.obs()
        xl = triangulate(raw_local, False)[0]
        xw = triangulate(d, False)[0]
        c = self.archive.book["clips"]["run"]
        R, T = pose_path(c, len(xl))
        self.assertLess(float(norm(mv(R[:, None], xl) + T[:, None] - xw).max()), 1e-6)
        self.assertGreater(float(norm(mv(R[:, None], xw) + T[:, None] - xw).max()), 2.0)

    def test_full_reruns(self):
        for key in METHODS:
            copies = list((root / ("repeat-" + key)).glob("*/*.npz"))
            self.assertEqual(len(copies), 1 if key == "stock" else 3)
            for path in copies:
                with np.load(path) as a, np.load(root / key / path.parent.name / path.name) as b:
                    for part in ("G", "P", "obs"):
                        np.testing.assert_array_equal(a[part], b[part])

    def test_pose_not_camera_truth(self):
        # Pass only the rest model and images, no name, time labels or game path.
        packet = self.obs("clean", "alert")
        r = Rig(root).markers(packet["kps"])
        g, p = estimate(r, packet)[:2]
        packet["uv"][:, 0, :, 0] -= 28.0
        g1, p1 = estimate(r, packet)[:2]
        self.assertLess(float(abs(p1[:, 1:] - p[:, 1:] - [0.1, 0.0, 0.0]).max()), 1e-6)
        self.assertLess(float(abs(g - g1).max()), 1e-5)

    def test_thresholds(self):
        rows = self.result["groups"]["all"]
        self.assertEqual(rows["ref"]["flags"]["present"]["total"], 543)
        self.assertEqual(self.result["episodes"], 40)
        self.assertEqual(rows["kin"]["flags"]["new"].get("total", 0), 0)
        self.assertLess(rows["kin"]["key_marker_mm"][1], 0.01)
        self.assertLess(rows["kin"]["marker_mm"][1], 2.0)
        for clip in ("alert", "strike"):
            ref = read(root / "measure/clean" / clip / "ref.json")
            kin = read(root / "measure/clean" / clip / "kin.json")
            self.assertTrue(kin["order"])
            self.assertLessEqual(kin["drift_mm"] - ref["drift_mm"], 2)
            self.assertEqual(kin["flags"]["new"]["total"], 0)
            if clip == "strike":
                self.assertLessEqual(abs(kin["strike"]["shift"]), 1)
        self.assertEqual(self.result["joins"]["kin"]["over"], 0)


if __name__ == "__main__":
    root, archive = map(Path, sys.argv[1:3])
    unittest.main(argv=[sys.argv[0]], verbosity=2)
