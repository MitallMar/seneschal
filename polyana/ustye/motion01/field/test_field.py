"""Only disposable evidence and read-only catalog access. Never writes to the live journal."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path[:0] = [str(p) for p in Path(__file__).resolve().parents[:2]]
import choice
import matrix


class Choices(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.folder = self.root / "choices"
        self.a = "polyana/ustye/demo/A.md"
        self.b = "polyana/ustye/demo/B.md"
        (self.root / self.a).parent.mkdir(parents=True)
        for name in (self.a, self.b):
            (self.root / name).write_text(
                "Сверен текущий клип на стенде " + name, encoding="utf-8"
            )

    def add(self, name, key="a"):
        return choice.add(
            self.root, self.folder, key, name + ":1", "skip", "clip", "godot", "checked"
        )

    def report(self):
        return choice.report(self.root, self.folder)

    def test_move(self):
        self.add(self.a)
        self.add(self.a)
        a = self.root / self.a
        a.write_bytes(b"\n" + a.read_bytes())
        self.assertEqual([r["line"] for r in self.report()["records"]], [2])
        a.write_bytes(a.read_bytes() * 2)
        self.assertEqual(len(self.report()["stale"]), 1)
        a.write_bytes(b"changed")
        self.assertEqual(self.report()["records"], [])

    def test_separate(self):
        self.add(self.a)
        self.add(self.b, "b")
        self.assertEqual(self.report()["review"], ["clip"])
        self.assertNotIn(
            "текущий",
            "".join(p.read_text(encoding="utf-8") for p in self.folder.iterdir()),
        )

    def test_one_run(self):
        self.add(self.a)
        self.add(self.b)
        self.assertFalse(self.report()["review"])

    def test_duplicate_quote(self):
        (self.root / self.b).write_bytes((self.root / self.a).read_bytes())
        self.add(self.a)
        self.add(self.b, "b")
        self.assertFalse(self.report()["review"])

    def test_invalid(self):
        for name in [
            "../X.md",
            "polyana/ustye/../X.md",
            "polyana/ustye/motion01/demo.md",
        ]:
            with self.assertRaises(ValueError):
                self.add(name)
        with self.assertRaises(ValueError):
            choice.add(
                self.root,
                self.folder,
                "abc",
                self.a + ":1",
                "skip",
                "body",
                "none",
                "checked",
            )
        self.assertFalse(self.folder.exists())


class Matrix(unittest.TestCase):
    def test_hash(self):
        c = matrix.js(matrix.CAT / "DI-0107.json")
        r = matrix.js(matrix.RIGS)["records"]["DI-0107"]
        matrix.validate(c, r)
        c["versions"][0]["files"][0]["sha256"] = "bad"
        with self.assertRaises(ValueError):
            matrix.validate(c, r)

    @unittest.skipUnless(
        (matrix.KIT / "checks/summary.json").is_file(), "Нужны локальные материалы"
    )
    def test_release(self):
        state = matrix.build()
        self.assertEqual(len(state["profiles"]), 8)
        self.assertEqual(sum(state["totals"].values()), len(state["rows"]) * 8)
        self.assertEqual(state["totals"]["stale"], 0)
        rows = {
            r["ref"]: {k: c[0] for k, c in r["cells"].items()} for r in state["rows"]
        }
        self.assertEqual(rows["DI-0107@fit02"]["orc_m"], "motion")
        self.assertEqual(rows["DI-0107@fit02"]["orc_f"], "unknown")
        self.assertEqual(rows["DI-0107@pilot01"]["orc_f"], "motion")
        self.assertEqual(rows["DI-0107@pass01"]["orc_f"], "fit")
        self.assertEqual(rows["DI-0107@pass01"]["orc_m"], "review")
        self.assertEqual(rows["DI-0115@v01"]["issar_f"], "absent")
        self.assertEqual(rows["DI-0052@E37_model01"]["human_m"], "unknown")
        self.assertEqual(rows["DI-0118@v01"]["orc_m"], "unknown")
        self.assertEqual(rows["DI-0115@v01"]["human_f"], "motion")
        self.assertEqual(rows["DI-0108@watch01"]["orc_m"], "review")


if __name__ == "__main__":
    unittest.main(verbosity=2)
