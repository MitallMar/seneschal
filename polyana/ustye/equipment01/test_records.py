"""Portable checks of the common operations. Fixtures are synthetic, in memory only."""

import sys
import unittest
from copy import deepcopy
from pathlib import Path
from typing import ClassVar

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1] / "codex-skills/packages/equipment-workshop/scripts"
sys.path.insert(0, str(SCRIPTS))
from equipment import guides, joints, mirror, outfit
from equipment.common import sha
from equipment.records import BOOK, index
from equipment.signatures import digest
from equipment.trace import match_faces

# Only a test file is used as a receipt. No real exception is granted.
PROOF = Path(__file__).resolve()
HASH = sha(PROOF)


class Guides(unittest.TestCase):
    def test_trace_after_export(self):
        triangles = np.array(
            [[[0, 0, 0], [1, 0, 0], [0, 2, 0]], [[1, 0, 0], [1, 2, 0], [0, 2, 0]]],
            dtype=float,
        )
        changed = triangles[::-1, ::-1].copy()
        ix, err = match_faces(triangles, changed, 0.0001)
        self.assertEqual(list(ix), [1, 0])
        self.assertEqual(err, 0)
        changed[0, 0, 0] += 0.5
        changed[0, 1, 0] -= 0.5
        with self.assertRaisesRegex(ValueError, "despite matching centre"):
            match_faces(triangles, changed, 0.0001)
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            match_faces(triangles[[0, 0]], triangles[[0, 0]], 0.0001)

    def test_locked(self):
        z = np.arange(6.0)
        outer = np.array([4, 5, 4, 10, 9, 13])
        m, b = guides.locked_line(z, outer, 5)
        self.assertAlmostEqual(m, np.tan(np.deg2rad(5)))
        self.assertAlmostEqual(min(m * z + b - outer), 0)
        self.assertEqual(list(guides.locked_line(z, outer, 0)), [0, 13])
        np.testing.assert_allclose(
            guides.blend_guide([-65, -20, 0, 20, 42.5, 65], 20, 65),
            [0, 1, 1, 1, 0.5, 0],
        )

    def test_full_band(self):
        grid = np.ones((9, 4))
        grid[2, 0] = 4
        covered = guides.band_envelope(np.arange(9), grid, 4)
        self.assertEqual(grid[4, 0], 1)
        self.assertEqual(covered[4, 0], 4)
        self.assertEqual(covered[5, 0], 1)
        self.assertEqual(guides.band_envelope(np.arange(9), grid, 4, 1)[5, 0], 4)

    def test_bad_guide(self):
        for z, y, a in (
            ([0, 0, 1], [1, 2, 3], 4),
            ([0, 1, 2], [0, np.nan, 2], 0),
            ([2, 1, 0], [1, 2, 3], 5),
            ([0, 1, 2], [1, 2], 5),
            ([0, 1, 2], [1, 2, 3], 90),
        ):
            with self.assertRaises(ValueError):
                guides.locked_line(z, y, a)

    def test_actual_sections(self):
        def check(bump=0, tilt=0, side=0, end=1.99):
            v = np.array(
                [
                    [x + side * (z == 1), y + bump * (z == 1) + tilt * z, z]
                    for z in range(3)
                    for x, y in [(-1, 0), (0, -2), (1, 0)]
                ]
            )
            f = np.array([[0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4]])
            return guides.check_edge(
                v[np.vstack([f, f + 3])],
                np.linspace(0.1, end, 90),
                tolerance_mm=0.3,
                max_lean_deg=5,
            )

        self.assertLess(check()["max_mm"], 1e-8)
        for kwargs in ({"bump": 1}, {"tilt": 0.2}, {"side": 1}, {"end": 2.1}):
            with self.assertRaisesRegex(
                ValueError, "outside tolerance|missing section"
            ):
                check(**kwargs)


