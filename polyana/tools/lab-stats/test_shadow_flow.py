"""CLI integration in a self-contained temporary tree."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Flow(unittest.TestCase):
    def test_choice_weekly(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            original = Path(__file__).resolve().parents[3]
            lab = Path("polyana/tools/lab-stats")
            motion = Path("polyana/ustye/motion01")
            (root / lab).mkdir(parents=True)
            (root / motion / "field").mkdir(parents=True)
            for rel in (
                lab / "stats.py",
                lab / "router.py",
                lab / "routes.json",
                motion / "field/choice.py",
            ):
                shutil.copyfile(original / rel, root / rel)
            stage = (original / motion / "stage.py").read_text(encoding="utf-8")
            # Refuse to use production paths in this fixture.
            anchor = 'LAB = Path("C:/Polyana/_work/Ustye/Motion01")'
            self.assertEqual(stage.count(anchor), 1)
            (root / motion / "stage.py").write_text(
                stage.replace(anchor, 'LAB = HERE / "sandbox"'), encoding="utf-8"
            )

            def cmd(file, *args):
                return subprocess.check_output(
                    [sys.executable, "-I", "-B", "-X", "utf8", file, *args],
                    cwd=root,
                    env=dict(os.environ, SENESCHAL_LAB_STATS="test-flow"),
                    encoding="utf-8",
                )

            before = cmd(
                lab / "router.py",
                "begin",
                "motion",
                "case01",
                "need=collision",
                "have=mesh",
            )
            other = cmd(lab / "router.py", "begin", "motion", "case02", "need=grip")
            self.assertEqual(before, other)
            self.assertNotIn("geometry", before)
            (root / "polyana/ustye/report.md").write_text(
                "Surface comparison against the control confirmed clearance."
            )
            args = [
                "add",
                "case01",
                "polyana/ustye/report.md:1",
                "skip",
                "body",
                "geometry",
                "checked",
            ]
            cmd(motion / "field/choice.py", *args)
            cmd(motion / "field/choice.py", *args)

            def weekly():
                return json.loads(cmd(lab / "stats.py", "weekly"))

            result = weekly()
            self.assertEqual(
                result["labs"]["motion"]["choices"]["skip/body/geometry"], 1
            )
            group = next(iter(result["shadow_routes"].values()))
            self.assertEqual(group["pending"], 1)
            self.assertEqual(group["week"]["paired"], 1)
            self.assertEqual(group["week"]["method_match"], 1)
            self.assertNotIn(
                "shadow_routes", json.loads(cmd(lab / "stats.py", "brief"))
            )
            self.assertEqual(result, weekly())
