"""Synthetic challenges, then the optional read-only HoundTurn02 acceptance."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from episodes import intervals, ticks, examples, expand, samples, episodes, verify, text_report, sampling
from geometry import detect, groups
from shell import axis_distance
from motion import Archive, np, measure
from limits import project, reach

ARCHIVE = Path(sys.argv.pop(1)) if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else None


class Boundaries(unittest.TestCase):
    def test_runs(self):
        self.assertEqual(intervals([1, 0, 1, 1, 6, 6, 1]), [[0,0,1],[2,3,1],[4,5,6],[6,6,1]])
        self.assertEqual(intervals([1, 0, 1, 1, 6, 6, 1], True), [[6,0,1],[2,3,1],[4,5,6]])
        self.assertEqual(intervals([1,1,1], True), [[0,2,1]])
        self.assertEqual(intervals([0,0,0], True), [])
        self.assertEqual(intervals([1,2], True), [[0,0,1],[1,1,2]])
        self.assertEqual(ticks(4,1,5), [4,0,1])

    def test_decode(self):
        header = "Все интервалы (тест)\n"
        size = {("walk", "R"): 5}
        def decode(line, loop=True):
            return expand(header+line, size, {"walk"} if loop else set())["walk", "R"]
        self.assertEqual(decode("walk R 4 1 0"), [4,0,0,0,4])
        with self.assertRaisesRegex(ValueError, "seam"):
            decode("walk R 4 1 0", False)
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            decode("walk R 4 0 0.25\nwalk R 1 0.25 1")
        for bad in ["walk R 1 0 1.25", "walk R 1 0.1 0.5", "walk R 3 0 0", "walk R 4 -1 0"]:
            with self.assertRaisesRegex(ValueError, "Invalid interval"):
                decode(bad)

    def test_rare_and_median(self):
        events = [dict(code=1, severity=v, samples=n) for n, v in enumerate([8,1,100,9,10])]
        events.append(dict(code=4, severity=61., samples=1))
        self.assertEqual(examples(events), {1: dict(worst=2, typical=3), 4: dict(worst=5, typical=5)})

    def test_free_only(self):
        # The same two opposite right angles while free, planted, and at exactly 30 mm.
        p = np.array([[0,0,1],[0,0,.8],[0,0,.6],[0,-.08,.6],[0,-.08,.5]])
        group = np.stack([p,p,p])
        group[2,3:,1] = -.03
        _, _, score, eligible = measure(group, np.array([False, True, False]))
        self.assertEqual(score.tolist(), [90.,90.,90.])
        self.assertEqual(eligible.tolist(), [True,False,False])
        group[0,2] = group[0,1]
        with self.assertRaisesRegex(ValueError, "Degenerate"):
            measure(group, np.zeros(3, bool))

    def test_axes(self):
        # Skew, end-to-end, parallel and intersecting axes.
        p = np.array([[0,0,0],[0,0,0],[1,0,0],[.5,-1,.1],[.5,1,.1]])
        cases = np.stack([p,p,p,p])
        cases[1,3:] = [[1.1,0,0],[2.,0,0]]
        cases[2,3:] = [[0,.1,0],[1,.1,0]]
        cases[3,3:,2] = 0
        np.testing.assert_allclose(axis_distance(cases), [100,100,100,0], atol=1e-8)

    def test_reach_and_pole(self):
        x = np.array([[[0.,0,0],[1,1,0],[2,0,0],[3,0,0],[4,0,0]]]*2)
        lengths = np.array([np.sqrt(2.),np.sqrt(2.),1.,1.])
        x[1,1,1] = -1
        out = reach(x, lengths)
        self.assertAlmostEqual(out["pole_step_deg"][1], 180)
        self.assertLess(out["length_error_mm"].max(), 1e-8)
        x[0,1,1] = 0
        with self.assertRaisesRegex(ValueError, "Undefined elbow"):
            reach(x, lengths)
        x[0,2,0] = 3
        with self.assertRaisesRegex(ValueError, "Unreachable"):
            reach(x, lengths)

    def test_projection(self):
        for span, tilt in ((16,49),(32,54)):
            a = np.radians(tilt)
            data = np.array([[1.,0,0],[0,np.sin(a),np.cos(a)],[0,np.cos(a),-np.sin(a)]])
            np.testing.assert_allclose(project(data,0,span), [1080/span,0,1080/span], atol=1e-9)
            np.testing.assert_allclose(project([[0.,0,1]],90,span), [1080/span], atol=1e-9)

    def test_cross(self):
        points = np.array([[0.,0,0],[1,0,0],[0,1,0],[.1,.1,-1],[.1,.1,1],[.3,.3,1]])
        faces = np.array([[0,1,2],[3,4,5]])
        frames = np.stack([points]*34)
        frames[1:-1,3,2] = .5
        frames[2,3,2] = 0  # touching, without a strict crossing
        self.assertEqual(list(detect(frames, faces, groups(points, faces))), [(0,0,1),(33,0,1)])
        faces[1,2] = 0
        self.assertFalse(list(detect(frames, faces, groups(points, faces))))


@unittest.skipUnless(ARCHIVE, "pass HoundTurn02 to run archive tests")
class Hound(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = Archive(ARCHIVE)
        cls.rows = samples(cls.data)
        cls.events = episodes(cls.rows)
        cls.report = text_report(cls.rows, cls.events, examples(cls.events))

    def test_roundtrip(self):
        self.assertEqual(verify(self.report, self.data), 13450)
        self.assertEqual(len(self.events), 40)
        self.assertEqual(sum(e["samples"] for e in self.events), 543)
        self.assertEqual(sum(e["a"] > e["b"] for e in self.events), 2)
        for i in range(len(self.events)):
            lines = self.report.splitlines()
            del lines[-1-i]
            with self.assertRaisesRegex(ValueError, "Coverage mismatch"):
                verify("\n".join(lines), self.data)

    def test_wrong_region_and_side(self):
        for changed in ("miss L 2", "miss R 1", "miss L 4"):
            with self.assertRaisesRegex(ValueError, "Coverage mismatch"):
                verify(self.report.replace("miss L 1 9.75", changed+" 9.75"), self.data)

    def test_challenges(self):
        with patch.dict(self.data.cross["Hound02"]["miss"], {"L":[]}), self.assertRaisesRegex(ValueError, "Card"):
            samples(self.data)
        with patch.dict(self.data.survey["run"]["R"]["after"]["double"], {"60":[]}), self.assertRaisesRegex(ValueError, "Angle mismatch"):
            samples(self.data)
        with patch("motion.digest", return_value="0"*64), self.assertRaisesRegex(ValueError, "SHA-256"):
            Archive(ARCHIVE)

    def test_phases(self):
        decimated = sampling(self.events, self.rows)
        self.assertEqual([len(x["missed"]) for x in decimated["60"]], [1,0,2,1])
        missing = self.events[decimated["60"][0]["missed"][0]]
        self.assertEqual((missing["clip"],missing["side"],missing["a"],missing["b"]), ("trotRun","R",125,125))
        self.assertFalse(any(np.any(r["flags"][r["stance"]]) for r in self.rows.values()))

    def test_original(self):
        before = samples(self.data, True)
        self.assertEqual(sum(int(np.count_nonzero(r["flags"] & 3)) for r in before.values()), 586)
        self.assertEqual(sum(int(np.count_nonzero(r["flags"] & 4)) for r in before.values()), 668)
        for key in before:
            self.assertFalse(self.rows[key]["flags"].any())
            apex = next(v["t"] for v in self.data.book["clips"][key[0]]["events"] if v["name"] == "apex")
            self.assertAlmostEqual(self.rows[key]["angle"][round(240*apex),1], 12, delta=.1)


if __name__ == "__main__":
    unittest.main()
