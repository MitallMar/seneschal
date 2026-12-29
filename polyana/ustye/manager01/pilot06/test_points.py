"""Проверки покрытия реплик и независимости вопроса от передачи."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import demo
import questions as q
from stand import f, storage, STUDIO
from test_pilot import PilotBase


class Points(PilotBase):
    def setUp(self):
        super().setUp()
        self.to("received")

    def send(self, body=q.TEXT, sent=q.SENT):
        self.turn, self.item, self.sent = q.reports(self.db, self.api, self.root, body, sent)

    def report(self, text=q.QUESTION, *, version="v2", base="pilot.lamp@3"):
        f.put(self.root, STUDIO, f.packet(STUDIO, self.turn, self.item, "question", base, version, text))

    def open(self):
        return dict(self.db.execute("SELECT id,title FROM current_facts WHERE kind='вопрос' AND status='открыто'"))

    def test_omitted_at_start(self):
        self.send("Сколько весит рама? Раму делаем медной. Крышу делаем синей.", q.SENT[::-1])
        self.assertIn("2 из 3", self.card()["result"])
        self.assertEqual(self.open(), {"pilot.q.1.3.1.1": "Сколько весит рама?"})

    def test_omitted_at_end(self):
        self.send("Раму делаем медной.\nКрышу делаем синей.\nНужен ли запасной крюк?")
        self.assertIn("Нужен ли запасной крюк?", self.card()["result"])
        self.assertEqual(list(self.open()), ["pilot.q.1.3.1.3"])

    def test_no_question(self):
        self.send(" ".join(q.SENT))
        self.assertEqual(self.card()["state"], "ready")
        self.assertFalse(self.open())
        self.assertIsNone(storage.progress(self.db, STUDIO)["продолжить"])

    def test_question_already_reported(self):
        self.send()
        self.report()
        card = self.card()
        self.assertNotIn("Пропущен", card["result"])
        self.assertIn("Ожидает ответа", card["result"])
        self.assertEqual(len(self.open()), 1)
        self.assertIsNone(storage.progress(self.db, STUDIO)["продолжить"])

    def test_two_questions_only_one_answered(self):
        second = "Кто проверит раму?"
        self.send(q.TEXT + " " + second)
        self.assertIn("2 из 4", self.card()["result"])
        self.report()
        self.assertIn("3 из 4", self.card()["result"])
        q.reply(self.db, self.api, self.root, "pilot.q.1.3.1.2")
        card = self.card()
        self.assertNotIn(q.QUESTION, card["result"])
        self.assertIn(second, card["result"])
        self.assertEqual(self.open(), {"pilot.q.1.3.1.4": second})
        self.assertEqual(storage.progress(self.db, STUDIO)["продолжить"], 3)
        self.report(second)
        self.assertIn("Ожидает ответа", self.card()["result"])
        self.assertIsNone(storage.progress(self.db, STUDIO)["продолжить"])
        demo.verify_replay(self.db)

    def test_three_turns_same_topic(self):
        self.send(q.SENT[0], q.SENT[:1])
        self.send(q.QUESTION, ())
        gap = (self.turn, self.item)
        self.send(q.SENT[1], q.SENT[1:])
        self.assertIn("2 из 3", self.card()["result"])
        self.assertEqual(storage.progress(self.db, STUDIO)["продолжить"], 4)
        self.assertEqual([r[0] for r in self.db.execute(
            "SELECT n FROM reviews WHERE t=1 ORDER BY n")], [1, 2, 3, 5])
        self.turn, self.item = gap
        self.report()
        self.assertIn("Ожидает ответа", self.card()["result"])
        self.assertIsNone(storage.progress(self.db, STUDIO)["продолжить"])
        self.assertEqual(len(set(self.api.opened)), len(self.api.opened))

    def test_question_in_second_item_from_assistant(self):
        self.send(" ".join(q.SENT))
        call = self.api.call

        def with_question(method, params):
            result = call(method, params)
            if method == "thread/items/list" and params["turnId"] == self.turn:
                result["data"].append(dict(turnId=self.turn, item=dict(id="followup", type="agentMessage",
                                            phase="final_answer", text="Как проверить основание?")))
            return result

        with patch.object(self.api, "call", side_effect=with_question):
            self.assertIn("2 из 3", self.card()["result"])
        self.assertEqual(self.open(), {"pilot.q.1.3.2.1": "Как проверить основание?"})
        ref = f.lookup.detail(self.db, "pilot.q.1.3.2.1")["sources"][0]
        self.assertEqual((ref["item"], ref["role"]), ("followup", "A"))

    def test_wrong_version_and_false_coverage(self):
        self.send()
        self.report(version="v1")
        self.report(base="pilot.lamp@2")
        self.report("Кто проверит раму?")
        self.assertIn("2 из 3", self.card()["result"])
        self.assertEqual(storage.progress(self.db, STUDIO)["продолжить"], 3)

    def test_repeat_and_late_report(self):
        self.send()
        self.card()
        for p in self.sent:
            f.put(self.root, STUDIO, p)
        f.put(self.root, STUDIO, dict(self.sent[1], ticket="e"*64))
        self.assertIn("2 из 3", self.card()["result"])
        self.report()
        self.assertIn("Ожидает ответа", self.card()["result"])
        self.report()
        self.card()
        self.assertEqual(len(self.api.opened), 4)
        self.assertEqual(len(self.open()), 1)
        self.assertEqual(self.db.execute(
            "SELECT count(*) FROM facts WHERE subject LIKE 'pilot.d.%'").fetchone()[0], 2)

    def test_forged_answer(self):
        self.send()
        self.card()
        q.reply(self.db, self.api, self.root, next(iter(self.open())), role="A")
        self.assertIn("Ответ автора не подтверждён", self.card()["result"])
        self.assertEqual(len(self.open()), 1)

    def test_answer_to_wrong_question(self):
        self.send()
        self.report()
        self.card()
        q.reply(self.db, self.api, self.root, next(iter(self.open())), answer="Раму проверяет мастер.")
        self.assertIn("Нужен явный ответ", self.card()["result"])
        self.assertEqual(len(self.open()), 1)

    def test_answer_without_repeating_the_report(self):
        self.send()
        self.card()
        key, = self.open()
        q.reply(self.db, self.api, self.root, key)
        self.assertEqual(self.card()["state"], "ready")
        self.assertFalse(self.open())
        self.assertIsNone(storage.progress(self.db, STUDIO)["продолжить"])
        self.assertIsNone(self.db.execute("""SELECT 1 FROM observations WHERE what='pilot.receipt'
            AND json_extract(value,'$.fact')=?""", (key,)).fetchone())
        self.report()
        self.assertEqual(self.card()["state"], "ready")
        self.assertFalse(self.open())
        self.assertEqual(len(self.api.opened), 5)
        demo.verify_replay(self.db)

    def test_hesitation_cannot_close_question(self):
        self.send()
        self.card()
        q.reply(self.db, self.api, self.root, next(iter(self.open())), answer="Пока не знаю.")
        self.assertIn("Нужен явный ответ", self.card()["result"])
        self.assertEqual(len(self.open()), 1)

    def test_quote_and_indirect_question(self):
        self.send("Раму делаем медной. В тексте было «Кто проверит крепление?» "
                  "Крышу делаем синей. Осталось выяснить, когда показ.")
        card = self.card()
        self.assertEqual(card["state"], "check")
        self.assertIn("2 из 4", card["result"])
        self.assertNotIn("Пропущен вопрос", card["result"])
        self.assertFalse(self.open())

    def test_ambiguous_repeat_needs_location(self):
        self.send(q.TEXT + " " + q.QUESTION)
        self.report()
        self.assertIn("Не найден однозначный пункт", self.card()["result"])
        self.assertEqual(len(self.open()), 2)

    def test_sentences_inside_quotes_stay_unclassified(self):
        for quotes in ("«»", "„“", '""', "“”"):
            body = f"{quotes[0]}Пример. Кто проверит раму? Крышу делаем синей.{quotes[1]} Раму делаем медной."
            rows = list(f.points.split(body))
            self.assertEqual([kind for _, _, kind in rows], ["unknown"] * 3 + ["resolution"])
            for offset, text, _ in rows:
                self.assertEqual(body[offset:offset+len(text)], text)

    def test_single_quoted_question_before_decision(self):
        body = "В тексте было «Кто проверит крепление?» Крышу делаем синей."
        self.assertEqual([kind for _, _, kind in f.points.split(body)], ["unknown", "resolution"])

    def test_offsets_after_whitespace(self):
        body = "  Раму делаем медной.\r\n   Кто проверит раму?\n\tКрышу делаем синей."
        rows = list(f.points.split(body))
        self.assertEqual([kind for _, _, kind in rows], ["resolution", "question", "resolution"])
        for offset, text, _ in rows:
            self.assertEqual(body[offset:offset+len(text)], text)

    def test_incomplete_page(self):
        self.send()
        self.api.cut = self.turn
        self.assertIn("Страница недоступна", self.card()["result"])
        self.assertFalse(self.open())
        self.api.cut = None
        self.assertIn("2 из 3", self.card()["result"])
        self.assertEqual(len(self.open()), 1)

    def test_rollback_of_last_receipt(self):
        self.send()
        self.card()
        self.report()
        observe = storage.observe

        def fail(db, actor, kind, value):
            if kind == "pilot.receipt":
                raise OSError("обрыв")
            observe(db, actor, kind, value)

        with patch.object(storage, "observe", side_effect=fail), self.assertRaises(OSError):
            self.card()
        self.assertEqual(storage.progress(self.db, STUDIO)["продолжить"], 3)
        self.assertIn("2 из 3", f.points.summary(self.db)[0])
        self.assertIn("Ожидает ответа", self.card()["result"])
        self.assertEqual(len(self.api.opened), 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
