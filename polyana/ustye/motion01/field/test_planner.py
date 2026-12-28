"""Only in-memory test doubles and read-only copies of real evidence."""

import copy
import hashlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import planner as plan
from equipment import outfit


def mesh():
    return {
        "shape": "initial",
        "file": "initial",
        "deformation": "weights",
        "clips": "clip",
        "finish": "map",
        "maps": [],
        "alpha": [],
    }


def part(name, on):
    return {
        "ref": name + "@1",
        "sides": ["center"],
        "detail": mesh(),
        "lod": mesh(),
        "mount": "mount",
        "guide": "guide",
        "outer": "mesh",
        "on": on,
        "weights": "none",
        "limits": "none",
        "displacement": "none",
    }


def sample():
    return {
        "body": mesh(),
        "pose": mesh(),
        "bind": "bind",
        "sampling": {"clips": ["Climb"], "hz": 120, "rest": False},
        "method": "v1",
        "views": ["front"],
        "states": ["worn"],
        "identity": ["body", "bind", "source"],
        "items": {
            "shirt": part("shirt", ["body"]),
            "plate": part("plate", ["shirt"]),
            "strap": part("strap", ["plate"]),
            "boot": part("boot", ["body"]),
        },
    }


class Rules(unittest.TestCase):
    def setUp(self):
        self.old = sample()
        self.new = copy.deepcopy(self.old)
        self.items = self.new["items"]
        self.proof = hashlib.sha256(b"fixture").hexdigest()
        self.receipts = {
            name: {
                "key": c["key"],
                "proof": "example.json",
                "sha256": self.proof,
                "result": "pass",
            }
            for name, c in outfit.build(self.old)["checks"].items()
        }

    def evaluate(self):
        with patch.object(outfit, "sha", return_value=self.proof):
            verdict = outfit.recheck(self.old, self.new, self.receipts)
        return {
            k: {name for name, _ in rows} for k, rows in plan.classify(verdict).items()
        }

    def test_paint(self):
        self.items["shirt"]["detail"].update(file="red", finish="red")
        self.assertEqual(self.evaluate()["repeat"], {"delivery/shirt", "visual"})

    def test_displacement(self):
        self.items["shirt"]["displacement"] = "height"
        r = self.evaluate()
        self.assertIn("fit/strap", r["repeat"])
        self.assertIn("contact/boot/strap", r["repeat"])
        self.assertIn("fit/boot", r["reuse"])

    def test_lod(self):
        self.items["plate"]["lod"]["shape"] = "wide"
        r = self.evaluate()
        self.assertIn("motion/strap", r["repeat"])
        self.assertIn("contact/boot/plate", r["repeat"])
        self.assertIn("fit/shirt", r["reuse"])

    def test_mount(self):
        self.items["plate"]["mount"] = "lower"
        r = self.evaluate()
        self.assertIn("fit/strap", r["repeat"])
        self.assertIn("form/plate", r["reuse"])
        self.assertIn("contact/body/boot", r["reuse"])

    def test_rig(self):
        self.new["bind"] = "other"
        r = self.evaluate()
        self.assertTrue(
            {"fit/boot", "motion/strap", "contact/body/shirt", "chain", "visual"}
            <= r["repeat"]
        )
        self.assertFalse(
            any(k.startswith(("contact/", "fit/", "motion/")) for k in r["reuse"])
        )

    def test_chain(self):
        self.items["boot"]["limits"] = "angle"
        r = self.evaluate()
        self.assertIn("contact/body/shirt", r["repeat"])
        self.assertIn("fit/shirt", r["reuse"])

    def test_weights(self):
        self.items["shirt"]["weights"] = "new"
        self.assertIn("fit/strap", self.evaluate()["repeat"])

    def test_unknown(self):
        self.items["shirt"]["weights"] = None
        r = self.evaluate()
        self.assertIn("motion/strap", r["blocked"])
        self.assertIn("contact/body/strap", r["blocked"])

    def test_unproven_failed(self):
        del self.receipts["form/boot"]
        self.receipts["visual"]["result"] = "fail"
        r = self.evaluate()
        self.assertEqual(r["repeat"], {"visual"})
        self.assertEqual(r["unproven"], {"form/boot"})

    def test_cycle(self):
        self.items["shirt"]["on"] = ["strap"]
        with self.assertRaisesRegex(ValueError, "cyclic"):
            self.evaluate()

    def test_stale(self):
        self.receipts["chain"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "proof changed"):
            self.evaluate()

    def test_remove(self):
        del self.items["boot"]
        r = self.evaluate()
        self.assertIn("contact/body/boot", r["removed"])
        self.assertIn("visual", r["repeat"])

    def test_key(self):
        self.receipts["chain"]["key"] = "1" * 64
        with self.assertRaisesRegex(ValueError, "different inputs"):
            self.evaluate()

    def test_grid(self):
        self.new["sampling"]["hz"] = 60
        self.assertIn("contact/plate/shirt", self.evaluate()["repeat"])

    def test_scope(self):
        with self.assertRaises(ValueError):
            plan.neighborhood(["a", "b"], ["X"])
        self.assertEqual(plan.neighborhood(["a", "b", "c"], ["a"]), ["a/b", "a/c"])

    def test_other_body(self):
        r = {
            "context": {
                "body": "orc_f",
                "items": [{"ref": "same", "name": "arm", "state": "review"}],
            }
        }
        plan.connect(r, {"other": True})
        self.assertEqual(r["history"], {})

    def test_exact_version_for_neighbours(self):
        ref = "DI-0110@pass01"
        row = {"name": "plate", "ref": ref, "state": "review"}
        request = {
            "context": {"body": "orc_m", "items": [row]},
            "groups": {
                "repeat": [["contact/body/plate", "changed"]],
                "blocked": [],
                "unproven": [],
            },
        }
        scope = {"meshes": {"detail": {"items": {ref: {}}}}}
        plan.connect(request, scope)
        self.assertEqual(request["history"], {"plate": ref})
        row["ref"] = "DI-0110@new"
        plan.connect(request, scope)
        self.assertEqual(request["history"], {})


@unittest.skipUnless(
    (plan.ARCHIVE / "evidence.json").is_file()
    and (plan.LAB / "inputs/pilot01").is_dir(),
    "local fixtures missing",
)
class Local(unittest.TestCase):
    def test_actual(self):
        root = plan.ARCHIVE
        cases = [
            (root / "base.json", root / (case + ".json"), root / "evidence.json")
            for case in ("finish", "wide")
        ]
        r = plan.package(cases, "pilot01")
        a, b = r["plans"]
        self.assertEqual(
            {k for k, _ in a["groups"]["reuse"]},
            {"contact/body/bracer", "contact/bracer/bracer"},
        )
        self.assertEqual(len(a["groups"]["unproven"]), 4)
        self.assertFalse(b["groups"]["reuse"])
        self.assertFalse(a["history"])
        for m in r["scope"]["meshes"].values():
            self.assertEqual(len(m["items"]), 9)
            self.assertEqual(len(m["items"]["DI-0110@pass01"]["checks"]), 75)
            self.assertIn("E37.L/EQ17", m["items"]["DI-0113@pass01"]["checks"])
            self.assertEqual(len(m["items"]["DI-0113@pass01"]["checks"]), 26)


if __name__ == "__main__":
    unittest.main(verbosity=2)
