"""Portable profile and limit checks. No DCC files or DI edits."""

import unittest

import numpy as np
from base import RECIPE
from form import bow, locked_line
from limits import envelope, phase_bounds, softness


class TestRecipe(unittest.TestCase):
    def test_roll(self):
        z = np.linspace(0, 320, 91)
        support = 40 + 0.027 * z + 10 * np.exp(-(((z - 135) / 12) ** 2))
        result = np.polyval(locked_line(z, support, 5), z)
        self.assertTrue(np.all(result >= support - 1e-10))
        self.assertAlmostEqual(float(np.min(result - support)), 0.0, places=8)
        self.assertLess(bow(z, np.c_[z * 0, result])["max_mm"], 1e-7)
        self.assertGreater(bow(z, np.c_[z * 0, support])["max_mm"], 5)

    def test_lean(self):
        self.assertAlmostEqual(locked_line([0, 1, 2], [0, 2, 4], 5)[0], np.tan(np.deg2rad(5)))
        with self.assertRaises(ValueError):
            locked_line([0, 0, 1], [0, 1, 2], 5)

    def test_independent(self):
        a, b = envelope("EQ14", "E19"), envelope("E19", "EQ14")
        self.assertEqual(a, b)
        self.assertLess(a["pitch_free"][1], envelope("EQ14")["pitch_free"][1])
        self.assertEqual(a["elbow"], envelope()["elbow"])
        self.assertEqual(a["knee"], envelope("EQ14")["knee"])
        self.assertNotEqual(a["pitch_load"], a["pitch_free"])
        self.assertTrue(np.allclose(phase_bounds(a, "Climb", ".R", 17)[0, 1], a["pitch_load"][0]))

    def test_soft(self):
        x = np.linspace(-60, 60, 101)
        y = softness(x, -18, 27)
        self.assertTrue(np.all(np.diff(y) >= 0) and np.min(y) == -18 and np.max(y) == 27)
        self.assertTrue(np.all(y[abs(x) < 14] == x[abs(x) < 14]))

    def test_stock(self):
        self.assertEqual(len(RECIPE["armour"]["straps"]), 2)
        self.assertTrue(RECIPE["armour"]["arc"] < 90)
        self.assertEqual(RECIPE["form"]["front"], "straight")


if __name__ == "__main__":
    unittest.main()
