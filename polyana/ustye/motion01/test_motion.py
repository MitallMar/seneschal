"""Control cases run in memory. Integration tests need the local pilot01 snapshot."""

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks
import numpy as np
import run
import stage
import surfaces

ROOT = stage.LAB / "inputs/pilot01"


class Controls(unittest.TestCase):
    def test_orientation(self):
        a = np.array([[[0.0, 0.0, 0.0], [1, 0, 0], [0, 1, 0]]])
        b = np.array([[[0.2, 0.3, -1], [0.2, 0.3, 1], [1, 0.3, 1]]])
        for u, v in [(a, b), (b, a), (a, b[:, ::-1])]:
            self.assertEqual(len(surfaces.crossings(u, v)), 1)
        self.assertFalse(surfaces.crossings(a, b + 2))
        self.assertFalse(surfaces.crossings(a, a))

    def test_shifted(self):
        row = checks.compare(
            {"arm/belt": {"Climb": [3, 0, 0], "ClimbGear": [0, 9, 0]}}
        )[0]
        self.assertEqual(row["status"], "same")
        self.assertEqual(row["first"], 0.5)
        self.assertEqual(row["peak_b"], 9)

    def test_decisions(self):
        sig = {
            "subject": "orc",
            "scope": "detail",
            "signal": "A/B",
            "frame": 1,
            "evidence": "v1",
        }
        sig["id"] = run.identity(sig)
        for value in ("allowed", "defect"):
            d = {
                sig["id"]: {
                    "decision": value,
                    "reason": "Контрольный пример",
                    "evidence": "v1",
                }
            }
            new = dict(sig)
            run.annotate([new], d)
            self.assertEqual(new["decision"], value)
            new = dict(sig, evidence="v2")
            with self.assertRaises(ValueError):
                run.annotate([new], d)
            new["id"] = run.identity(new)
            run.annotate([new], d)
            self.assertNotIn("decision", new)

    def test_names(self):
        for name in ["../out", "a/b", "C:", ".."]:
            with self.assertRaises(ValueError):
                stage.label(name)

    def test_matrix(self):
        self.assertEqual(len(checks.BODIES), 8)
        book = stage.js(stage.RIGS)
        for k in checks.BODIES:
            if k not in book["rig01"]:
                with self.assertRaises(ValueError):
                    checks.body_id({"key": k}, book)
                continue
            ref = book["rig01"][k]
            fit = {
                "key": k,
                "body": ref,
                "sources": {
                    ref + "/" + n: book["sources"][ref][n] for n in ("glb", "bind")
                },
            }
            self.assertEqual(checks.body_id(fit, book), ref)
            fit["sources"][ref + "/bind"] = "different"
            with self.assertRaises(ValueError):
                checks.body_id(fit, book)


@unittest.skipUnless((ROOT / "manifest.json").exists(), "No local snapshot")
class Pilot(unittest.TestCase):
    def test_archive(self):
        data = run.analyze(ROOT, "full")
        self.assertEqual(len(data["orc"]["sections"]), 24)
        self.assertEqual(data["orc"]["disagreements"], 0)
        hits = [
            (r["mesh"], r["side"], r["clip"], r["frame"], r["strict"])
            for r in data["orc"]["sections"]
            if r["strict"]
        ]
        self.assertEqual(hits, [("detail", "L", "ClimbGear", 12, 14)])
        self.assertFalse(data["dog"]["alerts"])
        bad, ok = data["crab"]
        self.assertLess(bad["centres"], 0.21)
        self.assertAlmostEqual(bad["hold"], 92.84, 2)
        self.assertTrue(bad["alerts"])
        self.assertFalse(ok["alerts"])

    def test_corrupt_manifest(self):
        m = stage.js(ROOT / "manifest.json")
        m["dog/motion.json"] = "0" * 64
        with (
            patch.object(stage, "js", return_value=m),
            self.assertRaisesRegex(ValueError, "Изменена"),
        ):
            stage.verify(ROOT)

    def test_foreign_bundle(self):
        with (
            patch.object(stage, "digest", return_value="new"),
            patch.object(
                stage, "js", return_value={k: "new" for k, _ in stage.files()}
            ),
            self.assertRaisesRegex(ValueError, "Новый комплект"),
        ):
            stage.verify(ROOT)

    def test_incomplete(self):
        data = stage.js(ROOT / "orc/checks/contacts.json")["detail"]
        nodes = stage.js(ROOT / "orc/room/orc_m/fit.json")["meshes"]["detail"]["nodes"]
        data["overlap"]["E37.L/EQ17"]["ClimbGear"] *= 2
        with self.assertRaisesRegex(ValueError, "Повтор"):
            checks.contacts(data, nodes)
        data["pairs"][0] = data["pairs"][1]
        with self.assertRaisesRegex(ValueError, "Не все пары"):
            checks.contacts(data, nodes)

    def dog(self):
        return [
            stage.js(ROOT / ("limits.json" if k == "limits" else "dog/" + k + ".json"))
            for k in ["motion", "spring", "limits", "godot", "blender"]
        ]

    def test_slip_and_flight(self):
        vals = self.dog()
        foot = vals[0]["clips"]["spring"]["paws"]["FR"]
        foot[2][1] += 0.04
        self.assertFalse(checks.spring(*vals)["alerts"])
        foot[29][1] += 0.04
        self.assertIn("FR · уход опоры", checks.spring(*vals)["alerts"])

    def test_angle_seam_and_floor(self):
        vals = self.dog()
        vals[1]["velocity_join"] = 0.2
        vals[1]["max_bends"]["FL"][0] = 175
        vals[3]["proof"]["spring"]["ground_min_mm"] = -15
        a = checks.spring(*vals)["alerts"]
        self.assertEqual(len(a), 3)
        self.assertIn("FL · пик угла bend_limits", a)
        self.assertIn("Godot · высота", a)

    def test_tip(self):
        root = ROOT / "crab/metrics"
        data = {}
        for k in ("original", "shape", "capture"):
            with np.load(
                root / f"traces/{k}_F03_F03_Snatch.npz", allow_pickle=False
            ) as z:
                data[k] = {q: z[q] for q in ["P", "xyz", "peak", "centres"]}
        grip = json.loads((root / "grip.json").read_bytes())
        data["capture"]["xyz"][:, 42, 0] += 0.09
        item = checks.grab(data, grip)[1]
        self.assertGreater(item["tip"], 85)
        self.assertLess(item["centres"], 0.2)
        grip["capture"]["n"] = 3
        with self.assertRaises(ValueError):
            checks.grab(data, grip)


if __name__ == "__main__":
    unittest.main(verbosity=2)
