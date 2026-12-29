"""Граница 72 часов, объём выборки, отказ и повтор. Без рабочего Codex."""
from pathlib import Path
import json
import sqlite3
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idle_demo as example
from idle_demo import Conversation, END, NOW, idle, stand, STUDIO
from stand import storage


class Idle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = stand.fresh("checks-idle")
        print(cls.folder, flush=True)

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript((storage.HERE / "schema.sql").read_text(encoding="utf-8"))
        self.api = Conversation()
        stand.prepare(self.db, self.api)
        self.root = self.folder / self._testMethodName
        for name in stand.NAMES.values():
            (self.root / name).mkdir(parents=True)
        example.questions.start(self.db, self.api, self.root)
        self.api.opened.clear()
        self.report = json.loads(Path(__file__).with_name("idle-example.json").read_text(encoding="utf-8"))

    def prepare(self, now=NOW):
        # Контроль первого способа использует исходный ответ на четыре хода.
        return idle.prepare(self.db, self.api, self.root, now, screen=False)

    def inspect(self, now=NOW):
        return idle.inspect(self.db, self.api, now)

    def record(self, now=NOW):
        return idle.record(self.db, self.api, self.root, now, self.report)

    def test_idle_without_new_turns(self):
        self.assertEqual(self.inspect()["state"], "covered")
        self.assertIsNone(self.prepare())
        self.assertEqual(self.api.opened, [])

    def test_one_second_before_and_at(self):
        self.api.append_scene()
        self.assertIsNone(self.prepare(NOW-1))
        self.assertEqual(self.api.opened, [])
        self.assertEqual(self.inspect()["due"], NOW)
        ticket = self.prepare()
        self.assertEqual(ticket, self.report["ticket"])
        self.assertEqual(self.api.opened, ["turn-1-12", "turn-1-11", "turn-1-10", "turn-1-5"])
        self.assertEqual(self.prepare(NOW+1), ticket)
        self.assertEqual(len(self.api.opened), 4)

    def test_metadata_cannot_postpone(self):
        self.api.append_scene()
        call = self.api.call

        def rename(method, params):
            result = call(method, params)
            if method == "thread/list" and result["data"]:
                result["data"][0].update(name="Новое название", updatedAt=NOW-30)
            return result

        with patch.object(self.api, "call", side_effect=rename):
            self.assertEqual(self.inspect()["state"], "due")
            self.assertEqual(self.prepare(), self.report["ticket"])
            self.record()
            self.assertIsNone(self.prepare(NOW+100))
            self.assertEqual(len(self.api.opened), 4)

    def test_activity_resets_deadline(self):
        self.api.append_scene()
        self.assertEqual(self.inspect(NOW-1)["state"], "waiting")
        self.api.pair("Ещё один вопрос.", "Уточним.", NOW)
        self.assertIsNone(self.prepare(NOW+idle.DELAY-1))
        self.assertEqual(self.api.opened, [])
        self.assertIsNotNone(self.prepare(NOW+idle.DELAY))

    def test_new_only_after_review(self):
        self.api.append_scene()
        self.prepare(NOW+24*3600)
        self.record(NOW+24*3600)
        self.assertIsNone(self.prepare(END+168*3600))
        later = END+169*3600
        new = self.api.pair("Макет в пути.", "Записано.", later)
        self.api.opened.clear()
        self.assertIsNone(self.prepare(later+1))
        packet = idle.get_packet(self.root, self.prepare(later+idle.DELAY))
        self.assertEqual(self.api.opened, [new])
        self.assertEqual(packet["outside"], [3, 4, 6, 7, 8, 9])

    def test_unknown_time_and_active(self):
        self.api.append_scene()
        call = self.api.call
        status = "inProgress"

        def incomplete(method, params):
            page = call(method, params)
            if method == "thread/turns/list":
                page["data"][-1].update(status=status, completedAt=None)
            return page

        with patch.object(self.api, "call", side_effect=incomplete):
            self.assertEqual(self.inspect()["state"], "busy")
            status = "completed"
            self.assertEqual(self.inspect()["state"], "unknown_time")
            self.assertIsNone(self.prepare())
        self.assertEqual(self.api.opened, [])

    def test_no_read_on_future_clock_or_missing_source(self):
        self.api.append_scene()
        self.assertEqual(self.inspect(END-1)["state"], "unknown_time")
        self.api.missing.add(STUDIO)
        self.assertIsNone(self.prepare())
        self.assertEqual(self.api.opened, [])
        self.api.missing.clear()
        self.assertEqual(self.prepare(), self.report["ticket"])

    def test_report_only_source(self):
        self.api.append_scene()
        with self.db:
            self.db.execute("UPDATE threads SET role='reports' WHERE alias=?", (STUDIO,))
        with self.assertRaisesRegex(ValueError, "привязки"):
            self.prepare()
        self.assertFalse(self.api.opened)

    def test_long_turn_not_counted_as_reviewed(self):
        self.api.pair("Большой текст " * 120, "Понял.", END)
        ticket = self.prepare()
        packet = idle.get_packet(self.root, ticket)
        self.assertEqual(packet["partial"], [3])
        self.assertEqual(packet["chars"], 6)
        self.report.update(ticket=ticket, context=["1.3.2"], findings=[])
        done = self.record()
        self.assertEqual(done["reviewed"], [])
        self.assertEqual(done["left"], [3])
        self.assertEqual(storage.progress(self.db, STUDIO)["продолжить"], 3)

    def test_lost_page_not_complete(self):
        self.api.append_scene()
        self.api.cut = "turn-1-12"
        with self.assertRaises(OSError):
            self.prepare()
        self.assertIsNone(idle.last(self.db, "draft"))
        self.assertIsNone(idle.last(self.db, "done"))
        self.assertEqual(storage.progress(self.db)["gaps"], 1)
        self.api.cut = None
        self.assertEqual(self.prepare(), self.report["ticket"])
        self.assertEqual(storage.progress(self.db)["gaps"], 0)

    def test_changes_during_read(self):
        self.api.append_scene()
        call = self.api.call

        def add(method, params):
            result = call(method, params)
            if method == "thread/items/list" and params["turnId"] == "turn-1-10":
                self.api.pair("Пока остановимся.", "Хорошо.", NOW)
            return result

        with patch.object(self.api, "call", side_effect=add), self.assertRaisesRegex(ValueError, "активность"):
            self.prepare()
        self.assertIsNone(idle.last(self.db, "draft"))
        self.assertEqual(self.inspect()["state"], "waiting")

    def test_stale_review_refused(self):
        self.api.append_scene()
        self.prepare()
        self.api.pair("Теперь другой вариант.", "Пока без изменений.", NOW)
        with self.assertRaisesRegex(ValueError, "изменился"):
            self.record()
        self.assertIsNone(idle.last(self.db, "done"))

    def test_decision_without_author(self):
        self.api.append_scene()
        self.prepare()
        self.report["findings"][0]["refs"] = ["1.10.2"]
        with self.assertRaisesRegex(ValueError, "роль"):
            self.record()

    def test_wrong_or_incomplete_coverage(self):
        self.api.append_scene()
        self.prepare()
        old = storage.integrity(self.db)
        self.report["findings"][0]["refs"].append("1.3.1")
        with self.assertRaisesRegex(ValueError, "вне выборки"):
            self.record()
        self.report["findings"].pop(0)
        with self.assertRaisesRegex(ValueError, "Не все"):
            self.record()
        self.assertEqual(storage.integrity(self.db), old)

    def test_receipt_failure_is_atomic(self):
        self.api.append_scene()
        self.prepare()
        old = storage.integrity(self.db)
        with patch.object(storage, "observe", side_effect=OSError("ошибка записи")), self.assertRaises(OSError):
            self.record()
        self.assertEqual(storage.integrity(self.db), old)
        self.assertEqual(len(self.record()["facts"]), 5)
        self.assertEqual(len(self.api.opened), 4)

    def test_duplicate_and_conflict(self):
        self.api.append_scene()
        self.prepare()
        done = self.record()
        self.assertEqual(done, self.record())
        self.report["next"] = "Закрыть всё."
        with self.assertRaisesRegex(ValueError, "Конфликт"):
            self.record()
        self.assertEqual(idle.last(self.db, "done"), done)

    def test_multiple_references_do_not_expand_scope(self):
        self.api.append_scene()
        self.api.pair("См. ход 3 и ход 4.", "Получено.", END+10)
        packet = idle.get_packet(self.root, self.prepare(NOW+10))
        self.assertEqual(packet["selected"], [11, 12, 13])
        self.assertEqual(len(self.api.opened), 3)

    def test_prior_open_question_retained(self):
        self.api.pair("Кто проверит раму?", "Ещё не решили.", END)
        stand.f.refresh(self.db, self.api, self.root)
        self.api.opened.clear()
        self.assertEqual(self.inspect()["state"], "needs_check")
        self.assertIsNone(self.prepare())
        self.assertFalse(self.api.opened)
        self.assertIn("Кто проверит раму?", idle.points.summary(self.db)[0])

    def test_extra_pair_does_not_imply_open_question(self):
        self.api.append_scene()
        ticket = idle.prepare(self.db, self.api, self.root, NOW)
        p = idle.get_packet(self.root, ticket)
        self.assertEqual(p["direct_questions"], ["1.3.1", "1.6.1", "1.11.1"])
        self.assertEqual(len(self.api.opened), 10)
        self.report = example.example_review()
        done = self.record()
        self.assertEqual(done["left"], [4, 7, 8, 9])
        self.assertEqual(self.inspect()["state"], "sampled")
        questions = {r[0] for r in self.db.execute(
            "SELECT title FROM current_facts WHERE kind='вопрос' AND status='открыто'")}
        self.assertEqual(questions, {"Кто сошьёт чехол для запасной линзы?", "Кто проверит макет после перевозки?"})
        self.assertIsNone(self.prepare(NOW+1))
        self.assertEqual(len(self.api.opened), 10)

    def test_small_selection_cannot_attest_extra_question(self):
        self.api.append_scene()
        self.prepare()
        self.report = example.example_review(screen=True)
        with self.assertRaisesRegex(ValueError, "Нет такой выборки"):
            self.record()

    def test_maximum_local_reads_and_extra_turns(self):
        for i in range(110):
            self.api.pair(f"Кто проверит узел {i}?", "Не назначали.", END+i)
        ticket = idle.prepare(self.db, self.api, self.root, NOW+110, screen=True)
        p = idle.get_packet(self.root, ticket)
        self.assertEqual(len(self.api.opened), 100)
        self.assertEqual(len(p["selected"]), 5)
        self.assertEqual(p["selected"], [108, 109, 110, 111, 112])
        self.assertEqual(len(p["outside"]), 105)

    def test_only_one_skips_no_other_turn_permanently(self):
        self.api.append_scene()
        self.inspect()
        for invalid in [True, -1, 0, "4"]:
            with self.assertRaises(ValueError):
                idle.history.collect(self.db, self.api, STUDIO, only=invalid)
        self.assertEqual(idle.history.collect(self.db, self.api, STUDIO, only=999), ([], None))
        batch, receipt = idle.history.collect(self.db, self.api, STUDIO, only=9)
        self.assertEqual([x[1] for x in batch], [9])
        with self.db:
            idle.history.acknowledge(self.db, receipt)
        rest, _ = idle.history.collect(self.db, self.api, STUDIO, maximum=20)
        self.assertEqual([x[1] for x in rest], [3, 4, 5, 6, 7, 8, 10, 11, 12])

    def test_total_excerpt_limit(self):
        for i in range(5):
            self.api.pair("Кто " + "а"*640 + "?", "б"*650, END+i)
        p = idle.get_packet(self.root, idle.prepare(self.db, self.api, self.root, NOW+5, screen=True))
        self.assertLessEqual(p["chars"], 4000)
        self.assertEqual(len(p["messages"]), 6)
        self.assertEqual(p["outside"], [3, 4])

    def test_two_directory_checks_for_whole_batch(self):
        self.api.append_scene()
        with patch.object(self.api, "call", wraps=self.api.call) as calls:
            idle.prepare(self.db, self.api, self.root, NOW, screen=True)
            listings = [a.args[1]["archived"] for a in calls.call_args_list if a.args[0] == "thread/list"]
        self.assertEqual(listings, [False, True, False, True])

    def test_old_summary_after_activity(self):
        self.api.append_scene()
        self.prepare()
        self.record()
        self.api.pair("Коробка прибыла.", "Жду команды.", NOW)
        self.assertEqual(self.inspect()["state"], "waiting")
        with self.assertRaisesRegex(ValueError, "устарела"):
            idle.publish(self.db, self.root)
        self.assertIsNone(stand.f.inbox(self.db, stand.MAKER))


if __name__ == "__main__":
    unittest.main(verbosity=2)
