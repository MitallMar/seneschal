"""Offline tests. Never call Harness, a model or a production journal."""

import concurrent.futures
import os
import runpy
import shutil
import sys
import time
import types
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stats

BASE = HERE.parents[2] / "outputs/lab-stats" / ("suite-" + uuid.uuid4().hex)
LINE = "Первая серия показала дефект у края левого рукава."
REF = "polyana/example.md:1"


class Tests(unittest.TestCase):
    def setUp(self):
        self.home = BASE / self._testMethodName
        self.home.mkdir(parents=True)
        for setting in (
            patch.object(stats, "ROOT", self.home),
            patch.dict(os.environ, {"SENESCHAL_LAB_STATS": "test-local"}),
        ):
            setting.start()
            self.addCleanup(setting.stop)
        self.doc = self.home / "polyana/example.md"
        self.doc.parent.mkdir()
        self.doc.write_text(LINE, encoding="utf-8")

    def current(self):
        events, bad = stats.read()
        self.assertEqual(bad, 0)
        return stats.report(events, time.time_ns(), 3)

    def test_runs_and_parallel_writers(self):
        def event(_):
            return stats.record("video", "mix01", ["same"], "signal", 0.25, signals=6)

        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            self.assertEqual(len(set(pool.map(event, range(40)))), 40)
        row = self.current()["labs"]["video"]
        self.assertEqual(
            [row[k] for k in ("runs", "inputs", "seconds", "flagged", "defects")],
            [40, 1, 10, 40, 0],
        )

    def test_evidence(self):
        a, b = [stats.record("model", "blend", "same", "signal", 1) for _ in range(2)]
        one = stats.note("model", "defect", REF, run=a[:12])
        self.assertEqual(one, stats.note("model", "defect", REF, run=b))
        self.doc.write_text("\n" + LINE, encoding="utf-8")
        self.assertEqual(
            self.current()["labs"]["model"]["sources"], ["polyana/example.md:2"]
        )
        stats.note("model", "fixed", "polyana/example.md:2", run=b)
        row = self.current()["labs"]["model"]
        self.assertEqual((row["fixed"], row["defects"]), (1, 1))
        self.doc.write_text("changed", encoding="utf-8")
        self.assertEqual(self.current()["stale"], 1)
        self.assertEqual(self.current()["labs"]["model"]["defects"], 0)

    def test_false_and_wrong_lab(self):
        evt = stats.record("video", "label", "input", "signal", 1)
        stats.note("video", "false", REF, run=evt)
        self.assertEqual(self.current()["labs"]["video"]["false"], 1)
        for lab, ref in [("model", REF), ("video", "polyana/../example.md:1")]:
            with self.assertRaises(ValueError):
                stats.note(lab, "defect", ref, run=evt)
        ok = stats.record("video", "label", "new", "pass", 1)
        with self.assertRaises(ValueError):
            stats.note("video", "defect", REF, run=ok)

    def test_skip(self):
        stats.start("choice")(REF, "skip", "clip", "blender")
        stats.start("choice")(REF, "skip", "clip", "blender")
        row = self.current()["labs"]["motion"]
        self.assertEqual(row["runs"], 0)
        self.assertEqual(row["choices"], {"skip/clip/blender": 1})

    def test_motion(self):
        for mode in ("quick", "standard"):
            stats.start("motion")(
                "private-label",
                mode,
                {
                    "inputs": {"d": "same"},
                    "observations": [
                        {
                            "id": "same",
                            "decision": "defect",
                            "reason": "private comment",
                        },
                        {"id": "unreviewed"},
                    ],
                },
            )
        row = self.current()["labs"]["motion"]
        self.assertEqual(row["motion_decisions"], {"defect": 1})
        self.assertEqual(row["inputs"], 1)
        self.assertNotIn("private", str(stats.read()))

    def test_windows(self):
        now = 20 * stats.DAY * 10**9
        for age in [0, 2, 3, 6, 7, 13, 14, 19, -1]:
            with patch.object(
                stats.time, "time_ns", return_value=now - age * stats.DAY * 10**9
            ):
                stats.record("guard", "queue", "same", "review", 0.1)
        rows, _ = stats.read()

        def count(end, length):
            return stats.report(rows, end, length)["labs"]["guard"]["runs"]

        self.assertEqual(
            (count(now, 3), count(now, 7), count(now - 7 * stats.DAY * 10**9, 7)),
            (2, 4, 2),
        )

    def test_corrupt_and_disabled(self):
        with patch.dict(os.environ, {"SENESCHAL_LAB_STATS": "off"}):
            stats.start("model")(None)
        self.assertFalse(stats.journal().exists())
        stats.start("model")(None)
        for name, raw in [
            ("bad.json", "{"),
            ("bad2.json", "{}"),
            ("incomplete.tmp", "{"),
        ]:
            (stats.journal() / name).write_text(raw)
        self.assertEqual(stats.read()[1], 2)
        with (
            patch.object(stats, "write", side_effect=PermissionError),
            patch("sys.stderr"),
        ):
            stats.start("model")(None)
        self.assertEqual(len(stats.read()[0]), 1)

    def test_worktree(self):
        primary = self.home / "primary"
        wt = self.home / "branch"
        gd = primary / ".git/worktrees/test"
        gd.mkdir(parents=True)
        wt.mkdir()
        marker = primary / "polyana/tools/lab-stats/stats.py"
        marker.parent.mkdir(parents=True)
        marker.touch()
        (wt / ".git").write_text("gitdir: " + str(gd), encoding="utf-8")
        (gd / "commondir").write_text("../..")
        (gd / "gitdir").write_text(str(wt / ".git"), encoding="utf-8")
        self.assertEqual(stats.project(wt), primary)
        (gd / "gitdir").write_text("wrong")
        self.assertEqual(stats.project(wt), wt)

    def test_guard_cli_offline(self):
        # A standalone copy with no transport, credentials or real controller.
        tools = self.home / "polyana/tools"
        lab = tools / "dsh/guard01"
        worker = self.home / "worker"
        worker.mkdir()
        lab.mkdir(parents=True)
        (tools / "lab-stats").mkdir()
        shutil.copyfile(HERE / "stats.py", tools / "lab-stats/stats.py")
        for script in ("pilot.py", "guard.py"):
            shutil.copyfile(HERE.parent / "dsh/guard01" / script, lab / script)
        (lab.parent / "sail.yml").write_text("offline")
        fake = types.ModuleType("cycle")
        fake.TOOLS = lab.parent
        fake.prepare = lambda _: worker

        def invoke(*args):
            raise TimeoutError("do not log this")

        fake.launch = invoke
        with (
            patch.dict(sys.modules, {"cycle": fake}),
            patch("sys.path", sys.path.copy()),
            patch("sys.stdout"),
        ):
            for args in (["offline"], ["offline", "--run"], ["offline"]):
                with patch("sys.argv", [str(lab / "pilot.py"), *args]):
                    if "--run" in args:
                        with self.assertRaises(SystemExit) as exc:
                            runpy.run_path(sys.argv[0], run_name="__main__")
                        self.assertEqual(exc.exception.code, 1)
                    else:
                        runpy.run_path(sys.argv[0], run_name="__main__")
        row = self.current()["labs"]["guard"]
        self.assertEqual((row["runs"], row["blocked"], row["attempts"]), (1, 1, 1))
        self.assertNotIn("do not log", str(stats.read()))


if __name__ == "__main__":
    print("Fixtures", BASE.name, flush=True)
    unittest.main(verbosity=2)
