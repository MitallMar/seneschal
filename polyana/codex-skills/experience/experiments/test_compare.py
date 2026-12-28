"""Only saved inputs and in-memory counterexamples."""

import csv
import json
import sys
import unittest
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare as tool


class Design(unittest.TestCase):
    def setUp(self):
        self.plan = {
            "question": "Проверка",
            "key": ["id"],
            "factor": "mode",
            "variants": ["A", "B"],
            "metric": "n",
            "unit": "мир",
            "cases": [[1, "same"], [2, "same"], [3, "new"]],
        }
        self.rows = [
            {"id": i, "mode": v, "n": n if v == "B" else 4}
            for i, n in enumerate([6, 6, 1], 1)
            for v in "AB"
        ]

    def test_reversal(self):
        r = tool.compare(self.plan, reversed(self.rows))
        self.assertTrue(r["sign_change"])
        self.assertAlmostEqual(r["by_case"]["delta"], 1 / 3)
        self.assertAlmostEqual(r["by_group"]["delta"], -0.5)

    def test_both_arms_wrong(self):
        self.rows[0]["id"] = self.rows[1]["id"] = 9
        with self.assertRaisesRegex(ValueError, "лишний"):
            tool.compare(self.plan, self.rows)

    def test_missing_both(self):
        with self.assertRaisesRegex(ValueError, "пропущено"):
            tool.compare(self.plan, self.rows[2:])

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "повтор"):
            tool.compare(self.plan, self.rows + self.rows[:1])

    def test_bad_values(self):
        for x in ("NaN", "inf", None, False, ""):
            with self.subTest(x=x), self.assertRaises(ValueError):
                tool.compare(self.plan, [dict(self.rows[0], n=x), *self.rows[1:]])

    def test_bad_plan(self):
        for changed in [
            {"split": "other"},
            {"cases": [[1, "r"], ["1", "r"]]},
            {"variants": ["A", "A"]},
            {"key": ["mode"]},
        ]:
            with self.subTest(change=changed), self.assertRaises(ValueError):
                tool.design(self.plan | changed)

    def test_zero_and_other(self):
        r = tool.compare(
            self.plan, [dict(self.rows[0], n=0), *self.rows[1:], {"mode": "C"}]
        )
        self.assertEqual((r["rows_used"], r["rows_other"]), (6, 1))
        self.assertEqual(r["by_case"]["a"], 8 / 3)

    def test_one(self):
        r = tool.compare(self.plan | {"cases": [[1, "r"]]}, self.rows[:2])
        self.assertIsNone(r["by_group"]["omit_one"])


class Historical(unittest.TestCase):
    def test_clips(self):
        f = tool.AUDIT.parent / "workshop/mocap04/RESULTS.csv"
        r = tool.run(HERE / "mocap04.json", f)
        with f.open(encoding="utf-8-sig") as src:
            data = [row for row in csv.DictReader(src) if row["method"] == "budget"]
        self.assertEqual(
            [x["clip"] for x in data if x["contact_ok"] == "0"], ["K01_Ambush"]
        )
        self.assertEqual(r["by_case"]["b"], mean(int(x["contact_ok"]) for x in data))
        self.assertEqual((r["by_group"]["n"], r["by_group"]["b"]), (5, 0.8))

    def test_archive_plans(self):
        import series

        plan = tool.pairs.read(HERE / "economy06.json")
        self.assertEqual({i for i, _ in plan["cases"]}, set(series.WORLD_SEEDS))
        self.assertTrue(set(plan["variants"]) <= set(series.TAGS))

    def test_local(self):
        routes = Path("C:/Polyana/_work/Ustye/Route05/series/result/series.jsonl")
        economy = Path("C:/Polyana/Dolya/qa/Economy06/result/bench.csv")
        if not (routes.exists() and economy.exists()):
            self.skipTest("Нет локальных серий")
        r = tool.run(HERE / "route05.json", routes)
        self.assertNotIn("by_case", r)
        self.assertEqual(
            (r["strata"]["layer"]["by_case"]["n"], r["strata"]["site"]["by_case"]["n"]),
            (4, 30),
        )
        self.assertEqual(
            (
                r["strata"]["layer"]["by_case"]["plus"],
                r["strata"]["site"]["by_case"]["plus"],
            ),
            (2, 30),
        )
        rows = [
            json.loads(line)
            for line in routes.read_text(encoding="utf-8-sig").splitlines()
        ]
        self.assertEqual(sum(r["changes"] for r in rows), 483)
        self.assertEqual(sum(r["changes"] == 0 for r in rows), 19)
        self.assertTrue(all(r["accepted"] is True for r in rows))
        r = tool.run(HERE / "economy06.json", economy)
        self.assertEqual(
            (r["by_case"]["n"], r["by_case"]["delta"], r["by_case"]["plus"]),
            (8, 2.625, 5),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