class Mirror(unittest.TestCase):
    def setUp(self):
        self.s = mirror.plane([1, 0, 0], 10)
        self.a = np.eye(4)
        self.a[:3, 3] = [14, 3, 7]
        self.b = np.eye(4)
        self.b[:3, 3] = [6, 3, 7]
        self.b[:3, :3] = Rotation.from_euler("Z", 0.31).as_matrix()

    def test_arbitrary_roll_and_offset(self):
        pair = mirror.calibrate(
            [self.a, self.b], {}, {0: 1}, self.s, tolerance_mm=1e-6
        )[0]
        self.assertEqual(pair["head_mm"], 0)
        m = pair["local"]
        q = np.array([0.3, -0.2, 0.4])
        z = mirror.rotation(m, Rotation.from_rotvec(q).as_matrix())
        w = self.b[:3, :3] @ z @ self.b[:3, :3].T
        r = self.s[:3, :3]
        np.testing.assert_allclose(w, r @ Rotation.from_rotvec(q).as_matrix() @ r)
        np.testing.assert_allclose(
            Rotation.from_matrix(z).as_rotvec(), mirror.vector(m, q, axial=True)
        )
        np.testing.assert_allclose(
            mirror.vector(m, q), -mirror.vector(m, q, axial=True)
        )
        reflected = mirror.reflect_mount(self.s, self.a)
        np.testing.assert_allclose(reflected[:3, 3], self.b[:3, 3])
        self.assertAlmostEqual(np.linalg.det(reflected[:3, :3]), -1)

    def test_refusals(self):
        for field in ("parent", "plane", "handedness", "axis", "scale", "mount"):
            b = self.b.copy()
            with self.subTest(field), self.assertRaises(ValueError):
                if field == "mount":
                    mirror.reflect_mount(self.s, self.a, b)
                if field == "scale":
                    b[2, 2] = 1.01
                if field == "handedness":
                    b[2, 2] = -1
                if field == "plane":
                    b[0, 3] += 1
                mirror.calibrate(
                    [self.a, b],
                    {0: 2, 1: 3} if field == "parent" else {},
                    {0: 1},
                    self.s,
                    tolerance_mm=0.01,
                    expected=self.s[:3, :3] if field == "axis" else None,
                )


class Limits(unittest.TestCase):
    body: ClassVar[dict] = {
        "frame": "ankle-ZXY",
        "ranges": {"free": [-32, 52], "load": [-39, 50], "roll": [-18, 27]},
    }
    shoe: ClassVar[dict] = {
        "frame": "ankle-ZXY",
        "ranges": {"free": [-27, 30], "load": [-31, 35], "roll": "free"},
    }
    plate: ClassVar[dict] = {
        "frame": "ankle-ZXY",
        "ranges": {"free": [-31, 49], "load": [-37, 48], "roll": "free"},
    }

    def test_remove_layer_and_phases(self):
        p = joints.envelope(self.body, {"plate": self.plate, "shoe": self.shoe})
        self.assertEqual(p["ranges"]["free"], [-27, 30])
        self.assertEqual(
            joints.envelope(self.body, {"plate": self.plate})["ranges"]["free"],
            [-31, 49],
        )
        self.assertEqual(joints.envelope(self.body, {})["ranges"], self.body["ranges"])
        w = joints.load_weight([0, 2, 4, 6, 15, 33, 35, 38], [[0, 2], [35, 38]], 4)
        np.testing.assert_allclose(w, [1, 1, 0.5, 0, 0, 0.5, 1, 1])
        np.testing.assert_allclose(
            joints.phase_bounds(p, "free", "load", w)[2], [-29, 32.5]
        )
        np.testing.assert_allclose(joints.load_weight([0, 10], [], 4), [0, 0])

    def test_unknown_not_unrestricted(self):
        p = joints.envelope(
            self.body, {"new": {"frame": "ankle-ZXY", "ranges": {"free": "free"}}}
        )
        self.assertEqual(p["unknown"], {"load": ["new"], "roll": ["new"]})
        with self.assertRaisesRegex(ValueError, "unknown joint"):
            joints.phase_bounds(p, "free", "load", 0.01)
        np.testing.assert_allclose(joints.phase_bounds(p, "free", "load", 0), [-32, 52])

    def test_soft_stop(self):
        y = joints.softness(np.arange(-50, 51), -10, 15)
        self.assertTrue((np.diff(y) >= 0).all())
        self.assertEqual((min(y), y[50], max(y)), (-10, 0, 15))
        self.assertLess(y[65], 15)
        self.assertGreater(y[40], -10)

    def test_conflicts(self):
        for row in (
            {"frame": "wrong", "ranges": {}},
            {"frame": "ankle-ZXY", "ranges": {"free": [60, 68]}},
            {"frame": "ankle-ZXY", "ranges": {"typo": [1, 2]}},
        ):
            with self.assertRaises(ValueError):
                joints.envelope(self.body, {"bad": row})
        for v in (None, [[3, 1]], [[2, 4], [4, 6]]):
            with self.assertRaises(ValueError):
                joints.load_weight(1, v, 4)
        with self.assertRaises(ValueError):
            joints.softness(np.nan, -10, 10)

    def test_least_restrictive(self):
        trial = {"cap": 103, "rest_hits": 0, "hits": {"boot": 2}}
        ok = {"cap": 97, "rest_hits": 0, "hits": {"boot": 0, "bare": 0, "shoe": 0}}
        names = ["boot", "bare", "shoe"]
        self.assertEqual(joints.select_cap([trial, ok], names), 97)
        for rows in (
            [trial],
            [dict(ok, rest_hits=1)],
            [dict(ok, hits={"bare": 0})],
            [trial, dict(ok, cap=110)],
            [dict(ok, hits={"bare": False})],
        ):
            with self.assertRaises(ValueError):
                joints.select_cap(rows, names)


