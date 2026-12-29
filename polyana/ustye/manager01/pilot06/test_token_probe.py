"""Проверки измерителя без обращения к модели."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import token_probe as t


class Probe(unittest.TestCase):
    def test_usage_components(self):
        raw = dict(input_tokens=200, cached_input_tokens=170, output_tokens=40, reasoning_output_tokens=10)
        values = t.counters(raw)
        self.assertEqual(values["total"], 240)
        self.assertEqual(values["uncached_total"], 70)
        for changes in (dict(input_tokens=-1), dict(output_tokens=0), dict(cached_input_tokens=201),
                        dict(reasoning_output_tokens=True)):
            with self.assertRaises(ValueError):
                t.counters(dict(raw, **changes))
        with self.assertRaises(ValueError):
            t.counters({})

    def test_paired_statistics(self):
        rows = []
        for i, mode in enumerate(t.ORDER):
            x = dict(empty=100, screen=140, full=150)[mode]
            rows.append(dict(mode=mode, input=x, output=i, total=x+i, cached=0, accepted=True, coverage=True))
        stats = t.stats(rows)
        self.assertEqual(stats["total"]["paired"], [11, 9, 9, 11])
        self.assertEqual(stats["total"]["saved"], 10)
        self.assertEqual(stats["input"]["relative_to_increment"], 20)
        self.assertEqual(stats["total"]["screen_above_control"], 44.5)
        with self.assertRaises(ValueError):
            t.stats(rows[:-1])

    def test_distinct_findings(self):
        report = t.example.example_review(screen=True)
        self.assertTrue(t.coverage(report["findings"]))
        self.assertFalse(t.coverage(report["findings"][:-1]))
        questions = [x for x in report["findings"] if x["kind"] == "question"]
        questions[0]["refs"] += questions[1]["refs"]
        questions[1]["refs"] = ["1.6.1"]
        self.assertFalse(t.coverage(report["findings"]))

    def test_same_context_and_independent_memory(self):
        root = t.stand.fresh("checks-token")
        print(root, flush=True)
        with patch.object(t.subprocess, "run", side_effect=AssertionError("Модель не нужна")):
            source = t.build(root)
            a, b = [t.json.loads((root/(name+".txt")).read_text(encoding="utf-8").removeprefix(t.PROMPT))
                    for name in ("screen", "full")]
            self.assertEqual(a["context"], b["context"])
            self.assertEqual([len(x["messages"]) for x in (a, b)], [12, 20])
            self.assertEqual(a["messages"], [row for row in b["messages"]
                              if int(row["ref"].split(".")[1]) in a["selected"]])
            report = t.example.example_review(screen=True)
            report.pop("ticket")
            self.assertTrue(t.coverage(t.validate(root, source, "screen", t.storage.encode(report))))
            with self.assertRaisesRegex(ValueError, "Не все реплики"):
                t.validate(root, source, "full", t.storage.encode(report))
            report["context"].extend(r["ref"] for r in b["messages"] if r not in a["messages"])
            self.assertTrue(t.coverage(t.validate(root, source, "full", t.storage.encode(report))))
            with self.assertRaisesRegex(ValueError, "Не все реплики"):
                t.validate(root, source, "screen", t.storage.encode(report))
            for variant in ("screen","full"):
                with t.closing(t.storage.connect(root / variant / "base.sqlite")) as db:
                    self.assertIsNone(t.idle.last(db,"done"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
