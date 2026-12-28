"""Only temporary records. The public examples are read, never edited."""

import contextlib
import io
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import negative as N


class Cases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.doc = "polyana/ustye/lab/TEST.md"
        self.file = self.root / self.doc
        self.file.parent.mkdir(parents=True)
        self.line = "При двух ракурсах опора сдвинулась на 12 мм."
        self.file.write_bytes(self.line.encode())
        self.case = {
            "id": "test-1",
            "scope": "ustye",
            "trial": "Опоры длина",
            "attempts": None,
            "kind": "unresolved",
            "match": ["MoCap04 опоры"],
            "observed": self.line,
            "cause": None,
            "alternative": "Третий ракурс",
            "factors": {"conditions": "два вида", "method": "старый метод"},
            "test": "Сверить опоры",
            "sources": [self.doc + ":1"],
        }

    def test_shift_duplicate_edit(self):
        N.record(self.root, self.case)
        self.file.write_bytes(("Введение\n" + self.line).encode())
        rows, err = N.inventory(self.root)
        self.assertFalse(err)
        self.assertEqual(rows[0]["refs"], [self.doc + ":2"])
        self.assertIn(
            "Повтор", N.record(self.root, dict(self.case, sources=[self.doc + ":2"]))
        )
        for s in [self.line + "\n" + self.line, self.line.replace("12", "13"), ""]:
            self.file.write_bytes(s.encode())
            rows, err = N.inventory(self.root)
            self.assertFalse(rows)
            self.assertEqual(len(err), 1)

    def test_all_anchors(self):
        self.file.write_bytes((self.line + "\nОбнаружение повторено в клипе.").encode())
        N.record(self.root, dict(self.case, sources=[self.doc + ":1", self.doc + ":2"]))
        self.file.write_bytes(self.line.encode())
        self.assertFalse(N.inventory(self.root)[0])

    def test_alias(self):
        N.record(self.root, self.case)
        with self.assertRaises(ValueError):
            N.record(self.root, dict(self.case, id="test-2"))

    def test_threads(self):
        with ThreadPoolExecutor(3) as pool:
            results = list(pool.map(lambda _: N.record(self.root, self.case), range(3)))
        self.assertEqual(results.count("Сохранено локально"), 1)
        self.assertEqual(len(N.inventory(self.root)[0]), 1)

    def test_read_only(self):
        before = set(self.root.rglob("*"))
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            N.hint(self.root, "all", "не связано с задачей")
        self.assertFalse(buf.getvalue())
        self.assertEqual(set(self.root.rglob("*")), before)

    def test_source_scope(self):
        for ref in (
            "../test.md:1",
            "polyana/../test.md:1",
            "codex/ustye:ustye/README.md:1",
            "codex/dolya-iskatelya:other/one.md:1",
            "C:/Example/test.md:1",
        ):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                N.record(self.root, dict(self.case, sources=[ref]))
        self.assertFalse((self.root / N.INBOX).exists())

    def test_unfounded(self):
        for bad in [
            {"attempts": 0},
            {"attempts": True},
            {"cause": "гипотеза"},
            {"test": "password=123"},
            {"id": "../oops"},
            {"trial": "example@site.ru"},
        ]:
            with self.assertRaises(ValueError):
                N.record(self.root, self.case | bad)

    def test_revisit(self):
        r = self.case
        self.assertIn("не указано", N.route(r, []))
        self.assertIn("не указано", N.route(r, ["conditions=Два   вида."]))
        self.assertIn("воспроизводимости", N.route(r, [], True))
        self.assertIn("малой парной", N.route(r, ["conditions=три вида"]))
        self.assertIn("Нет исходного", N.route(r, ["version=2.0"]))
        self.assertIn(
            "несколько", N.route(r, ["conditions=три вида", "method=новая модель"])
        )
        with self.assertRaises(ValueError):
            N.route(r, ["conditions=три вида"], True)
        with self.assertRaises(ValueError):
            N.route(r, ["method=изменено"])

    def test_area_version(self):
        self.assertFalse(N.search([self.case], "MoCap05 опоры"))
        self.assertFalse(N.search([self.case], "MoCap04 опоры", "anna-c1"))
        self.assertTrue(N.search([self.case], "MoCap04 опоры", "ustye"))
        self.assertFalse(N.search([self.case], "опоры"))

    def test_broken_record(self):
        folder = self.root / N.INBOX
        folder.mkdir(parents=True)
        (folder / "bad.json").write_bytes(b"{}")
        N.record(self.root, self.case)
        rows, errors = N.inventory(self.root)
        self.assertEqual((len(rows), len(errors)), (1, 1))

    def test_local_scope_no_git(self):
        with patch.object(N.G, "git", side_effect=AssertionError):
            rows, _ = N.inventory(N.L.ROOT, "anna-c1")
        self.assertTrue(
            any(x["id"] == "forest-jump" and x["cause"] is None for x in rows)
        )
        self.assertTrue(all(x["scope"] == "anna-c1" for x in rows))

    def test_weekly_upgrade_and_stale(self):
        base = {
            "schema": 1,
            "lessons": {},
            "cards": {},
            "anchors": {},
            "proposals": {},
            "analogies": {},
            "method": "test",
            "docs": {},
            "refs": {},
            "skills": {},
            "warnings": [],
        }
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            N.G.weekly(self.root, base, True)
            N.G.weekly(self.root, dict(base, setbacks={"abc": "v1"}), True)
            N.G.weekly(
                self.root, dict(base, setbacks={"abc": "v2", "test": "v1"}), True
            )
            path = self.root / N.G.OUT / "latest.json"
            old = path.read_bytes()
            N.G.weekly(self.root, dict(base, setbacks={}, warnings=["stale"]), True)
            self.assertEqual(path.read_bytes(), old)
        for marker in ("исходный срез 1", "updated 1 · abc", "added 1 · test"):
            self.assertIn(marker, buf.getvalue())

    def test_branch_from_local_ref(self):
        case = dict(self.case, sources=["codex/dolya-iskatelya:dolya/TEST.md:1"])
        with patch.object(N.G, "git", return_value=self.line.encode()) as git:
            N.record(self.root, case)
            self.assertEqual(len(N.inventory(self.root)[0]), 1)
            git.assert_called_with(
                self.root, "show", "origin/codex/dolya-iskatelya:dolya/TEST.md"
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