def sample():
    def mesh(name):
        return {
            "shape": digest(name),
            "deformation": digest("rig"),
            "file": digest([name, "steel"]),
            "clips": digest("animation"),
        }

    def item(name, on):
        return {
            "ref": name + "@1",
            "sides": ["center"],
            "on": [on],
            "detail": mesh(name),
            "lod": mesh(name + "low"),
            "mount": digest(name + "mount"),
            "guide": digest("guide"),
            "outer": "mesh",
            "weights": "none",
            "limits": "none",
            "displacement": "none",
        }

    return {
        "body": mesh("body"),
        "identity": ["base@1", "bind", "source"],
        "bind": digest("bind"),
        "pose": mesh("body"),
        "method": "bvh-1",
        "sampling": {"clips": ["Turn"], "hz": 120, "rest": True},
        "views": ["inventory", "field16", "back"],
        "states": ["on", "off", "transitions"],
        "items": {
            "shell": item("shell", "body"),
            "strap": item("strap", "shell"),
            "pack": item("pack", "strap"),
            "axe": item("axe", "body"),
        },
    }


def receipts(s):
    return {
        name: {"key": row["key"], "result": "pass", "proof": str(PROOF), "sha256": HASH}
        for name, row in outfit.build(s)["checks"].items()
    }


