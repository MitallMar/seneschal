"""Motion01. No edits to assets, no writes to the index."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import library_motion as lib


class Sample(unittest.TestCase):
    def setUp(self):
        self.ref = "DI-0005@stride01"
        self.model = {"clips": {"F03_Sidestep": {"seconds": 1.0}}}
        self.c = {
            "role": "StepR",
            "duration": 1,
            "root": [[0, 0, 0, 0], [1, -0.32, 0, 0]],
            "contacts": {"L": [[0, 0.25]]},
        }
        self.book = {
            "roles": {"StepR": "F03_Sidestep"},
            "rate": 1,
            "parent_scale": 1.38,
            "clips": {"F03_Sidestep": self.c},
        }

    def process(self):
        return lib.route_data(self.model, self.book, self.ref)

    def test_scale_once(self):
        self.assertAlmostEqual(self.process()["StepR"]["shift"], 0.4416)

    def test_missing_clip(self):
        self.model["clips"]["extra"] = {}
        with self.assertRaises(ValueError):
            self.process()

    def test_bad_role(self):
        self.c["role"] = "StepL"
        with self.assertRaises(ValueError):
            self.process()

    def test_time(self):
        self.c["root"][-1][0] = 0.9
        with self.assertRaises(ValueError):
            self.process()

    def test_contact(self):
        self.c["contacts"]["L"][0][1] = 2
        with self.assertRaises(ValueError):
            self.process()

    def test_bad_scale(self):
        self.book["parent_scale"] = 0
        with self.assertRaises(ValueError):
            self.process()

    def test_unknown_family(self):
        self.assertEqual(lib.plan_family({"profiles": {}}, "Новая")["mode"], "new")

    def test_separate(self):
        x = {"family": "T", "rigs": [], "clips": {"Walk": {}}}
        self.assertEqual(lib.compare(x, dict(x, family="Other"))["level"], "separate")

    def test_version(self):
        with self.assertRaises(ValueError):
            lib.select({"entries": {}}, "Перевозчик")

    def test_missing_rig(self):
        x = {"family": "T", "rigs": [], "clips": {"Walk": {}}}
        self.assertEqual(lib.compare(x, x)["level"], "insufficient")


@unittest.skipUnless((lib.ROLL / "Spring/Hound.glb").is_file(), "Локальные выпуски")
class Field(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = lib.build()
        cls.e = cls.s["entries"]

    def test_integrity(self):
        self.assertFalse(self.s["warnings"])
        for r in self.e.values():
            self.assertTrue(r["source"])

    def test_roll(self):
        self.assertEqual(sum(len(x["extra"]) for x in self.s["extra"]), 5)
        self.assertNotIn("spring", self.e["DI-0001@v11"]["clips"])

    def test_stride(self):
        rows = [self.e[key + "@stride01"] for key in lib.STRIDE]
        self.assertEqual([len(x["clips"]) for x in rows], [20, 19, 18, 17])
        self.assertEqual([len(x["added"]) for x in rows], [16, 16, 11, 7])
        self.assertFalse(any(x["changed"] for x in rows))
        self.assertEqual(sum(x["joins"] for x in rows), 460)
        self.assertEqual(sum(x["windows"] for x in rows), 1848)

    def test_approval_scope(self):
        r = self.e["DI-0005@stride01"]
        self.assertTrue(lib.author_decision(r))
        wrong = dict(r, source=dict(r["source"], motion={"sha": "0" * 64}))
        self.assertFalse(lib.author_decision(wrong))
        self.assertFalse(self.e["DI-0005@ford01"]["author_motion"])

    def test_transfer(self):
        z = lib.explain(self.s, "DI-0001@v11", "DI-0002@v09")
        self.assertEqual(z["level"], "adapt")
        self.assertEqual(len(z["pairs"]), 25)
        self.assertFalse(any(c["tracks"] for c in z["pairs"]))

    def test_steps(self):
        z = lib.plan_family(self.s, "Косоходы", "StepR")
        self.assertEqual(len(z["candidates"]), 4)
        self.assertEqual(len(z["common"]), 10)
        r = lib.explain(self.s, "DI-0004@stride01", "DI-0005@stride01")
        step = next(k for k in r["pairs"] if k["role"] == "StepR")
        self.assertTrue(step["contacts"])
        self.assertFalse(step["path"])

    def test_new_action(self):
        self.assertEqual(
            lib.plan_family(self.s, "Лобачи", "Плавание")["mode"], "new_action"
        )
        self.assertEqual(len(self.s["profiles"]["Лобачи"]["common"]), 6)

    def test_static(self):
        self.assertFalse(self.e["DI-0024@shape01"]["clips"])

    def test_reject_swapped_route(self):
        c = lib.di.read_catalog()["DI-0005"]
        v = lib.di.version(c, "stride01")
        wrong = dict(
            v,
            files=[
                dict(f, sha256="0" * 64) if f["slot"] == "motion" else f
                for f in v["files"]
            ],
        )
        with self.assertRaises(ValueError):
            lib.read_di(c, wrong, lib.di.Files(lib.di.DEFAULT_ART))


if __name__ == "__main__":
    unittest.main(verbosity=2)
