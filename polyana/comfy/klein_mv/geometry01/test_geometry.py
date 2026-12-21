#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Синтетические тесты geometry.py. Запуск: python -B -X utf8 test_geometry.py -v."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geometry  # noqa: E402


Q = geometry.PANEL_SIZE
SIZE = geometry.EXPECTED_SIZE
TMP_ROOT = Path.cwd() / "geometry_test_tmp"


def mirror(mask: np.ndarray) -> np.ndarray:
    return mask[:, ::-1].copy()


def base_front() -> np.ndarray:
    image = Image.new("L", (Q, Q), 0)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((330, 150, 693, 850), radius=64, fill=255)
    draw.ellipse((452, 280, 571, 399), fill=0)
    mask = np.asarray(image) > 0
    return mask | mirror(mask)  # точная зеркальная симметрия относительно x=511.5


def base_profile() -> np.ndarray:
    image = Image.new("L", (Q, Q), 0)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((382, 150, 641, 850), radius=44, fill=255)
    mask = np.asarray(image) > 0
    return mask | mirror(mask)


def branch_profile() -> np.ndarray:
    mask = np.zeros((Q, Q), dtype=bool)
    mask[200:821, 360:441] = True
    mask[200:821, 583:664] = True
    return mask


def shifted(mask: np.ndarray, dx: int, dy: int) -> np.ndarray:
    out = np.zeros_like(mask)
    ys, xs = np.nonzero(mask)
    crop = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    y, x = int(ys.min()) + dy, int(xs.min()) + dx
    out[y:y + crop.shape[0], x:x + crop.shape[1]] = crop
    return out


def scaled(mask: np.ndarray, factor: float) -> np.ndarray:
    ys, xs = np.nonzero(mask)
    crop = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    image = Image.fromarray(crop.astype(np.uint8) * 255)
    new_w = max(1, int(round(crop.shape[1] * factor)))
    new_h = max(1, int(round(crop.shape[0] * factor)))
    resized = np.asarray(image.resize((new_w, new_h), Image.Resampling.NEAREST)) >= 128
    out = np.zeros_like(mask)
    x, y = (Q - new_w) // 2, (Q - new_h) // 2
    out[y:y + new_h, x:x + new_w] = resized
    return out


def write_sheet(path: Path, f: np.ndarray, l: np.ndarray, b: np.ndarray,
                r: np.ndarray, noise: bool = False) -> None:
    array = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)
    for mask, row, col in ((f, 0, 0), (l, 0, 1), (b, 1, 0), (r, 1, 1)):
        assert mask.shape == (Q, Q)
        array[row * Q:(row + 1) * Q, col * Q:(col + 1) * Q, :] = (
            np.where(mask[..., None], 210, 0).astype(np.uint8)
        )
    if noise:
        rng = np.random.default_rng(20261221)
        work = array.astype(np.int16) + rng.integers(0, 8, size=array.shape).astype(np.int16)
        added = 0
        for _ in range(20000):
            y, x = int(rng.integers(3, SIZE - 3)), int(rng.integers(3, SIZE - 3))
            if not array[y - 2:y + 3, x - 2:x + 3].any():
                work[y, x, :] = 255
                added += 1
                if added == 800:
                    break
        array = np.clip(work, 0, 255).astype(np.uint8)
    Image.fromarray(array, "RGB").save(path)


class SyntheticGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        TMP_ROOT.mkdir(parents=True, exist_ok=True)
        cls.root = TMP_ROOT / f"run_{os.getpid()}_{time.time_ns()}"
        cls.root.mkdir()
        cls.input = cls.root / "input"
        cls.input.mkdir()
        f0, l0 = base_front(), base_profile()
        b0, r0 = mirror(f0), mirror(l0)

        write_sheet(cls.input / "correct.png", f0, l0, b0, r0)
        asymmetric = b0.copy()
        asymmetric[420:761, 329:441] = False  # выкус только в B, зеркала в F нет
        write_sheet(cls.input / "asymmetric.png", f0, l0, asymmetric, r0)
        write_sheet(cls.input / "shifted.png", f0, l0, shifted(b0, 24, 16), r0)
        write_sheet(cls.input / "scaled.png", f0, l0, scaled(b0, 0.75), r0)
        lost = b0.copy()
        lost[280:400, 452:572] = True  # закрашен только внутренний просвет
        write_sheet(cls.input / "lost_hole.png", f0, l0, lost, r0)
        write_sheet(cls.input / "noise.png", f0, l0, b0, r0, noise=True)
        l_branch = branch_profile()
        r_branch = mirror(l_branch)
        r_branch[:, :512] = False  # в R осталась одна из двух разнесённых ветвей
        write_sheet(cls.input / "branches.png", f0, l_branch, b0, r_branch)
        clipped = np.roll(f0, -330, axis=1)  # bbox касается x=0
        write_sheet(cls.input / "clipped.png", clipped, l0, b0, r0)
        write_sheet(cls.input / "empty.png", np.zeros((Q, Q), bool), np.zeros((Q, Q), bool),
                    np.zeros((Q, Q), bool), np.zeros((Q, Q), bool))
        Image.new("RGB", (512, 512), (0, 0, 0)).save(cls.input / "bad_size.png")
        (cls.input / "corrupt.png").write_bytes(b"this is not a PNG")
        cls.results = geometry.analyze_directory(cls.input)

    def obj(self, name: str) -> dict:
        return self.results["objects"][name]

    def test_correct_symmetric_and_dimensions(self) -> None:
        o = self.obj("correct")
        self.assertEqual(o["analysis_status"], "measured")
        self.assertEqual(o["warnings"], [])
        self.assertEqual(o["pairs"]["FB"]["shape"]["silhouette_iou"], 1.0)
        self.assertEqual(o["pairs"]["LR"]["shape"]["silhouette_iou"], 1.0)
        self.assertEqual(o["panels"]["F"]["hole_count"], 1)
        self.assertEqual(o["panels"]["B"]["major_hole_count"], 1)
        d = o["dimensions"]
        self.assertAlmostEqual(d["front_width_px"], 364.0, delta=2.0)
        self.assertAlmostEqual(d["profile_depth_px"], 260.0, delta=2.0)
        self.assertAlmostEqual(d["depth_to_width_height_normalized"], 260.0 / 364.0, delta=0.03)
        self.assertEqual(d["height_spread_px"], 0)

    def test_asymmetric_reflection_is_detected(self) -> None:
        o = self.obj("asymmetric")
        self.assertIn("SILHOUETTE_MISMATCH", o["warning_codes"])
        self.assertIn("FB:SILHOUETTE_MISMATCH",
                      [f"{w.get('pair')}:{w['code']}" for w in o["warnings"]])
        self.assertGreater(o["pairs"]["FB"]["shape"]["silhouette_iou_loss"], 0.02)
        self.assertEqual(o["pairs"]["LR"]["shape"]["silhouette_iou"], 1.0)

    def test_shift_is_separated_from_shape(self) -> None:
        o = self.obj("shifted")
        pl = o["pairs"]["FB"]["placement"]
        self.assertAlmostEqual(pl["center_dx_px"], -24.0, delta=0.6)  # координата уже после зеркала B
        self.assertAlmostEqual(pl["center_dy_px"], 16.0, delta=0.6)
        self.assertIn("HORIZONTAL_PLACEMENT_MISMATCH", o["warning_codes"])
        self.assertIn("VERTICAL_PLACEMENT_MISMATCH", o["warning_codes"])
        self.assertNotIn("SILHOUETTE_MISMATCH", o["warning_codes"])
        self.assertGreater(o["pairs"]["FB"]["shape"]["silhouette_iou"], 0.99)

    def test_isotropic_scale_is_separated_from_shape(self) -> None:
        o = self.obj("scaled")
        pair = o["pairs"]["FB"]
        self.assertAlmostEqual(pair["scale"]["height_rel_difference"], -0.25, delta=0.01)
        self.assertLess(abs(pair["scale"]["width_after_height_scale_rel_difference"]), 0.01)
        self.assertIn("HEIGHT_SCALE_MISMATCH", o["warning_codes"])
        self.assertNotIn("WIDTH_EXTENT_MISMATCH", o["warning_codes"])
        self.assertNotIn("SILHOUETTE_MISMATCH", o["warning_codes"])
        self.assertGreater(pair["shape"]["silhouette_iou"], 0.985)

    def test_lost_hole_is_detected(self) -> None:
        o = self.obj("lost_hole")
        pair = o["pairs"]["FB"]
        self.assertEqual(pair["shape"]["hole_count_a"], 1)
        self.assertEqual(pair["shape"]["hole_count_b"], 0)
        self.assertIn("HOLE_TOPOLOGY_MISMATCH", o["warning_codes"])
        self.assertEqual(pair["shape"]["hole_xor_fraction_of_union"], 1.0)

    def test_low_level_and_speckle_noise_is_rejected(self) -> None:
        o = self.obj("noise")
        self.assertEqual(o["analysis_status"], "measured")
        self.assertEqual(o["warnings"], [])
        self.assertEqual(o["panels"]["F"]["component_count"], 1)
        self.assertEqual(o["panels"]["F"]["hole_count"], 1)
        self.assertEqual(o["panels"]["B"]["major_hole_count"], 1)
        self.assertGreater(o["pairs"]["FB"]["shape"]["silhouette_iou"], 0.98)

    def test_split_branches_are_preserved_and_compared(self) -> None:
        o = self.obj("branches")
        self.assertEqual(o["panels"]["L"]["major_component_count"], 2)
        self.assertEqual(o["panels"]["R"]["major_component_count"], 1)
        self.assertTrue(o["panels"]["L"]["topology"]["has_column_gap"])
        self.assertTrue(o["profile_structure"]["gap_branch_or_opening_present"])
        self.assertFalse(o["profile_structure"]["mirror_major_counts_equal"])
        self.assertIn("COMPONENT_TOPOLOGY_MISMATCH", o["warning_codes"])

    def test_clipped_silhouette_is_uncertain(self) -> None:
        o = self.obj("clipped")
        self.assertEqual(o["analysis_status"], "uncertain")
        self.assertTrue(o["panels"]["F"]["clipped"])
        self.assertFalse(o["panels"]["F"]["valid"])
        self.assertIn("F:CLIPPED_SILHOUETTE", o["status_reasons"])
        self.assertIn("CLIPPED_SILHOUETTE", o["warning_codes"])

    def test_empty_sheet_is_uncertain(self) -> None:
        o = self.obj("empty")
        self.assertEqual(o["analysis_status"], "uncertain")
        self.assertFalse(o["panels"]["F"]["measured"])
        self.assertTrue(o["panels"]["F"]["empty"])
        self.assertFalse(o["pairs"]["FB"]["available"])
        self.assertIn("F:EMPTY_VIEW", o["status_reasons"])
        self.assertIn("EMPTY_VIEW", o["warning_codes"])

    def test_bad_size_and_corrupt_png_are_uncertain(self) -> None:
        bad = self.obj("bad_size")
        corrupt = self.obj("corrupt")
        self.assertEqual(bad["analysis_status"], "uncertain")
        self.assertIn("IMAGE_SIZE_INVALID", bad["warning_codes"])
        self.assertEqual(bad["image"]["size"], [512, 512])
        self.assertEqual(corrupt["analysis_status"], "uncertain")
        self.assertIn("IMAGE_READ_ERROR", corrupt["warning_codes"])
        json.dumps(self.results, allow_nan=False)

    def test_cli_rules_do_not_override_measurements(self) -> None:
        valid_dir = self.root / "valid_input"
        valid_dir.mkdir()
        shutil.copyfile(self.input / "correct.png", valid_dir / "correct.png")
        rules = {
            "version": 1,
            "defaults": {
                "max_height_rel_diff": 0.0, "max_center_dx_px": 0.0,
                "max_shape_iou_loss": 0.0, "require_equal_hole_count": True,
                "require_equal_component_count": True, "min_depth_width_ratio": 5.0,
                "min_profile_hole_count": 1,
            },
        }
        rules_path = self.root / "rules.json"
        rules_path.write_text(json.dumps(rules), encoding="utf-8")
        out = self.root / "out.json"
        cmd = [sys.executable, "-B", "-X", "utf8", str(HERE / "geometry.py"),
               "--input", str(valid_dir), "--output", str(out), "--rules", str(rules_path)]
        run = subprocess.run(cmd, cwd=str(Path.cwd()), capture_output=True, text=True,
                             encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(out.read_text(encoding="utf-8"))
        self.assertTrue(result["rules"]["provided"])
        self.assertEqual(result["rules"]["summary"]["fail"], 3)
        self.assertGreaterEqual(result["rules"]["summary"]["pass"], 8)
        obj = result["objects"]["correct"]
        self.assertEqual(obj["analysis_status"], "measured")
        self.assertEqual(obj["warnings"], [])

    def test_empty_input_directory_cli(self) -> None:
        empty_dir = self.root / "empty_input"
        empty_dir.mkdir()
        out = self.root / "empty_out.json"
        cmd = [sys.executable, "-B", "-X", "utf8", str(HERE / "geometry.py"),
               "--input", str(empty_dir), "--output", str(out)]
        run = subprocess.run(cmd, cwd=str(Path.cwd()), capture_output=True, text=True,
                             encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(result["summary"]["image_count"], 0)
        self.assertEqual(result["objects"], {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