class Recheck(unittest.TestCase):
    def setUp(self):
        self.a = sample()
        self.b = deepcopy(self.a)
        self.proof = receipts(self.a)

    def changes(self):
        return outfit.recheck(self.a, self.b, self.proof)["repeat"]

    def test_finish_only(self):
        self.b["items"]["shell"]["lod"]["file"] = digest("paint")
        self.assertEqual(set(self.changes()), {"visual", "delivery/shell"})

    def test_displacement(self):
        self.a["items"]["shell"]["displacement"] = digest("shader")
        self.b = deepcopy(self.a)
        self.proof = receipts(self.a)
        self.b["items"]["shell"]["detail"]["file"] = digest("map")
        self.assertIn("contact/axe/pack", self.changes())

    def test_transitive(self):
        for change in ("shape", "weights", "mount", "guide", "outer", "sides"):
            self.b = deepcopy(self.a)
            obj = self.b["items"]["shell"]
            if change == "shape":
                obj["lod"]["shape"] = digest("rivet")
            elif change == "sides":
                obj["sides"] = [".L", ".R"]
            else:
                obj[change] = digest("changed")
            changed = self.changes()
            with self.subTest(change):
                self.assertIn("fit/strap", changed)
                self.assertIn("fit/pack", changed)
                self.assertIn("contact/axe/pack", changed)
                self.assertNotIn("fit/axe", changed)
                self.assertNotIn("form/pack", changed)
                self.assertNotIn("contact/body/axe", changed)

    def test_body_variations(self):
        for owner, field in (
            ("body", "shape"),
            ("body", "deformation"),
            ("pose", "clips"),
            ("sampling", "hz"),
            ("items", "limits"),
        ):
            self.b = deepcopy(self.a)
            if owner == "items":
                self.b["items"]["strap"]["limits"] = digest("stop")
            else:
                self.b[owner][field] = 60 if field == "hz" else digest("changed")
            pending = self.changes()
            self.assertTrue(
                all(k in pending for k in self.proof if k.startswith("contact/"))
            )
            self.assertNotIn("form/axe", pending)

    def test_new_and_removed(self):
        self.b["items"]["belt"] = deepcopy(self.b["items"]["strap"])
        self.b["items"]["belt"]["sides"] = [".R", ".L"]
        out = self.changes()
        self.assertEqual(sum(name.startswith("contact/") for name in out), 6)
        self.assertIn("contact/belt/belt", out)
        self.assertIn("visual", out)
        removed = outfit.recheck(self.b, self.a, receipts(self.b))
        self.assertIn("contact/belt/pack", removed["removed"])

    def test_unsupported(self):
        for bad in (["bad"], ["pack"]):
            self.b["items"]["shell"]["on"] = bad
            with self.assertRaisesRegex(ValueError, "unknown support|cyclic"):
                self.changes()
        with self.assertRaisesRegex(ValueError, "proof changed"):
            self.proof["visual"]["sha256"] = "0" * 64
            outfit.recheck(self.a, self.a, self.proof)

    def test_absence_and_failed_proof(self):
        self.assertFalse(outfit.recheck(self.a, self.b)["reuse"])
        self.proof["visual"]["result"] = "fail"
        self.assertEqual(self.changes()["visual"], "previous failure")
        for field in (
            "mount",
            "outer",
            "limits",
            "guide",
            "weights",
            "detail",
            "lod",
            "on",
            "displacement",
        ):
            self.b = deepcopy(self.a)
            self.b["items"]["shell"][field] = None
            with self.subTest(field):
                self.assertIn("unknown", self.changes()["contact/body/shell"])
        self.proof["visual"]["key"] = "a" * 64
        with self.assertRaisesRegex(ValueError, "different inputs"):
            self.changes()

    def test_same_unknown_twice(self):
        self.a["items"]["shell"]["limits"] = None
        self.assertIsNone(outfit.build(self.a)["checks"]["contact/axe/pack"]["key"])
        self.assertIn(
            "unknown", outfit.recheck(self.a, self.a)["repeat"]["contact/axe/pack"]
        )

    def test_hidden_exception(self):
        h = {
            "pair": ["shell", "strap"],
            "parts": ["welt", "seam"],
            "area": "under buckle",
            "side": ["center", "center"],
            "clip": "Turn",
            "frames": [4, 6],
            "mesh": "detail",
            "count": 3,
            "metric": {"name": "depth", "unit": "mm", "value": 0.2},
            "recurs": True,
        }
        initial = outfit.overlap(self.a, h)
        self.assertEqual(initial["status"], "review")
        decision = {
            "key": initial["key"],
            "accepted": True,
            "author": "fixture",
            "reason": "unit test",
            "evidence": str(PROOF),
            "evidence_sha256": HASH,
            "checks": dict.fromkeys(
                (
                    "stable",
                    "hidden",
                    "both_meshes",
                    "all_views",
                    "inventory",
                    "layer_removed",
                    "back",
                    "transitions",
                    "equip_and_remove",
                    "silhouette",
                    "shadow",
                    "motion",
                    "support",
                ),
                True,
            ),
        }
        ok = outfit.overlap(self.a, h, decision)
        self.assertEqual(ok["status"], "accepted-hidden")
        self.assertEqual(ok["raw"]["count"], 3)
        for key in decision["checks"]:
            d = deepcopy(decision)
            d["checks"][key] = False
            self.assertEqual(outfit.overlap(self.a, h, d)["status"], "review")
        for delta in (
            {"frames": [4, 7]},
            {"count": 4},
            {"mesh": "lod"},
            {"area": "elsewhere"},
            {"pair": ["axe", "pack"]},
            {"parts": ["seam", "other"]},
        ):
            self.assertEqual(
                outfit.overlap(self.a, {**h, **delta}, decision)["status"], "review"
            )
        for key in ("views", "states", "pose", "version", "alpha", "remove", "unknown"):
            s = deepcopy(self.a)
            if key in ("views", "states"):
                s[key].append("other")
            elif key == "pose":
                s["pose"]["clips"] = digest("walk")
            elif key == "version":
                s["items"]["shell"]["ref"] = "other@2"
            elif key == "alpha":
                s["items"]["pack"]["lod"]["file"] = digest("transparent")
            elif key == "remove":
                del s["items"]["pack"]
            else:
                s["items"]["strap"]["weights"] = None
            self.assertEqual(outfit.overlap(s, h, decision)["status"], "review")
        self.assertEqual(
            outfit.overlap(
                dict(self.a, identity=["new@2", "bind", "source"]), h, decision
            )["status"],
            "review",
        )
        with self.assertRaisesRegex(ValueError, "changed visibility"):
            outfit.overlap(self.a, h, dict(decision, evidence_sha256="b" * 64))


class Roster(unittest.TestCase):
    def test_coverage_fail_closed(self):
        from equipment import records

        class Fixture:
            root = HERE.parents[2]
            cards: ClassVar[dict] = {
                k: records.read(HERE.parent / "library/catalog" / (k + ".json"))
                for k in BOOK["records"]
            }

            @staticmethod
            def resolve(ref):
                return ref, None

        for missing in ("id", "slot", "revision"):
            bad = deepcopy(BOOK)
            versions = bad["records"]["DI-0052"]["versions"]
            if missing == "id":
                del bad["records"]["DI-0107"]
            elif missing == "slot":
                versions["jacket_hd"]["slots_sha256"] = "0" * 64
            else:
                del versions["jacket_hd"]
            with self.assertRaisesRegex(ValueError, "coverage|changed|revision"):
                index(Fixture(), bad)

    def test_no_archived_code(self):
        self.assertFalse(
            {"limits", "symmetry", "form", "base", "evaluate", "calibrate"}
            & sys.modules.keys()
        )


if __name__ == "__main__":
    unittest.main()
