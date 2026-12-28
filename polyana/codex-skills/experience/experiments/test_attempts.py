"""Policy checks with synthetic controls and offline historical inputs."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import attempts as A
import replay


def case(values):
    rows = [
        {
            "n": i,
            "base": i - 1,
            "score": v,
            "verified": False,
            "gate": "open",
            "strategy": "probe" + str(i),
            "blocker": "edge",
            "proof": "row" + str(i),
            "cost": {"seconds": 1, "usd": 0.1, "tokens": 20},
        }
        for i, v in enumerate(values, 1)
    ]
    return {
        "plan": {
            "id": "example",
            "metric": "score",
            "direction": "max",
            "target": 10,
            "min_gain": 1,
            "max_attempts": 6,
            "limits": {},
        },
        "baseline": {"score": 5, "proof": "control"},
        "attempts": rows,
    }


class TestAttempts(unittest.TestCase):
    def test_gain(self):
        r = A.evaluate(case([6, 7, 9]))
        self.assertEqual(
            (r["best_vs_first"], r["best_vs_baseline"], r["signal"]), (3, 4, "progress")
        )
        self.assertEqual(r["measured_cost"]["tokens"], 60)
        self.assertAlmostEqual(r["gain_per_unit_to_best"]["seconds"], 4 / 3)

    def test_threshold(self):
        d = case([10])
        self.assertEqual(A.evaluate(d)["signal"], "blocked")
        d["attempts"][0].update(gate="pass", blocker=None)
        self.assertEqual(A.evaluate(d)["signal"], "confirm")
        d["attempts"][0]["verified"] = True
        self.assertEqual(A.evaluate(d)["confirmed"], 1)
        self.assertEqual(A.evaluate(d)["next_action"], "stop")

    def test_stalled(self):
        d = case([5.1, 5.2, 5.3])
        self.assertEqual(
            [x["signal"] for x in A.evaluate(d)["history"]],
            ["check_inputs", "change_method", "review"],
        )
        for row in d["attempts"]:
            row["strategy"] = "same"
        self.assertEqual(A.evaluate(d)["signal"], "change_method")

    def test_cumulative(self):
        r = A.evaluate(case([5.6, 6.1]))
        self.assertEqual((r["signal"], r["history"][-1]["flat"]), ("progress", 0))

    def test_no_recovery_as_win(self):
        r = A.evaluate(case([8, 4, 8]))
        self.assertEqual(r["best_candidate"], 1)
        self.assertEqual(r["cost_after_best"]["tokens"], 40)
        self.assertEqual(r["history"][-1]["local_gain"], 4)
        self.assertEqual(r["signal"], "change_method")

    def test_rollback(self):
        r = A.evaluate(case([8, 6]))
        self.assertEqual(
            (r["signal"], r["last_vs_best"], r["best_candidate"]), ("regression", -2, 1)
        )

    def test_branch(self):
        d = case([6, 3, 7])
        d["attempts"][2]["base"] = 1
        r = A.evaluate(d)
        self.assertEqual(r["history"][-1]["local_gain"], 1)

    def test_guard(self):
        d = case([6, 15])
        d["attempts"][1]["gate"] = "unsafe"
        r = A.evaluate(d)
        self.assertEqual(
            (r["best_candidate"], r["confirmed"], r["signal"]), (1, None, "protect")
        )

    def test_min_decimal(self):
        d = case([0.2])
        d["baseline"]["score"] = 0.3
        d["plan"].update(direction="min", target=0.1, min_gain=0.1)
        self.assertEqual(A.evaluate(d)["signal"], "progress")

    def test_pending(self):
        d = case([6, 7])
        d["attempts"][1].update(gate="pending", score=None, cost={})
        r = A.evaluate(d)
        self.assertEqual((r["signal"], r["next_action"]), ("verify_status", "hold"))
        self.assertFalse(r["measured_cost"])
        d["attempts"].append(dict(d["attempts"][0], n=3, proof="extra"))
        with self.assertRaises(ValueError):
            A.evaluate(d)

    def test_invalid_is_not_zero(self):
        for gate, signal in [("invalid", "repair_measurement"), ("error", "technical")]:
            d = case([None])
            d["attempts"][0].update(gate=gate)
            self.assertEqual(A.evaluate(d)["signal"], signal)
            self.assertIsNone(A.evaluate(d)["first_score"])

    def test_budget(self):
        d = case([6, 7])
        d["plan"]["limits"] = {"usd": 0.3}
        self.assertEqual(A.evaluate(d)["next_action"], "stop")
        d["next"] = {"usd": 0.1}
        self.assertFalse(A.evaluate(d)["limits"])
        d["next"]["usd"] = 0.100001
        self.assertEqual(A.evaluate(d)["next_action"], "stop")
        del d["attempts"][0]["cost"]["usd"]
        r = A.evaluate(d)
        self.assertIn("usd", r["missing_cost"])
        self.assertEqual(r["next_action"], "stop")

    def test_limits(self):
        d = case([6, 7])
        d["plan"].update(max_attempts=2, limits={"tokens": 40, "seconds": 2})
        self.assertEqual(len(A.evaluate(d)["limits"]), 3)

    def test_bad_rows(self):
        for change in (
            {"n": 4},
            {"base": 2},
            {"proof": "row1"},
            {"score": float("nan")},
            {"verified": True},
            {"cost": {"seconds": -3}},
            {"cost": {"tokens": 1.2}},
            {"gate": "bad"},
        ):
            d = case([6, 7])
            d["attempts"][1].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                A.evaluate(d)

    def test_no_prior(self):
        d = case([0, 2])
        del d["baseline"]
        d["attempts"][0]["base"] = None
        r = A.evaluate(d)
        self.assertIsNone(r["best_vs_baseline"])
        self.assertEqual(r["best_vs_first"], 2)
        self.assertEqual(r["history"][0]["signal"], "baseline")

    def test_threshold_cannot_hide_regression(self):
        d = case([12, 10])
        for r in d["attempts"]:
            r.update(gate="pass", verified=True, blocker=None)
        result = A.evaluate(d)
        self.assertEqual(result["confirmed"], 1)
        self.assertEqual(result["signal"], "regression")
        self.assertEqual(result["next_action"], "stop")

    def test_failed_attempt_is_charged(self):
        d = case([None, 8])
        d["attempts"][0]["gate"] = "error"
        d["attempts"][1]["base"] = 0
        result = A.evaluate(d)
        self.assertEqual(result["gain_per_unit_to_best"]["seconds"], 1.5)
        self.assertEqual(result["measured_cost"]["tokens"], 40)

    def test_history(self):
        r = replay.replay()
        self.assertEqual(r["trajectory"], [8, 9, 13, 16])
        self.assertEqual(len(r["after_two"]["cases"]), 4)
        self.assertEqual(
            r["after_two"]["third_selected"], ["sword_q01", "helm_q03_breach"]
        )
        self.assertEqual(r["after_two"]["third_generation_seconds"], 74.001)
        self.assertTrue(all(x["confirmed"] is None for x in r["records"]))
        self.assertEqual(
            [x["signal"] for x in r["cavern"]["history"]], ["protect", "verified"]
        )
        self.assertEqual(r["cavern"]["best_vs_baseline"], 30.95)


if __name__ == "__main__":
    unittest.main(verbosity=2)
