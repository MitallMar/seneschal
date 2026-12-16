"""Independent test roots. No real editor, user config, skills or hook installation."""

import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import learn as L

RULE = "Перед сравнением проверь привязку каждой серии к исходной позе и номеру прогона."


def report(name):
    return f"""Опыт: test-{name}
Сбой: Потеряна связь с исходной позой.
Исправление: Добавлен номер прогона.
Проверка: В повторе совпали все 40 поз.
Источник: {name}.md:1
Тема: съёмка
Правило: {RULE}"""


def results():
    return [{"case": "case" + str(n), "A": n >= 2, "B": True, "critical": False} for n in range(8)]


class TestLessons(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.docs = self.root / L.REPORTS
        self.docs.mkdir(parents=True)
        for name in ("Test1", "Test2"):
            (self.docs / (name + ".md")).write_text(
                "Итог контрольной серии " + name, encoding="utf-8"
            )
        self.target = self.root / L.PACKAGES / L.CAPTURE
        self.target.parent.mkdir(parents=True)
        self.target.write_bytes(b"# Original\n")
        self.out = self.root / L.OUT
        self.before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.event = {
            "cwd": str(self.root),
            "hook_event_name": "Stop",
            "session_id": "x",
            "turn_id": "t",
            "stop_hook_active": False,
            "last_assistant_message": "private words",
            "transcript_path": "not read",
        }

    def draft(self):
        L.record(self.root, report("Test1"))
        return L.record(self.root, report("Test2"))[1]["proposals"][0]

    def test_isolated_repeat(self):
        p = self.draft()
        self.assertIn("+" + RULE, p["diff"])
        ver, data = L.record(self.root, report("Test2"))
        self.assertEqual(len(data["records"]), 2)
        self.assertEqual(ver, L.scan(self.root)[0])
        self.assertEqual(len(list((self.out / "history").iterdir())), 2)
        self.assertEqual(self.before, {path: path.read_bytes() for path in self.before})

    def test_real_stop_input(self):
        (self.docs / "Test1.md").write_text(
            "Контрольный результат первого повтора.\n## Разбор опыта\n" + report("Test1"),
            encoding="utf-8",
        )
        L.stop(self.root, self.event)
        raw = (self.out / "review.json").read_bytes()
        self.assertEqual(len(json.loads(raw)["records"]), 1)
        self.assertNotIn(b"private words", raw)
        self.assertFalse(json.loads(raw)["proposals"])

    def test_skip(self):
        for other in (
            {"hook_event_name": "SubagentStop"},
            {"stop_hook_active": True},
            {"cwd": str(self.root.parent)},
            {"agent_id": "other"},
        ):
            L.stop(self.root, self.event | other)
        self.assertFalse(self.out.exists())

    def test_same_document(self):
        L.record(self.root, report("Test1"))
        data = L.record(self.root, report("Test2").replace("Test2.md", "Test1.md"))[1]
        self.assertFalse(data["proposals"])

    def test_duplicate_quote(self):
        (self.docs / "Test2.md").write_bytes((self.docs / "Test1.md").read_bytes() + b"\nother")
        L.record(self.root, report("Test1"))
        self.assertFalse(L.record(self.root, report("Test2"))[1]["proposals"])

    def test_scope_and_pending(self):
        for sample in [
            "",
            report("Test1").replace("Test1.md", "../Test1.md"),
            report("Test1").replace("съёмка", "../escape"),
            report("Test1").replace("В повторе", "Не проверено"),
            report("Test1") + "\nПроверка: OK",
            report("Test1").replace("В повторе", "password="),
        ]:
            with self.assertRaises(ValueError):
                L.record(self.root, sample)
        self.assertFalse(self.out.exists())

    def test_changed_evidence(self):
        self.draft()
        f = self.docs / "Test1.md"
        f.write_bytes(f.read_bytes() + b"\nchanged")
        data = L.scan(self.root)[1]
        self.assertFalse(data["proposals"])
        self.assertTrue(any("inbox" in w for w in data["warnings"]))

    def test_existing_rule(self):
        self.target.write_text(RULE, encoding="utf-8")
        for n in ("Test1", "Test2"):
            self.assertFalse(L.record(self.root, report(n))[1]["proposals"])

    def test_stale_target(self):
        p = self.draft()
        self.target.write_bytes(b"Changed\n")
        new = L.build(self.root)["proposals"][0]
        self.assertNotEqual(p["id"], new["id"])
        self.assertEqual(new["status"], "ожидает парной проверки")

    def test_bad_approvals(self):
        for field, val in [("B", False), ("critical", True), ("A", None), ("case", "case1")]:
            pairs = results()
            pairs[4][field] = val
            self.assertNotEqual(L.judge(pairs), "на рассмотрение")
        self.assertEqual(L.judge(results()[:7]), "недостаточно данных")
        self.assertEqual(L.judge(results()), "на рассмотрение")

    def test_hashed_inputs(self):
        p = self.draft()
        d = self.out / "trials" / p["id"]
        d.mkdir(parents=True)
        pairs = results()
        for row in pairs:
            for arm in "AB":
                raw = (row["case"] + arm).encode()
                (d / (row["case"] + "-" + arm + ".txt")).write_bytes(raw)
                row["sha" + arm] = L.digest(raw)
        (d / "pairs.json").write_bytes(L.encode({"id": p["id"], "base": p["base"], "pairs": pairs}))
        self.assertEqual(L.assess(self.root, p)[0], "на рассмотрение")
        (d / "case0-A.txt").write_bytes(b"replaced")
        self.assertNotEqual(L.assess(self.root, p)[0], "на рассмотрение")
        self.assertEqual(self.target.read_bytes(), b"# Original\n")

    def test_parallel_stop(self):
        self.draft()
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda _: L.stop(self.root, self.event), range(4)))
        self.assertEqual(json.loads((self.out / "review.json").read_bytes()), L.build(self.root))

    def test_legacy_replay(self):
        pilot = L.ROOT / "outputs/anna-c1-pilot/observations.json"
        if not pilot.exists():
            self.skipTest("Нет локального протокола C1")
        log = json.loads(pilot.read_text(encoding="utf-8"))
        scores = {
            r["id"]: all(r["observations"][k]["status"] == "pass" for k in ("answer", "source"))
            for r in log["runs"]
        }
        pairs = [
            {
                "case": str(n),
                "A": scores["A" + str(n)],
                "B": scores["B" + str(n)],
                "critical": False,
            }
            for n in range(1, 9)
        ]
        self.assertEqual(L.judge(pairs), "нет доказанного выигрыша")


if __name__ == "__main__":
    unittest.main(verbosity=2)
