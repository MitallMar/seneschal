"""Isolated forecast tests. No production predictions are written."""

import json
import struct
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import router as R


class Routing(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.db = self.root / "journal.sqlite3"
        self.source = self.root / "polyana/ustye/demo.md"
        self.source.parent.mkdir(parents=True)
        for p in (
            patch.object(R, "ROOT", self.root),
            patch.object(R, "location", return_value=self.db),
            patch.dict(R.S["evidence"].__globals__, ROOT=self.root),
        ):
            p.start()
            self.addCleanup(p.stop)

    def plan(self, s="need=collision have=mesh"):
        return R.passport("motion", s.split())

    def start(self, k="C", s="need=collision have=mesh"):
        R.begin("motion", k, self.plan(s))

    def close(self, k="C", method="geometry", file="demo", use="skip"):
        R.finish(
            "motion", k, f"polyana/ustye/{file}.md:1", use, method, "checked", "body"
        )

    def test_domain_independent(self):
        policy = {
            "profiles": [
                {"when": {"format": "png"}, "requires": ["pair"], "covers": ["camera"]}
            ],
            "alternatives": [
                {"requires": ["csv"], "covers": ["timing"], "method": "script"}
            ],
        }
        for needs, materials, result in [
            (["camera"], ["pair"], "full"),
            (["camera", "timing"], ["pair", "csv"], "partial"),
            (["timing"], ["csv"], "skip"),
            (["camera"], [], "unknown"),
        ]:
            self.assertEqual(
                R.choose(policy, {"format": "png"}, needs, materials)["use"], result
            )

    def test_unknown_and_mixed(self):
        self.assertEqual(
            R.predict("motion", self.plan("need=support have=mesh"))["use"], "unknown"
        )
        q = R.predict("motion", self.plan("need=support have=mesh,contacts"))
        self.assertEqual(q["alternatives"], {"support": "geometry"})
        with self.assertRaises(ValueError):
            self.plan("need=grip have=crab")
        with self.assertRaises(ValueError):
            self.plan("body=../file need=grip")

    def test_profile_not_transferable(self):
        for clip, mode in [("Spring", "full"), ("run", "unknown")]:
            p = self.plan(f"need=support body=DI-0001@v11 clip={clip}")
            p["have"] = ["dog"]
            self.assertEqual(R.predict("motion", p)["use"], mode)
            p["facts"]["body"] = "DI-0001@v12"
            self.assertEqual(R.predict("motion", p)["use"], "unknown")

    def test_unavailable_snapshot(self):
        with patch.object(R, "motion_snapshot", side_effect=ValueError):
            p = R.passport(
                "motion",
                ["need=sleeve", "body=DI-0045@rig01", "clip=Climb", "kit=pass01"],
                "bad",
            )
            self.assertEqual(R.predict("motion", p)["use"], "unknown")

    def test_glb_header_never_proves_profile(self):
        data = json.dumps(
            {
                "meshes": [{"primitives": [{"targets": [{}]}]}],
                "animations": [{"name": "Climb", "channels": [{}]}],
            }
        ).encode()
        f = self.root / "detail.glb"
        f.write_bytes(
            struct.pack("<4sIII4s", b"glTF", 2, 20 + len(data), len(data), b"JSON")
            + data
        )
        with patch.object(R, "motion_snapshot", side_effect=ValueError):
            p = R.passport("motion", ["clip=Climb", "need=sleeve"], glb=f)
            self.assertTrue(p["features"]["morph"])
            self.assertEqual(R.predict("motion", p)["use"], "skip")
            p = R.passport("motion", ["clip=Walk", "need=sleeve"], glb=f)
            self.assertEqual(R.predict("motion", p)["use"], "unknown")
        f.write_bytes(b"bad")
        self.assertRaises(ValueError, R.inspect_glb, f)

    def test_no_retroactive_or_duplicate(self):
        self.assertRaises(ValueError, self.close)
        self.start()
        self.start()
        self.start("D")
        self.assertRaises(ValueError, self.start, "C", "need=grip")
        self.source.write_text("A unique primary measurement of the first surface")
        self.close()
        self.close()
        self.assertRaises(ValueError, self.close, "C", "blender")
        self.assertRaises(ValueError, self.close, "D")
        s = next(iter(R.weekly().values()))
        self.assertEqual((s["week"]["paired"], s["pending"]), (1, 1))
        self.assertEqual(s["week"]["method_match"], 1)
        self.assertNotIn("collision", json.dumps(s))
        self.source.write_text("The changed measurement is unrelated to the first")
        self.assertEqual(next(iter(R.weekly().values()))["week"], {"stale": 1})

    def test_reject_old_proof(self):
        self.source.write_text("Historical case predating the forecast.")
        time.sleep(0.025)
        self.start()
        self.assertRaises(ValueError, self.close)

    def test_prior_week_and_independence(self):
        for name in ("first", "second"):
            self.start(name)
            (self.source.parent / (name + ".md")).write_text(
                "Independent report for " + name
            )
            self.close(name, file=name)
        now = time.time_ns()
        q = next(iter(R.weekly(now + 8 * R.DAY * 10**9).values()))
        self.assertEqual(q["previous"]["review/collision/body/geometry"], 2)
        self.assertFalse(q["week"])

    def test_mismatch_and_abstention(self):
        self.start("a", "need=support")
        self.start("b")
        self.source.write_text("The actual check was limited to a site.")
        self.close("a")
        self.source.with_name("another.md").write_text(
            "A different outcome at a second site."
        )
        self.close("b", "blender", "another", "partial")
        r = next(iter(R.weekly().values()))["week"]
        self.assertEqual((r["abstained"], r["disagree"], r["decided"]), (1, 1, 1))

    def test_read_only_no_file(self):
        self.assertEqual(R.weekly(), {})
        self.assertFalse(self.db.exists())


if __name__ == "__main__":
    unittest.main()
