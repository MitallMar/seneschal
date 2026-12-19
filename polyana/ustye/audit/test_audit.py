"""Small offline regression tests. No game files or installed packages required."""

import io
import struct
import subprocess
import sys
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import action
import check
import pairs


class CommandTests(unittest.TestCase):
    def test_isolated_entry_points(self):
        for script in ("action.py", "pairs.py", "check.py", "challenge.py"):
            with self.subTest(script=script):
                result = subprocess.run(
                    [sys.executable, "-I", "-B", "-X", "utf8", Path(__file__).with_name(script), "--help"],
                    capture_output=True, timeout=15,
                )
                self.assertEqual(result.returncode, 0, result.stderr)


class PairTests(unittest.TestCase):
    def setUp(self):
        self.data = [{"seed": i, "plan": p, "grams": v}
                     for i, p, v in [(1, "b", 9), (3, "a", 3), (2, "b", 0),
                                     (2, "a", 2), (1, "a", 1), (3, "b", 2)]]

    def compare(self, data):
        return pairs.compare(data, ["seed"], "plan", "a", "b", "grams", {}, 3)

    def test_matched_by_key_not_order(self):
        stats = self.compare(self.data)
        self.assertEqual(stats, self.compare(reversed(self.data)))
        self.assertAlmostEqual(stats["delta"], 5 / 3)
        self.assertEqual(stats["median"], -1)
        self.assertEqual(stats["omit_one"], [-1.5, 3.5])
        self.assertEqual(stats["max_case"], {"key": {"seed": "1"}, "a": 1, "b": 9})
        self.assertEqual(stats["min_case"]["key"]["seed"], "2")
        self.assertEqual((stats["plus"], stats["equal"], stats["minus"]), (1, 0, 2))

    def test_one_pair(self):
        stats = pairs.differences([(0, 0)])
        self.assertEqual(stats["equal"], 1)
        self.assertIsNone(stats["omit_one"])

    def test_reject_duplicate_even_at_same_size(self):
        with self.assertRaisesRegex(ValueError, "повтор"):
            self.compare([self.data[2]] + self.data[1:])

    def test_unmatched_and_missing_whole_pair(self):
        with self.assertRaisesRegex(ValueError, "без пары"):
            self.compare(self.data[1:])
        with self.assertRaisesRegex(ValueError, "ожидалось"):
            self.compare([r for r in self.data if r["seed"] != 1])

    def test_numeric_validation(self):
        for v in ("NaN", "inf", "", None, True, 1e309):
            with self.subTest(v=v), self.assertRaises(ValueError):
                self.compare([dict(self.data[0], grams=v)] + self.data[1:])

    def test_design_not_inferred_from_results(self):
        with self.assertRaisesRegex(ValueError, "лишний"):
            pairs.matrix([{"seed": 1}, {"seed": 3}], ["seed"], [(1,), (2,)])
        with self.assertRaisesRegex(ValueError, "пропущено"):
            pairs.matrix([{"seed": 1}], ["seed"], [(1,), (2,)])

    def test_malformed_csv(self):
        for text in ("a,a\n1,2\n", "a,b\n1,2,3\n", "a,b\n1\n"):
            with patch.object(Path, "open", return_value=io.StringIO(text)), self.assertRaises(ValueError):
                list(pairs.rows(Path("data.csv")))

    def test_bad_json(self):
        for text in ('{"n":1,"n":2}', '{"n":NaN}', '[1e400]'):
            with self.assertRaises(ValueError):
                pairs.loads(text)


class LogTests(unittest.TestCase):
    path = Path("demo.log")
    summary = "DEMO checks 16 failures 0"

    def run_log(self, text, code=0, out=None, err=""):
        streams = {".log": text, ".out": text if out is None else out, ".err": err}
        with patch.object(Path, "read_text", lambda p, **kw: streams[p.suffix]):
            return action.verify_run(self.path, self.summary, code, True)

    def test_complete(self):
        self.assertEqual(self.run_log("Godot\n" + self.summary + "\n"), self.summary)

    def test_wrong_exit(self):
        with self.assertRaisesRegex(ValueError, "код завершения"):
            self.run_log(self.summary, code=1)

    def test_bad_stderr(self):
        with self.assertRaisesRegex(ValueError, "stderr"):
            self.run_log(self.summary, err="ERROR: resources still in use")

    def test_different_stdout(self):
        with self.assertRaisesRegex(ValueError, "отличается"):
            self.run_log(self.summary, out="another run")

    def test_embedded_errors(self):
        for line in ("UI clipped", "FAIL job", "CHECK FAILED x", "SCRIPT ERROR: x",
                     " WARNING: x", "USER ERROR: x", "DEMO checks 15 failures 1"):
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, "ошибка"):
                self.run_log("Godot\n" + line + "\n" + self.summary)

    def test_bad_final(self):
        for text in ("", "loading", self.summary + "1", self.summary + "\n" + self.summary,
                     self.summary + "\nstopped"):
            with self.assertRaises(ValueError):
                self.run_log(text)

    def test_png_structure(self):
        def chunk(name, body):
            return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))
        png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(b"\0\xff")) + chunk(b"IEND", b""))
        with patch.object(Path, "read_bytes", return_value=png):
            action.picture(Path("frame.png"), (1, 1))
            with self.assertRaises(ValueError):
                action.picture(Path("frame.png"), (2, 1))
        for bad in (png[:-3], png + b"x", png[:22] + b"x" + png[23:]):
            with patch.object(Path, "read_bytes", return_value=bad), self.assertRaises(ValueError):
                action.picture(Path("frame.png"), (1, 1))

    def test_one_failure_does_not_hide_other_results(self):
        def bad():
            raise ValueError("case 17")
        result = check.audit({"bad": (bad,), "good": (lambda: {"total": 42},)})
        self.assertEqual(result["bad"], {"ok": False, "error": "case 17"})
        self.assertEqual(result["good"], {"ok": True, "total": 42})


if __name__ == "__main__":
    unittest.main()
