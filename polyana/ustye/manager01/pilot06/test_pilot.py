"""Независимые входы и отказы в пробе 06. Базы тестов целиком в памяти."""
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import demo
import stand
from stand import f, journal, storage, monitor, MAKER, STUDIO, WORK, IDS
from flow import OFFICE


class PilotBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = stand.fresh("checks")
        print(cls.folder, flush=True)

    def setUp(self):
        self.root = self.folder / self._testMethodName
        for name in stand.NAMES.values():
            (self.root / name).mkdir(parents=True)
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript((storage.HERE / "schema.sql").read_text(encoding="utf-8"))
        self.api = stand.Source()
        stand.prepare(self.db, self.api)

    def card(self):
        return f.refresh(self.db, self.api, self.root)["cards"][0]

    def to(self, stage):
        for kind, step in f.STEPS.items():
            packet = self.api.send(self.db, kind, demo.VALUES.get(kind, ""))
            f.put(self.root, step[1], packet)
            card = self.card()
            self.assertEqual(f.current(self.db)["stage"], kind)
            if stage == kind:
                return card
        self.fail(stage)


class Pilot(PilotBase):
    def test_independent_source_and_repeat(self):
        turn, item = self.api.add(STUDIO, "U", "Для макета v2 выбираю синее стекло. Передай Управляющему.")
        p = f.packet(STUDIO, turn, item, "decision", WORK, "v2", "синее стекло")
        self.assertIn("1.2", self.card()["result"])
        calls = self.api.opened.copy()
        f.put(self.root, STUDIO, p)
        self.assertIn("синее стекло", self.card()["result"])
        self.assertIn("синее стекло", f.lookup.concise(self.db, "макет маяка"))
        self.assertIsNone(f.inbox(self.db, OFFICE))
        self.assertEqual(f.inbox(self.db, MAKER)["id"], "pilot.lamp@2")
        self.assertEqual(f.receive(self.db, STUDIO, p), "pilot.lamp@2")
        f.put(self.root, STUDIO, dict(p, ticket="9"*64))
        self.assertIn("Нет подтверждения", self.card()["result"])
        self.assertEqual(calls, self.api.opened)
        self.assertEqual(storage.integrity(self.db)["changes"], 2)

    def test_quote_or_negation(self):
        for text in ("«Для макета v2 выбираю синее стекло. Передай Управляющему.»",
                     "Для макета v2 выбираю синее стекло. Не передавай Управляющему.",
                     "Для макета v2 выбираю синее стекло."):
            turn, item = self.api.add(STUDIO, "U", text)
            f.put(self.root, STUDIO, f.packet(STUDIO, turn, item, "decision", WORK, "v2", "синее стекло"))
        self.assertIn("Не совпала роль или реплика", self.card()["result"])
        self.assertEqual(f.current(self.db)["id"], WORK)

    def test_wrong_role(self):
        turn, item = self.api.add(STUDIO, "A", "Для макета v2 выбираю синее стекло. Передай Управляющему.")
        f.scan(self.db, self.api, self.root)
        with self.assertRaisesRegex(ValueError, "роль"):
            f.receive(self.db, STUDIO, f.packet(STUDIO, turn, item, "decision", WORK, "v2", "синее стекло"))

    def test_false_binding(self):
        p = self.api.send(self.db, "decision", "синее стекло")
        f.scan(self.db, self.api, self.root)
        for actor, diff in [(MAKER, {}), (STUDIO, dict(sender=IDS[MAKER])),
                            (STUDIO, dict(project="other")), (STUDIO, dict(work="other")),
                            (STUDIO, dict(item="missing")), (STUDIO, dict(schema=True)),
                            (STUDIO, dict(schema=2)), (STUDIO, dict(value="красное стекло")),
                            (STUDIO, dict(target=OFFICE))]:
            with self.subTest(diff=diff), self.assertRaises(ValueError):
                f.receive(self.db, actor, dict(p, **diff))
        self.assertEqual(storage.integrity(self.db)["facts"], 2)
        self.assertIsNone(f.inbox(self.db, MAKER))

    def test_denied_source(self):
        self.api.add(OFFICE, "A", "Итог по макету v2 (pilot.lamp@3). Готово.")
        with self.db:
            self.db.execute("UPDATE threads SET role='reports' WHERE alias=?", (OFFICE,))
        with self.assertRaisesRegex(ValueError, "привязки"):
            f.scan(self.db, self.api, self.root)
        self.assertEqual(self.api.opened, ["turn-1-1"])

    def test_collision(self):
        p = self.api.send(self.db, "decision", "синее стекло")
        f.put(self.root, STUDIO, p)
        self.card()
        f.put(self.root, STUDIO, dict(p, value="иное стекло"))
        self.assertIn("Конфликт квитанции", self.card()["result"])
        self.assertIn("синее стекло", f.inbox(self.db, MAKER)["title"])

    def test_missing_source(self):
        p = self.api.send(self.db, "decision", "синее стекло")
        f.put(self.root, STUDIO, p)
        self.api.missing.add(STUDIO)
        self.assertEqual(self.card()["state"], "check")
        self.assertIsNone(f.inbox(self.db, MAKER))
        self.api.missing.clear()
        self.assertEqual(self.card()["state"], "ready")
        self.assertEqual(len(self.api.opened), 2)

    def test_unavailable_page(self):
        p = self.api.send(self.db, "decision", "синее стекло")
        self.api.cut = p["turn"]
        f.put(self.root, STUDIO, p)
        self.assertIn("Страница недоступна", self.card()["result"])
        self.assertEqual(f.current(self.db)["stage"], "waiting")
        self.api.cut = None
        self.assertEqual(self.card()["state"], "ready")
        self.assertEqual(storage.progress(self.db)["gaps"], 0)

    def test_gap_cannot_cover_later_turn(self):
        self.api.add(STUDIO, "U", "Уточним это позже.")
        p = self.api.send(self.db, "decision", "синее стекло")
        f.put(self.root, STUDIO, p)
        self.assertIn("Пробел", self.card()["result"])
        self.assertIsNone(f.inbox(self.db, MAKER))
        self.assertEqual(storage.progress(self.db)["reviewed"], 1)

    def test_recover_one_report(self):
        self.to("received")
        self.api.add(MAKER, "A", "Итог по макету v2 (pilot.lamp@3). Стекло готово, крепление не проверено.")
        self.assertEqual(self.card()["state"], "review")
        self.assertIn("не проверено", f.inbox(self.db, OFFICE)["title"])
        self.assertIsNone(f.inbox(self.db, MAKER))
        self.card()
        self.assertEqual(storage.integrity(self.db)["changes"], 4)
        self.assertEqual(self.api.opened, ["turn-1-1", "turn-1-2", "turn-2-1", "turn-2-2"])

    def test_unstructured_turn_and_summary(self):
        self.to("received")
        self.api.add(MAKER, "A", "Кажется, всё готово.")
        self.api.add(OFFICE, "A", (self.root / monitor.CURRENT / monitor.SUMMARY).read_text(encoding="utf-8"))
        self.assertEqual(self.card()["state"], "check")
        self.assertIsNone(f.inbox(self.db, OFFICE))
        self.assertEqual(f.current(self.db)["stage"], "received")
        calls = len(self.api.opened)
        self.assertIn("2.2, 3.1", self.card()["result"])
        self.assertEqual(len(self.api.opened), calls)

    def test_submitted_report_other_ticket(self):
        self.to("received")
        p = self.api.send(self.db, "result", demo.VALUES["result"])
        f.put(self.root, MAKER, dict(p, ticket="1"*64))
        self.assertIn("не удалось", self.card()["result"])
        self.assertIsNone(self.db.execute(
            "SELECT 1 FROM observations WHERE what='pilot.reconstructed'").fetchone())
        self.assertEqual(f.current(self.db)["ticket"], "1"*64)

    def test_conflicting_report_is_not_a_gap(self):
        self.to("received")
        p = self.api.send(self.db, "result", demo.VALUES["result"])
        f.put(self.root, MAKER, dict(p, value="Всё принято."))
        self.assertIn("Не совпала роль или реплика", self.card()["result"])
        self.assertEqual(f.current(self.db)["stage"], "received")
        self.assertIsNone(f.inbox(self.db, OFFICE))

    def test_owner_temporarily_unavailable(self):
        self.to("decision")
        self.api.missing.add(MAKER)
        self.assertTrue(self.card()["unverified"])
        self.assertEqual(self.card()["state"], "check")
        self.api.missing.clear()
        self.assertIn("Нет подтверждения", self.card()["result"])
        self.assertEqual(len(self.api.opened), 2)

    def test_default_brief_still_uses_only_titles(self):
        card = self.to("shown")
        default = monitor.summary([card], monitor.as_msk(self.api.start))
        self.assertNotIn(card["next"], default)
        self.assertIn("не удалось", card["result"])
        self.assertEqual(default.count(card["title"]), 1)

    def test_answer_before_show(self):
        self.to("returned")
        p = self.api.send(self.db, "partial", demo.VALUES["partial"])
        f.put(self.root, OFFICE, p)
        self.assertIn("Не та редакция", self.card()["result"])
        self.assertNotIn("accepted", f.current(self.db))

    def test_different_version(self):
        self.to("shown")
        p = self.api.send(self.db, "partial", demo.VALUES["partial"], version="v1")
        f.put(self.root, OFFICE, p)
        self.assertIn("Не та версия", self.card()["result"])
        self.assertIsNone(f.inbox(self.db, MAKER))

    def test_partial_acceptance_and_evidence(self):
        card = self.to("partial")
        self.assertIn("Нет подтверждения", card["result"])
        msg = f.inbox(self.db, MAKER)
        self.assertEqual(msg["status"], "частично")
        self.assertEqual(msg["sources"][0]["role"], "U")
        self.assertEqual(msg["sources"][0]["thread"], IDS[OFFICE])
        self.assertEqual(msg["owner"], MAKER)
        self.assertEqual(msg["extra"]["left"], "крепление")
        self.assertEqual(msg["extra"]["accepted"], "стекло")
        report = f.lookup.detail(self.db, msg["extra"]["report"])
        self.assertEqual(report["sources"][0]["thread"], IDS[MAKER])
        self.assertIn("не удалось", report["title"])
        self.assertEqual(demo.verify_replay(self.db), 7)

    def test_reordered_delivery(self):
        p = self.api.send(self.db, "decision", "синее стекло")
        turn, item = self.api.add(MAKER, "A", "Получил решение по макету v2 (pilot.lamp@2).")
        f.put(self.root, MAKER, f.packet(MAKER, turn, item, "received", WORK+"@2", "v2"))
        self.assertEqual(self.card()["state"], "check")
        self.assertEqual(f.current(self.db)["id"], WORK)
        f.put(self.root, STUDIO, p)
        self.assertEqual(self.card()["state"], "ready")
        self.assertEqual(f.current(self.db)["stage"], "received")
        self.assertEqual(len(self.api.opened), 3)

    def test_failure_between_files(self):
        self.card()
        p = self.api.send(self.db, "decision", "синее стекло")
        f.put(self.root, STUDIO, p)
        write = monitor.atomic

        def fail_summary(path, body):
            if path.name == monitor.SUMMARY:
                raise OSError("обрыв сводки")
            write(path, body)

        with patch.object(monitor, "atomic", side_effect=fail_summary), self.assertRaises(OSError):
            self.card()
        with self.assertRaisesRegex(ValueError, "Разошлись"):
            f.read_view(self.db, self.root)
        self.assertIn("синее стекло", self.card()["result"])
        self.assertEqual(storage.integrity(self.db)["changes"], 2)
        self.assertEqual(len(self.api.opened), 2)

    def test_memory_failure_does_not_consume(self):
        p = self.api.send(self.db, "decision", "синее стекло")
        f.put(self.root, STUDIO, p)
        with patch.object(journal, "relate", side_effect=ValueError("отказ связи")):
            self.assertIn("отказ связи", self.card()["result"])
        self.assertEqual(storage.integrity(self.db)["changes"], 1)
        self.assertEqual(storage.progress(self.db)["reviewed"], 1)
        self.assertIsNone(f.inbox(self.db, MAKER))
        self.assertEqual(self.card()["state"], "ready")
        self.assertEqual(storage.progress(self.db)["reviewed"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
