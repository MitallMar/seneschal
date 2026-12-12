"""Offline regression tests. Run with Python 3.11+, NumPy, OpenCV and SciPy."""

import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parent / "packages"


def script(name):
    (path,) = ROOT.glob(f"*/scripts/{name}.py")
    return path


class TestSkills(unittest.TestCase):
    def test_delivery_paths_and_remote(self):
        def git(*args):
            return subprocess.check_output(
                ["git", *args], cwd=self.root, encoding="utf-8"
            ).strip()

        def check(*args):
            output = subprocess.check_output(
                [sys.executable, "-X", "utf8", script("delivery"), "part.txt", *args],
                cwd=self.root,
                encoding="utf-8",
            )
            return json.loads(output)["files"]["part.txt"]["comparison"]

        git("init", "-q", "-b", "trial")
        git("config", "core.hooksPath", str(self.root / "nohooks"))
        path = self.save("part.txt", "first")
        git("add", "part.txt")
        git(
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "first",
            "--no-gpg-sign",
        )
        git("remote", "add", "local", str(self.root))
        target = ["--remote", "local", "--branch", "trial"]
        self.assertEqual(check(), "unknown")
        self.assertEqual(check(*target), "same_content")
        git("branch", "previous")
        path.write_text("second", encoding="utf-8")
        self.assertEqual(check(*target), "same_commit_content_dirty_workspace")
        git(
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qam",
            "second",
            "--no-gpg-sign",
        )
        self.assertEqual(check(*target[:-1], "previous"), "different")
        self.assertEqual(check(*target[:-1], "missing"), "unknown")
        self.assertFalse(git("status", "--porcelain"))

    def test_folded_fin(self):
        # A separate example with a hinged fin, duplicated corner UVs and a fixed root.
        screen = runpy.run_path(str(script("deformation")))["screen"]
        p = np.array([[0.0, 0.0, 0.0], [1, 0, 0], [0, 1, 0], [1, 1, 0]])
        f = np.array([[0, 1, 2], [1, 3, 2]])
        d = {
            "p": p,
            "f": f,
            "protected": np.array([True, False, False, False]),
            "uv": p[f, :2].copy(),
        }

        def compare(**changes):
            return screen(
                d, {**d, **changes}, angle=80, ratio=2, pinch=5, tolerance_mm=0.01
            )

        clean = compare()[0]
        self.assertEqual(clean["status"], "no_flags")
        moved = p.copy()
        moved[3] = [0, 0, 0.2]
        report = compare(p=moved)[0]
        self.assertEqual(report["flags"]["bend_change"]["count"], 2)
        self.assertEqual(report["flags"]["normal_rotation_over_90"]["count"], 1)
        self.assertEqual(report["protected_outside"], 0)
        moved[0, 2] = 0.04
        report, _, _, map_colors = compare(p=moved)
        self.assertEqual(report["protected_outside"], 1)
        self.assertEqual(map_colors[0], 3)
        flat = p.copy()
        flat[3] = [0.51, 0.51, 0]
        self.assertEqual(compare(p=flat)[0]["flags"]["new_pinch"]["count"], 1)
        uv = d["uv"].copy()
        uv[0] *= 0.25
        self.assertEqual(compare(uv=uv)[0]["flags"]["uv_stretch"]["count"], 1)
        uv[0] = 0
        self.assertEqual(compare(uv=uv)[0]["flags"]["uv_unmeasured"]["count"], 1)
        with self.assertRaises(ValueError):
            compare(f=f[::-1])
        with self.assertRaises(ValueError):
            compare(p=p * 0)
        with self.assertRaises(ValueError):
            compare(p=p * np.nan)

    def test_fin_cli(self):
        p = np.array([[0.0, 0, 0], [3, 0, 0], [0, 2, 0], [3, 2, 0]])
        f = np.array([[0, 1, 2], [1, 3, 2]])
        mask = np.array([True, False, False, True])
        base = self.root / "base.npz"
        target = self.root / "target.npz"
        np.savez(base, p=p, f=f, protected=mask, uv=p[f, :2])
        np.savez(target, p=p, f=f)
        args = [
            base,
            target,
            self.root / "out",
            "--angle",
            "80",
            "--pinch",
            "5",
            "--ratio",
            "2",
            "--tolerance-mm",
            ".01",
        ]
        self.cli("deformation", *args, code=2)
        self.assertIsNone(json.loads((self.root / "out/report.json").read_text())["uv"])
        self.assertTrue((self.root / "out/risk.ply").stat().st_size > 0)
        np.savez(base, p=p, f=f, protected=~np.ones(4, bool))
        self.cli("deformation", *args, code=1)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def save(self, name, body):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(body), encoding="utf-8")
        return path

    def cli(self, tool, *args, code=0):
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", script(tool), *args],
            capture_output=True,
            encoding="utf-8",
            timeout=30,
            check=False,
        )
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        return proc.stdout

    def test_projects(self):
        source = self.save("original/Hero.uproject", {})
        target = self.save("copy/Hero.uproject", {})
        fn = runpy.run_path(str(script("guard")))["require_copy"]
        unreal = SimpleNamespace(
            Paths=SimpleNamespace(
                project_dir=lambda: str(target.parent),
                convert_relative_path_to_full=str,
            ),
            SystemLibrary=SimpleNamespace(get_engine_version=lambda: "5.9.0-dev"),
        )
        prefix = "/Game/Actions"
        names = ["/Game/Actions/T"]
        with patch.dict(sys.modules, {"unreal": unreal}):
            self.assertEqual(fn(source, target, "5.9", prefix, names)[2], names)
            for args in [
                (source, source, "5.9", prefix, names),
                (target, source, "5.9", prefix, names),
                (source, target, "5.8", prefix, names),
                (source, target, "5.9", prefix, ["/Game/Actions2/T"]),
                (source, target, "5.9", prefix, ["/Game/Actions/../T"]),
            ]:
                with self.assertRaises((ValueError, RuntimeError)):
                    fn(*args)

    def test_inventory(self):
        origin = self.save("source/a.json", [1])
        copy = self.save("copy/a.json", [1])
        manifest = self.root / "sha.json"
        self.cli("snapshot", "record", origin.parent, manifest, ".")
        self.cli("snapshot", "copy", copy.parent, manifest)
        self.save("copy/new.json", 2)
        self.assertIn(
            "new.json", self.cli("snapshot", "copy", copy.parent, manifest, code=1)
        )
        self.cli("snapshot", "verify", origin.parent, manifest)
        self.save("source/a.json", [2])
        self.assertIn(
            "a.json", self.cli("snapshot", "verify", origin.parent, manifest, code=1)
        )

    def test_reroute_and_extra_edges(self):
        report = {
            "Orc": {
                "source": {"Face": [["a", "p"], ["p", "b"]]},
                "build": {"Face": [["a", "b"]]},
            }
        }
        compare = runpy.run_path(str(script("rig_diff")))["compare"]
        pin = [("Orc", "Face", "p")]
        self.assertFalse(compare(report, [])["Orc"]["equal"])
        self.assertTrue(compare(report, pin)["Orc"]["equal"])
        report["Orc"]["build"]["Face"].append(["a", "b"])
        self.assertFalse(compare(report, pin)["Orc"]["equal"])
        with self.assertRaises(ValueError):
            compare({}, [])

    def test_horns_scale_mirror_and_seam(self):
        source = self.save("horns.json", [[-24, 55, 0], [32, 60, 8], [32, 60, 8]])
        target = self.save("out.json", [[-2.4, -5.5, 0], [3.2, -6, 0.8]])
        args = [source, target, "--mm", "1", "10", "--tolerance", "0.01", "--axes", "1"]
        out = json.loads(self.cli("mesh_compare", *args, "-2", "3"))
        self.assertEqual(out["source_to_target"]["reused_nearest"], 1)
        self.assertEqual(out["target_to_source"]["multiple_within"], 1)
        self.assertGreater(
            json.loads(self.cli("mesh_compare", *args, "2", "3", code=1))[
                "target_to_source"
            ]["outside"],
            0,
        )

    def test_variable_eyes_and_missing_control(self):
        test = runpy.run_path(str(script("blink")))["check"]
        eyes = {}
        for i in range(3):
            eyes[f"eye{i}"] = {
                "xywh": [i * 10, 0, 10, 8],
                "open": [0],
                "closed": [i + 1],
                "min_open": 5,
                "max_closed": 0,
            }
        data = {
            "size": [30, 8],
            "visible": "eye_{frame}.png",
            "hidden": "off_{frame}.png",
            "eyes": eyes,
        }
        for frame in range(4):
            img = np.zeros((8, 30, 3), np.uint8)
            self.assertTrue(cv.imwrite(str(self.root / f"off_{frame}.png"), img))
            img[:] = 180
            if frame:
                img[:, 10 * (frame - 1) : 10 * frame] = 0
            self.assertTrue(cv.imwrite(str(self.root / f"eye_{frame}.png"), img))
        data["delta_gt"] = 10
        self.assertEqual([x["status"] for x in test(self.root, data)], ["pass"] * 3)
        data["eyes"]["eye0"]["closed"] = [2]
        self.assertEqual(test(self.root, data)[0]["status"], "fail")
        data["visible"] = data["hidden"]
        self.assertEqual(test(self.root, data)[0]["status"], "inconclusive")
        data["eyes"] = {"solo": eyes["eye2"]}
        self.assertEqual(len(test(self.root, data)), 1)
        data["size"] = [900, 900]
        with self.assertRaises(ValueError):
            test(self.root, data)

    def test_audit_missing_observations(self):
        event = {"status": "pass", "note": "selected", "evidence": "selection.json"}
        self.save("selection.json", {"selected": "test"})
        row = {"id": "trial", "observations": {"choice": event}}
        data = {"checks": ["choice", "read"], "runs": [row]}
        path = self.save("audit.json", data)
        out = json.loads(self.cli("coverage", path, code=1))
        self.assertFalse(out["complete"])
        self.assertEqual(out["observed_fraction"], 0.5)
        row["observations"]["read"] = {"status": "na", "note": "catalog-only test"}
        self.assertTrue(
            json.loads(self.cli("coverage", self.save("audit.json", data)))["complete"]
        )
        event["evidence"] = "missing.json"
        with self.assertRaises(ValueError):
            runpy.run_path(str(script("coverage")))["summarize"](data, self.root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
