"""Offline unit tests. Pass a run directory to also recalculate the Shift26 evidence."""
from pathlib import Path
import math
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gallery import validate
from measure import distance, file_hash, grounded, segment, transfer
from run import checked, load

RUN = Path(sys.argv.pop(1)) if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else None


class Tests(unittest.TestCase):
    def test_hash_rejects_neighbor(self):
        p = Path(__file__).resolve()
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            checked(p.parent, dict(file=p.name, sha256=file_hash(p.with_name("run.py"))))

    def test_anchor_intervals(self):
        self.assertTrue(grounded({"phase_offset": .5}, {"stance": .4}, .5))
        self.assertFalse(grounded({"phase_offset": .5}, {"stance": .4}, 0))
        for spans in ([.2, .5], [[.2, .5], [.7, .9]]):
            self.assertTrue(grounded({"air": spans}, {"air": "air"}, .2))
            self.assertFalse(grounded({"air": spans}, {"air": "air"}, .3))
        self.assertTrue(grounded({"g": [1, 1]}, {"ground": "g"}, 1))

    def test_curves(self):
        for curve in ["linear", "cubic", "quadratic", "smooth", "ease"]:
            values = [distance(curve, x/40) for x in range(41)]
            self.assertEqual(values, sorted(values))
            self.assertEqual((values[0], values[-1]), (0, 1))
        self.assertAlmostEqual(distance("smooth", .25), 0)

    def test_skin_and_anchor_independent(self):
        s = dict(segments={"move": dict(clip="run", delta=[.02, 0], min_feet=1)},
                 limit_mm=4, points={"toe": {}})
        rows = [dict(bottom=0, feet={"toe": [-i*.01, 0., 0.]}) for i in range(3)]
        def issues():
            return segment(s, "move", rows, 2/60, {}, {})[0]["issues"]
        self.assertEqual(issues(), [])
        rows[1]["bottom"] = -.01
        self.assertEqual(issues(), ["skin"])
        rows[1]["bottom"] = 0
        rows[1]["feet"]["toe"][0] = 0
        self.assertEqual(issues(), ["drift"])
        rows.pop()
        with self.assertRaisesRegex(ValueError, "неполная"):
            issues()

    def test_missing_tick_with_equal_count(self):
        s = dict(segments={"s": dict(clip="x", watch=["toe"], min_feet=1)},
                 limit_mm=4, points={"toe": {}}, keep_keys=True)
        rows = [dict(bottom=0, feet={"toe": [0., 0., 0.]})] * 3
        r, _ = segment(s, "s", rows, 2/60, {"toe": [0, .02, 2/60]},
                       {("x", "toe", "rotation"): ([0, 1/60, 2/60], None, None)})
        self.assertEqual(r["issues"], ["keys:toe"])

    def test_claw_is_exception_but_leg_is_not(self):
        rule = {"from": "a", "to": "b", "segments": ["walk"], "allow": ["claw"], "tolerance_mm": .01}
        models = {k: {"segments": {"walk": {"clip": k}}} for k in "ab"}
        tracks = {k: {(k, "claw", "rotation"): k, (k, "foot", "rotation"): 0} for k in "ab"}
        points = {k: {"walk": {(0, "foot"): (0, 0, 0)}} for k in "ab"}
        def issues():
            return transfer(rule, models, tracks, points)["issues"]
        self.assertEqual(issues(), [])
        tracks["b"]["b", "foot", "rotation"] = 1
        self.assertEqual(issues(), ["channels:walk"])
        points["b"]["walk"][0, "foot"] = (.001, 0, 0)
        self.assertEqual(issues(), ["channels:walk", "position"])


@unittest.skipUnless(RUN, "provide a Shift26 run with --studio --challenge")
class Evidence(unittest.TestCase):
    def test_shift26(self):
        r = load(RUN/"report.json")
        self.assertTrue(r["passed"])
        self.assertEqual(r["coverage"], "listed_clips")
        self.assertTrue(all(r["controls"]["checks"].values()))
        self.assertEqual(len(r["frames"]), 331)
        self.assertEqual(validate(RUN, load(RUN/"shots.json")), r["frames"])
        self.assertAlmostEqual(r["roof"]["clearance_mm"], 12.36, places=2)
        self.assertEqual(r["roof"]["samples"], 825)
        for obj in r["models"]:
            self.assertEqual(file_hash(RUN/"stage"/(obj["id"]+".glb")), obj["sha256"])
        data = load(RUN/"samples.json")
        # Independent check on all anchors including the aerial phase.
        for key, expected in (("F02", -.753), ("RAW", -7.076)):
            y = min(v[1] for f in data[key]["samples"]["move"] for v in f["feet"].values())
            self.assertAlmostEqual(y * 1000, expected, places=3)
        self.assertEqual(len(data["F02"]["tracks"]["move"]["upper.R1"]), 19)
        self.assertEqual(len(data["RAW"]["tracks"]["move"]["upper.R1"]), 18)
        for label in ["move", "brake"]:
            left, right = [data[k]["samples"][label] for k in ("F01", "F03")]
            for a, b in zip(left, right, strict=True):
                self.assertEqual(len(a["feet"]), 8)
                for k, v in a["feet"].items():
                    self.assertLess(math.dist(v, b["feet"][k]), .00001)
            self.assertEqual(r["transfers"][0]["channels"][label]["same"], 93)
        self.assertEqual(r["transfers"][0]["samples"], 1648)


if __name__ == "__main__":
    unittest.main()
