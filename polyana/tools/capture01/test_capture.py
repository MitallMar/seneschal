import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import camera
import frame
import verify

ROOT = Path(__file__).resolve().parents[3] / "outputs/capture01"


class Synthetic(unittest.TestCase):
    def setUp(self):
        ident = np.eye(4).tolist()
        # Camera looks down -Z in Godot. Map near=1, far=3 to NDC -1, +1.
        projection = copy.deepcopy(ident)
        projection[2] = [0, 0, -1, -2]
        self.d = frame.header(
            "godot",
            "4.8",
            "orthographic",
            ident,
            projection,
            "simple",
            "viewport",
            "cam",
            "unit",
            0,
            0,
            [100, 80],
            {
                "light": None,
                "exposure": None,
                "post": None,
                "warmup": None,
                "lod": None,
            },
            [],
            [10, 20, 60, 40],
        )
        self.d.update(image="test.png", sha256="a" * 64)

    def test_crop(self):
        # Godot (.5,.5,-2) in the shared metre convention.
        uv = camera.screen(self.d, [0.5, 2, 0.5])
        np.testing.assert_allclose(uv, [55, 30])
        o, v = camera.ray(self.d, uv)
        np.testing.assert_allclose(o, [0.5, 1, 0.5])
        np.testing.assert_allclose(v, [0, 1, 0])
        with self.assertRaises(ValueError):
            camera.ray(self.d, [0, 0])

    def test_malformed(self):
        for v in [
            {"view": [[0] * 4] * 4},
            {"size": [30, 40]},
            {"frame": 1.5},
            {"depth": "1..0"},
            {"projection_type": "perspective"},
            {"conditions": {}},
        ]:
            with self.subTest(v=v), self.assertRaises(ValueError):
                frame.validate(self.d | v)

    def test_nan(self):
        self.d["projection"][0][0] = float("nan")
        with self.assertRaises(ValueError):
            frame.validate(self.d)

    def test_metadata(self):
        p = copy.deepcopy(self.d)
        p["conditions"]["light"] = "spot"
        self.assertIn("conditions", camera.compare(p, self.d)["different"])
        self.assertIn("light", camera.compare(p, self.d)["unknown"])


@unittest.skipUnless((ROOT / "unreal/perspective.png").is_file(), "Local board needed")
class Board(unittest.TestCase):
    def test_full(self):
        results = verify.run(ROOT)
        self.assertEqual(len(results), 6)
        for r in results:
            self.assertEqual(r["comparisons"]["restored"]["max_pixel_delta"], 0)

    def test_crossed_image(self):
        p = ROOT / "godot/perspective.png"
        fake = frame.read(p)
        with (
            patch.object(frame, "digest", return_value="f" * 64),
            self.assertRaises(ValueError),
        ):
            frame.read(p)
        with (
            patch.object(
                frame,
                "sidecar",
                return_value=frame.sidecar(ROOT / "godot/orthographic.png"),
            ),
            self.assertRaises(ValueError),
        ):
            frame.read(p)
        self.assertTrue(fake["objects"])

    def test_wrong_ue_transposition(self):
        d = frame.read(ROOT / "unreal/perspective.png")
        d["projection"] = np.array(d["projection"]).T.tolist()
        with self.assertRaises(ValueError):
            camera.transform(d)

    def test_behind(self):
        for name in ["godot", "blender", "unreal"]:
            d = frame.read(ROOT / name / "perspective.png")
            with self.assertRaises(ValueError):
                camera.screen(d, [1.25, -6.0, 1.2])

    def test_wrong_point(self):
        board = json.loads((verify.HERE / "board.json").read_bytes())
        board["markers_m"][0][0] += 0.032
        with self.assertRaisesRegex(ValueError, "Projection mismatch"):
            verify.probe(ROOT / "blender/perspective.png", board)


if __name__ == "__main__":
    unittest.main(verbosity=2)
