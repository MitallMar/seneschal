"""Переезд Управляющего, граница суток и сбои на двух отдельных учебных хранилищах."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date
import json
import multiprocessing
from pathlib import Path
import sys
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_demo as demo
from daily_demo import daily, threads, database, FIRST, SECOND, THIRD, MORNING, DAY

DATE = date(2026, 12, 30)
TODAY = DATE.isoformat()
Q = ("question.a", "decision", "Кто проверит макет?")
R = ("result.a", "result", "Готова примерка.")
SOURCE = (MORNING-30, [R, Q])


def interrupt(phase):
    def stop(point, _):
        if point == phase:
            raise ConnectionError("Оборвано")
    return stop


def sender(a, b, start, results):
    with closing(database(a)) as db, closing(database(b)) as chat:
        start.wait(timeout=10)
        outcome = daily.tick(db, chat, MORNING, SOURCE)
        if results is not None:
            results.put(outcome)
        return outcome


class Desk(unittest.TestCase):
    def setUp(self):
        self.db = database()
        self.chat = database()
        self.addCleanup(self.chat.close)
        self.addCleanup(self.db.close)
        daily.install(self.db, DATE)
        threads.install(self.chat)

    def send(self, at=MORNING, source=SOURCE, hook=None):
        return daily.tick(self.db, self.chat, at, source, hook)

    def move(self, old=FIRST, new=SECOND):
        key = threads.transfer(self.chat, old, new, threads.office(self.chat)["epoch"])
        threads.accept(self.chat, new, key)

    def messages(self):
        return [r[0] for r in self.chat.execute(
            "SELECT target FROM messages WHERE kind='daily' AND author='manager' ORDER BY id")]

    def test_timezone_boundary_and_same_day_update(self):
        self.assertEqual(self.send(MORNING-1), "not_due")
        self.assertIsNone(daily.find(self.db, TODAY))
        self.assertEqual(self.send(), "confirmed")
        self.assertEqual(self.send(MORNING+600, (MORNING+120, [R])), "already_sent")
        self.assertEqual(self.messages(), [FIRST])
        self.assertEqual(daily.item_by_number(self.db, TODAY, 1), Q[0])

    def test_before_and_after_at_next_morning(self):
        self.send()
        self.move()
        self.assertEqual(self.send(MORNING+DAY-1), "not_due")
        self.assertEqual(self.send(MORNING+DAY), "confirmed")
        self.assertEqual(self.messages(), [FIRST, SECOND])
        later = daily.previous_brief(self.db, self.chat, SECOND)
        self.assertNotIn(R[2], later["body"])
        self.assertIn(Q[2], later["body"])

    def test_suspended_before_acceptance(self):
        token = threads.transfer(self.chat, FIRST, SECOND, 1)
        self.assertEqual(self.send(), "handoff")
        self.assertEqual(daily.find(self.db, TODAY)["phase"], "ready")
        with self.assertRaisesRegex(ValueError, "подтверждения"):
            threads.accept(self.chat, THIRD, token)
        with self.assertRaisesRegex(ValueError, "подтверждения"):
            threads.accept(self.chat, SECOND, "old")
        self.assertEqual(self.messages(), [])
        threads.accept(self.chat, SECOND, token)
        self.assertEqual(self.send(), "confirmed")
        self.assertEqual(self.messages(), [SECOND])

    def test_persistent_conditions(self):
        token = threads.transfer(self.chat, FIRST, SECOND, 1)
        threads.accept(self.chat, SECOND, token, persistent=True)
        for mode, command in [(False, False), (True, False), (False, True)]:
            with self.assertRaisesRegex(ValueError, "режим"):
                threads.started(self.chat, SECOND, 2, persistent=mode, command=command)
            self.assertEqual(self.send(), "wait_start")
        threads.started(self.chat, SECOND, 2, persistent=True, command=True)
        self.assertEqual(self.send(), "confirmed")
        self.assertEqual(self.messages(), [SECOND])

    def test_switch_during_claim_and_return_to_same_address(self):
        def switch(phase, _):
            if phase == "claimed":
                self.move()
                self.move(SECOND, FIRST)
        self.assertEqual(self.send(hook=switch), "refused")
        self.assertFalse(self.messages())
        self.assertEqual(self.send(), "confirmed")
        self.assertEqual(daily.find(self.db, TODAY)["epoch"], 3)
        self.assertEqual(self.messages(), [FIRST])

    def test_change_after_claim_delivers_only_to_new_thread(self):
        def switch(phase, _):
            if phase == "claimed":
                self.move()
        self.assertEqual(self.send(hook=switch), "refused")
        self.assertEqual(self.send(), "confirmed")
        self.assertEqual(self.messages(), [SECOND])

    def test_change_after_publication_never_reposts(self):
        self.send()
        self.move()
        self.move(SECOND, THIRD)
        for _ in range(3):
            self.assertEqual(self.send(), "already_sent")
        self.assertEqual(self.messages(), [FIRST])
        self.assertEqual(daily.previous_brief(self.db, self.chat, THIRD)["target"], FIRST)
        with self.assertRaisesRegex(ValueError, "получателя"):
            daily.previous_brief(self.db, self.chat, SECOND)

    def test_no_assumption_on_missing_confirmation(self):
        with self.assertRaises(ConnectionError):
            self.send(hook=interrupt("claimed"))
        item = dict(daily.find(self.db, TODAY))
        self.move()
        self.assertEqual(self.send(MORNING+30), "uncertain")
        self.assertEqual(self.send(MORNING+DAY), "uncertain")
        self.assertEqual(self.messages(), [])
        threads.cancel_attempt(self.chat, item["token"], "terminal_failure")
        self.assertEqual(self.send(MORNING+DAY), "confirmed")
        threads.post(self.chat, item, MORNING+DAY)
        self.assertEqual(self.messages(), [SECOND])
        self.assertEqual(daily.find(self.db, TODAY)["phase"], "retired")

    def test_late_acceptance_while_waiting(self):
        with self.assertRaises(ConnectionError):
            self.send(hook=interrupt("claimed"))
        item = dict(daily.find(self.db, TODAY))
        self.assertEqual(self.send(MORNING+300), "uncertain")
        threads.post(self.chat, item, MORNING+360)
        self.move()
        self.assertEqual(self.send(MORNING+420), "already_sent")
        self.assertEqual(self.messages(), [FIRST])

    def test_lost_receipt_then_inaccessible_history(self):
        with self.assertRaises(ConnectionError):
            self.send(hook=interrupt("posted"))
        self.move()
        with self.chat:
            self.chat.execute("UPDATE visibility SET complete=0")
        self.assertEqual(self.send(), "history_unavailable")
        self.assertEqual(daily.find(self.db, TODAY)["phase"], "pending")
        with self.chat:
            self.chat.execute("UPDATE visibility SET complete=1")
        self.assertEqual(self.send(), "already_sent")
        self.assertEqual(self.messages(), [FIRST])

    def test_clock_rollback(self):
        self.send(MORNING+DAY)
        self.assertEqual(self.send(), "clock_reversed")
        self.assertEqual(self.messages(), [FIRST])

    def test_only_plain_final_message_counts_after_transfer(self):
        with self.assertRaises(ConnectionError):
            self.send(hook=interrupt("claimed"))
        raw = daily.find(self.db, TODAY)["body"]
        threads.untagged(self.chat, FIRST, MORNING+1, raw, final=False)
        self.move()
        self.assertEqual(self.send(MORNING+2), "uncertain")
        self.assertFalse(threads.instructions(self.chat))
        threads.untagged(self.chat, FIRST, MORNING+3, raw, final=True)
        self.assertEqual(self.send(MORNING+4), "already_sent")
        row = daily.previous_brief(self.db, self.chat, SECOND)
        self.assertEqual((row["target"],row["message"]), (FIRST,2))
        self.assertFalse(self.messages())

    def test_no_matching_by_title_alone(self):
        for target, shift, suffix in [(FIRST, 1, " Иное содержание"), (SECOND, 1, ""), (FIRST,-1,"")]:
            with self.subTest(target=target, shift=shift, suffix=suffix):
                with closing(database()) as chat, closing(database()) as db:
                    threads.install(chat)
                    daily.install(db, DATE)
                    with self.assertRaises(ConnectionError):
                        daily.tick(db, chat, MORNING, SOURCE, interrupt("claimed"))
                    body = daily.find(db, TODAY)["body"]
                    threads.untagged(chat, target, MORNING+shift, body+suffix, final=True)
                    self.assertEqual(daily.tick(db, chat, MORNING+5, SOURCE), "conflict")
                    self.assertEqual(chat.execute("SELECT count(*) FROM messages").fetchone()[0], 1)

    def test_same_visible_text_with_other_keys_after_rollback(self):
        self.send()
        with closing(database()) as restored:
            daily.install(restored, DATE)
            changed = SOURCE[0], [R, ("other", Q[1], Q[2])]
            self.assertEqual(daily.tick(restored, self.chat, MORNING+5, changed), "conflict")
            self.assertEqual(self.messages(), [FIRST])

    def test_overdue_before_eight_and_merged(self):
        self.send()
        self.move()
        self.assertEqual(self.send(MORNING+4*DAY-1, (MORNING+3*DAY, [R])), "confirmed")
        self.assertEqual(self.send(MORNING+4*DAY), "already_sent")
        self.assertEqual(self.messages(), [FIRST, SECOND])
        self.assertEqual([x[0] for x in self.db.execute("SELECT day FROM editions ORDER BY day")],
                         [TODAY, "2027-01-03"])

    def test_missing_busy_or_untrusted_target(self):
        for state in ("busy", "archived", "unknown", "offline"):
            with self.chat:
                self.chat.execute("UPDATE channels SET access=? WHERE id=?", (state, FIRST))
            self.assertEqual(self.send(), "unavailable")
        with self.chat:
            self.chat.execute("UPDATE channels SET access='available',project='outside' WHERE id=?", (FIRST,))
        self.assertEqual(self.send(), "unavailable")
        with self.chat:
            self.chat.execute("DELETE FROM office")
        self.assertEqual(self.send(), "unavailable")
        self.assertFalse(self.messages())

    def test_refresh_while_waiting(self):
        token = threads.transfer(self.chat, FIRST, SECOND, 1)
        self.send()
        self.send(MORNING+60, (MORNING+50, [R]))
        threads.accept(self.chat, SECOND, token)
        self.assertEqual(self.send(MORNING+120), "stale")
        self.assertEqual(self.send(MORNING+120, (MORNING+50, [R])), "confirmed")
        self.assertNotIn(Q[2], daily.find(self.db, TODAY)["body"])

    def test_no_return_to_old_snapshot_after_outage(self):
        self.send()
        self.move()
        self.assertEqual(self.send(MORNING+3*DAY, (MORNING-1000, [R])), "stale")
        self.assertEqual(self.messages(), [FIRST])
        self.assertEqual(self.send(MORNING+3*DAY, (MORNING+DAY, [Q])), "confirmed")
        self.assertEqual(self.messages(), [FIRST, SECOND])

    def test_latest_prepared_version_keeps_prior_confirmed_links(self):
        self.send()
        token = threads.transfer(self.chat, FIRST, SECOND, 1)
        self.assertEqual(self.send(MORNING+DAY), "handoff")
        threads.accept(self.chat, SECOND, token)
        self.assertEqual(self.send(MORNING+DAY+10, (MORNING+DAY, [("x", "ready", "Условие выполнено.")])),
                         "confirmed")
        self.assertEqual(daily.item_by_number(self.db, TODAY, 1), Q[0])
        self.assertEqual(daily.item_by_number(self.db, "2026-12-31", 1), "x")

    def test_transport_does_not_conceal_duplicates(self):
        with self.assertRaises(ConnectionError):
            self.send(hook=interrupt("posted"))
        item = dict(daily.find(self.db, TODAY))
        threads.post(self.chat, item, MORNING+5)
        self.assertEqual(self.send(MORNING+10), "conflict")
        self.assertEqual(self.messages(), [FIRST, FIRST])

    def test_corrupt_content_is_not_receipt(self):
        with self.assertRaises(ConnectionError):
            self.send(hook=interrupt("posted"))
        with self.chat:
            self.chat.execute("UPDATE messages SET body='совсем другой текст'")
        self.assertEqual(self.send(), "conflict")
        self.assertEqual(self.messages(), [FIRST])

    def test_no_feedback_loop_or_confirmation_by_author_quote(self):
        with self.assertRaises(ConnectionError):
            self.send(hook=interrupt("claimed"))
        item = dict(daily.find(self.db, TODAY))
        with self.chat:
            self.chat.execute("""INSERT INTO messages(target,issue,kind,author,body)
                VALUES(?,?,'quote','user',?)""", (FIRST, item["issue"], item["body"]))
        self.assertEqual(self.send(), "uncertain")
        threads.post(self.chat, item, MORNING+5)
        self.assertEqual(self.send(MORNING+10), "already_sent")
        self.assertFalse(threads.instructions(self.chat))
        with self.chat:
            self.chat.execute("""INSERT INTO messages(target,kind,author,body)
                VALUES(?,'instruction','user','Покажи первый пункт')""", (FIRST,))
        self.assertEqual(len(threads.instructions(self.chat)), 1)

    def test_numbered_reference_survives_change_of_order(self):
        self.send()
        self.move()
        self.send(MORNING+DAY, (MORNING+DAY, [("new", "decision", "Новый вопрос?"), Q]))
        self.assertEqual(daily.item_by_number(self.db, TODAY, 1), Q[0])
        self.assertEqual(daily.item_by_number(self.db, "2026-12-31", 1), "new")
        with self.assertRaisesRegex(ValueError, "номер"):
            daily.item_by_number(self.db, TODAY, 0)

    def test_size_order_and_duplicate(self):
        for size in (5, 65, 280):
            entries = [(str(i), "result", "а"*size) for i in range(20)] + [Q,Q]
            body, keys = daily.compose(DATE, MORNING, entries)
            ids = json.loads(keys)
            self.assertEqual(ids[0], Q[0])
            self.assertEqual(body.count(Q[2]), 1)
            self.assertLessEqual(len(body), 1000)
            self.assertLessEqual(len(ids), 10)
            self.assertIn("Ещё пунктов", body)
            if size == 5:
                self.assertEqual(len(ids), 10)
        with self.assertRaisesRegex(ValueError, "версии"):
            daily.compose(DATE, MORNING, [Q, (Q[0], "result", "Иной текст")])

    def race(self, separate):
        root = demo.example.stand.fresh("daily-race")
        a, b = root / "desk.sqlite", root / "history.sqlite"
        with closing(database(a, create=True)) as db, closing(database(b, create=True)) as chat:
            daily.install(db, DATE)
            threads.install(chat)
        if separate:
            ctx = multiprocessing.get_context("spawn")
            start, results = ctx.Barrier(2), ctx.Queue()
            children = [ctx.Process(target=sender, args=(a, b, start, results)) for _ in range(2)]
            for child in children:
                child.start()
            for child in children:
                child.join(timeout=20)
                self.assertEqual(child.exitcode, 0)
            outcomes = [results.get(timeout=5) for _ in children]
            results.close()
        else:
            start = threading.Barrier(2)
            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(lambda _: sender(a, b, start, None), range(2)))
        self.assertTrue(set(outcomes) <= {"confirmed", "uncertain", "already_sent"})
        with closing(database(a)) as db, closing(database(b)) as chat:
            self.assertEqual(chat.execute("SELECT count(*) FROM messages").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM events WHERE event='claimed'").fetchone()[0], 1)
            self.assertEqual(daily.find(db, TODAY)["phase"], "confirmed")

    def test_competing_processes(self):
        self.race(True)

    def test_competing_threads(self):
        self.race(False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
