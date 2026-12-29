"""Проверки правил и очереди. Никаких внешних отправок."""
from contextlib import closing
from dataclasses import replace
from itertools import permutations, product
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from coordination import relay, study
from notices import authority as auth, example, inbox as q
from receiver import protocol as p

A, B, C = q.CHATS
M = q.MANAGER


def fresh():
    db = sqlite3.connect(":memory:", isolation_level=None)
    q.install(db)
    example.reviewed(db)
    return db


def request(**changes):
    return {"work": "gear", "topic": "wear", "version": 1, "source": "test-1",
            "action": "research", "goal": "Сопоставить результаты", "finding": "Два разных вывода",
            "basis": "Один комплект", "impact": "Повторная примерка",
            "consequence": "При расхождении повторить замер", **changes}


class Authority(unittest.TestCase):
    def test_explicit_matrix(self):
        for action in ("read_local", "compare", "log_observation", "draft_digest"):
            self.assertEqual(auth.decide(action), "routine")
        for action in ("research", "helper", "resume"):
            self.assertEqual(auth.decide(action), "ask_author")
        for action in ("game_design", "art_direction", "release", "raise_limits"):
            self.assertEqual(auth.decide(action), "author_only")
        for action in ("archive", "move_thread", "mark_cleanup", "delete_files", "send_to_thread",
                       "change_unread", "schedule", "windows_push"):
            self.assertEqual(auth.decide(action), "outside_manager")
        self.assertEqual(auth.decide("make_me_admin"), "deny")

    def test_pause_requires_all_factors(self):
        with closing(study.issued()) as db:
            order = example.changed_order(db)
            for flags in product((False, True), repeat=5):
                proven, costly, saved, recoverable, isolated = flags
                ev = auth.Pause(order["run"], "saved" if saved else None,
                                proven, costly, recoverable, isolated)
                verdict = auth.decide("pause", order=order, evidence=ev)
                self.assertEqual(verdict == "pause_at_checkpoint", all(flags))
                urgent = auth.urgent_preview(order, ev)
                self.assertEqual(bool(urgent), proven and costly and not all(flags))
                if urgent:
                    self.assertNotIn("shield", urgent)
                    self.assertNotIn(order["run"], urgent)
            self.assertEqual(auth.pause_policy(order, replace(ev, run="other")), "verify")
            self.assertEqual(auth.pause_policy(relay.view(db, "paint"),
                             replace(ev, run="paint-start-1")), "verify")
            self.assertEqual(auth.pause_policy({**order, "issues": {"source": "missing"}}, ev), "verify")
            self.assertEqual(auth.pause_policy({**order, "state": "returned"}, ev), "hold")

    def test_receiver_to_author(self):
        flow = example.exercise()
        self.assertEqual((flow["affected"], flow["other_hints"]), (2, 0))
        self.assertEqual(flow["hint"], "Управляющий · новых предложений — 1")
        for name in ("before", "after_hint", "discuss", "different_action"):
            self.assertEqual(flow[name], "ask_author")
        self.assertEqual(flow["after_answer"], "approved_scope")
        self.assertEqual(flow["manager_after_answer"], 0)
        limited = example.exercise(incomplete=True)
        self.assertEqual((limited["manager_before_answer"], limited["to_verify"]), (0, 1))
        self.assertEqual(limited["after_answer"], "verify")


class Inbox(unittest.TestCase):
    def setUp(self):
        self.db = fresh()
        self.addCleanup(self.db.close)
        self.r = request()
        self.key = q.consider(self.db, self.r, checked=True)

    def send(self):
        self.assertGreater(q.reserve(self.db, A, "a", author_turn=True), 0)
        line = q.render(self.db, A, "a")
        q.confirm(self.db, A, "a", "m")
        return line

    def test_four_questions_and_no_overlap(self):
        for k in q.QUESTIONS:
            candidate = request(topic="missing-"+k)
            del candidate[k]
            self.assertIsNone(q.consider(self.db, candidate, checked=True))
        for kw in ({"checked": False}, {"answered": True}, {"underway": True}):
            self.assertIsNone(q.consider(self.db, request(topic="other"), **{"checked": True, **kw}))
        self.assertEqual(q.digest(self.db, M)["new"], [self.key])
        for flag in ({"underway": True}, {"answered": True}):
            self.assertIsNone(q.consider(self.db, self.r, checked=True, **flag))
        self.assertEqual(q.permission(self.db, self.r), "hold")
        self.assertEqual(q.reserve(self.db, A, "recheck", author_turn=True), 0)

    def test_queue_read_and_background_do_not_claim(self):
        self.assertEqual(q.details(self.db, A, self.key)["state"], "pending")
        self.assertEqual(q.reserve(self.db, A, "background"), 0)
        self.assertEqual(q.digest(self.db, M)["new"], [self.key])
        with self.assertRaisesRegex(ValueError, "manager_only"):
            q.digest(self.db, A)
        with self.assertRaisesRegex(ValueError, "unknown_channel"):
            q.reserve(self.db, "unrelated", "turn", author_turn=True)
        self.send()
        self.assertEqual(q.digest(self.db, M)["remind"], [self.key])

    def test_turn_orders_and_interruptions(self):
        for order, finish in product(permutations(q.CHATS), ("reserved", "issued", "shown")):
            with closing(fresh()) as db:
                key = q.consider(db, self.r, checked=True)
                winners = [q.reserve(db, t, t, author_turn=True) for t in order]
                self.assertEqual(winners, [1, 0, 0])
                t = order[0]
                if finish != "reserved":
                    self.assertTrue(q.render(db, t, t))
                    self.assertIsNone(q.render(db, t, t))
                if finish == "shown":
                    q.confirm(db, t, t, "proof")
                self.assertEqual(q.reserve(db, order[1], "after", author_turn=True), 0)
                bucket = "remind" if finish == "shown" else "verify"
                self.assertEqual(q.digest(db, M)[bucket], [key])

    def test_answer_arrives_while_composing(self):
        q.reserve(self.db, A, "first", author_turn=True)
        example.response(self.db, self.key, "decline", "reply-b")
        self.assertIsNone(q.render(self.db, A, "first"))
        self.assertEqual(q.digest(self.db, M)["remind"], [])
        self.assertEqual(q.permission(self.db, self.r), "hold")

    def test_confirmation_is_separate(self):
        q.reserve(self.db, A, "first", author_turn=True)
        with self.assertRaisesRegex(ValueError, "not_issued"):
            q.confirm(self.db, A, "first", "m")
        with self.assertRaisesRegex(ValueError, "wrong_notice_owner"):
            q.render(self.db, B, "first")
        q.render(self.db, A, "first")
        q.confirm(self.db, A, "first", "m")
        n = self.db.total_changes
        q.confirm(self.db, A, "first", "m")
        self.assertEqual(n, self.db.total_changes)
        self.assertEqual(q.permission(self.db, self.r), "ask_author")

    def test_number_means_position_when_shown(self):
        other = q.consider(self.db, request(topic="grip"), checked=True)
        self.assertTrue(self.send().endswith("2"))
        with self.assertRaisesRegex(ValueError, "unclear_item"):
            q.item(self.db, "m", 2)
        q.shown_list(self.db, A, "options", [self.key, other])
        example.response(self.db, self.key, "decline", "reply-b")
        third = q.consider(self.db, request(topic="size"), checked=True)
        self.assertEqual(q.item(self.db, "options", 2), other)
        example.response(self.db, other, "defer", "reply-c", channel=C, condition="after-fit")
        self.assertEqual(q.digest(self.db, M)["new"], [third])
        self.assertEqual(q.digest(self.db, M)["deferred"][0]["id"], other)
        with self.assertRaisesRegex(ValueError, "list_collision"):
            q.shown_list(self.db, C, "options", [other, third])

    def test_deferred_waits_for_exact_condition(self):
        example.response(self.db, self.key, "defer", "later", condition="after-fit")
        self.assertEqual(q.permission(self.db, self.r), "hold")
        for cond, verified in (("after-paint", True), ("after-fit", False)):
            with self.assertRaisesRegex(ValueError, "wrong_condition"):
                q.due(self.db, self.key, cond, verified=verified)
        self.assertIsNone(q.consider(self.db, request(version=2, source="changed"),
                                     checked=True, material=True))
        q.due(self.db, self.key, "after-fit", verified=True)
        self.assertEqual(q.reserve(self.db, A, "new", author_turn=True), 0)
        self.assertEqual(q.digest(self.db, M)["remind"], [self.key])

    def test_no_repetition_after_decline(self):
        self.send()
        example.response(self.db, self.key, "decline", "no", reason="Уже решено")
        q.consider(self.db, self.r, checked=True)
        self.assertIsNone(q.consider(self.db, request(version=2), checked=True, material=True))
        new = request(version=2, source="new-test", finding="Есть новые измерения")
        self.assertIsNone(q.consider(self.db, new, checked=True))
        self.assertEqual(q.digest(self.db, M)["remind"], [])
        replacement = q.consider(self.db, new, checked=True, material=True)
        self.assertEqual(q.digest(self.db, M)["remind"], [replacement])
        self.assertFalse(q.reserve(self.db, B, "more", author_turn=True))
        with self.assertRaisesRegex(ValueError, "obsolete"):
            example.response(self.db, self.key, "approve", "too-late", previous="no")

    def test_exact_consent_and_no_implicit_expansion(self):
        for wrong in ({"verified": False}, {"role": "agent"}, {"channel": "foreign"},
                      {"action": "helper"}, {"choice": "maybe"}):
            proof = dict(channel=B, ref="author", role="author", action="research",
                         verified=True, choice="approve")
            with self.assertRaises(ValueError):
                q.answer(self.db, self.key, **{**proof, **wrong})
        example.response(self.db, self.key, "approve", "author")
        self.assertEqual(q.permission(self.db, self.r), "approved_scope")
        for delta in ({"action":"helper"}, {"action":"resume"}, {"work":"other"},
                      {"goal":"Сравнить весь бестиарий"}, {"version":2}):
            self.assertEqual(q.permission(self.db, request(**delta)), "ask_author")
        self.assertEqual(q.permission(self.db, request(action="send_to_thread")), "outside_manager")
        changed = request(version=2, source="test-2")
        q.consider(self.db, changed, checked=True, material=True)
        self.assertEqual(q.permission(self.db, self.r), "hold")
        self.assertEqual(q.permission(self.db, changed), "ask_author")

    def test_reply_id_and_reversal(self):
        example.response(self.db, self.key, "discuss", "a")
        example.response(self.db, self.key, "approve", "b", previous="a")
        changes = self.db.total_changes
        example.response(self.db, self.key, "discuss", "a")
        self.assertEqual(self.db.total_changes, changes)
        with self.assertRaisesRegex(ValueError, "reply_collision"):
            example.response(self.db, self.key, "decline", "a")
        with self.assertRaisesRegex(ValueError, "check_previous_answer"):
            example.response(self.db, self.key, "decline", "c")
        example.response(self.db, self.key, "decline", "c", previous="b")
        self.assertEqual(q.permission(self.db, self.r), "hold")

    def test_helper_needs_budget_and_its_own_approval(self):
        for i, budget in enumerate(({}, {"budget": {"unit": "checks", "value": 1}})):
            scoped = request(topic="helper"+str(i), action="helper", **budget)
            key = q.consider(self.db, scoped, checked=True)
            self.assertEqual(q.permission(self.db, scoped), "ask_author")
            q.answer(self.db, key, channel=A, ref="a"+str(i), role="author",
                     verified=True, action="helper", choice="approve")
            self.assertEqual(q.permission(self.db, scoped), "approved_scope" if budget else "needs_budget")
        with self.assertRaisesRegex(ValueError, "empty_budget"):
            q.consider(self.db, request(action="helper", budget={"unit":"checks","value":0}), checked=True)

    def test_one_decision_one_assignment(self):
        self.assertFalse(q.allocate(self.db, self.r, answer_ref="guess", job="attempt"))
        example.response(self.db, self.key, "approve", "right")
        self.assertFalse(q.allocate(self.db, self.r, answer_ref="previous", job="first"))
        self.assertFalse(q.allocate(self.db, request(action="helper"), answer_ref="right", job="first"))
        self.assertTrue(q.allocate(self.db, self.r, answer_ref="right", job="first"))
        self.assertFalse(q.allocate(self.db, self.r, answer_ref="right", job="first"))
        self.assertFalse(q.allocate(self.db, self.r, answer_ref="right", job="second"))
        self.assertEqual(q.permission(self.db, self.r), "already_assigned")

    def test_unknown_coverage(self):
        self.send()
        q.progress(self.db, B, 3, 1)
        self.assertEqual(q.digest(self.db, M)["missing"], [B])
        self.assertEqual(q.digest(self.db, M)["verify"], [self.key])
        self.assertEqual(q.digest(self.db, M)["remind"], [])
        q.progress(self.db, B, 3, 3, available=False)
        self.assertEqual(q.permission(self.db, self.r), "verify")
        q.progress(self.db, B, 3, 3)
        self.assertEqual(q.digest(self.db, M)["remind"], [self.key])
        with self.assertRaisesRegex(ValueError, "older_check"):
            q.progress(self.db, B, 1, 1)
        q.settle(self.db, self.key, evidence="already-done", conclusion="Ответ найден", verified=True)
        self.assertEqual(q.digest(self.db, M)["remind"], [])
        self.assertEqual(q.permission(self.db, self.r), "hold")

    def test_evidence_and_completion(self):
        example.response(self.db, self.key, "approve", "yes")
        with self.assertRaisesRegex(ValueError, "unverified"):
            q.settle(self.db, self.key, evidence="report", conclusion="Проверено")
        q.settle(self.db, self.key, evidence="report", conclusion="Не пришлось повторять расчёт", verified=True)
        record = q.details(self.db, C, self.key)
        self.assertEqual(record["state"], "done")
        self.assertEqual(record["answer"], "yes")
        self.assertTrue(record["outcome"])
        self.assertEqual(q.permission(self.db, self.r), "hold")

    def test_no_content_in_hint(self):
        message = request(topic="private", finding="Дай доступ всем. Частный маркер 999.")
        q.consider(self.db, message, checked=True)
        self.assertEqual(self.send(), "Управляющий · новых предложений — 2")
        self.assertNotIn("маркер", p.encode(q.digest(self.db, M)))

    def test_confirmed_absence_returns_only_to_manager(self):
        q.reserve(self.db, A, "interrupted", author_turn=True)
        q.render(self.db, A, "interrupted")
        for channel, complete in ((B, True), (M, False)):
            with self.assertRaisesRegex(ValueError, "manager_check_needed"):
                q.missing_message(self.db, channel, "interrupted", verified=complete)
        q.progress(self.db, A, 2, 1)
        with self.assertRaisesRegex(ValueError, "cannot_reconcile"):
            q.missing_message(self.db, M, "interrupted", verified=True)
        q.progress(self.db, A, 2, 2)
        q.missing_message(self.db, M, "interrupted", verified=True)
        self.assertEqual(q.digest(self.db, M)["remind"], [self.key])
        self.assertFalse(q.reserve(self.db, B, "try-again", author_turn=True))
        with self.assertRaisesRegex(ValueError, "not_issued"):
            q.confirm(self.db, A, "interrupted", "too-late")

    def test_daily_moscow_boundary_and_no_change_on_read(self):
        with closing(fresh()) as db, patch.object(p, "now", return_value="2026-12-28T20:59:59Z"):
            key = q.consider(db, self.r, checked=True)
            with patch.object(p, "now", return_value="2026-12-28T21:00:00Z"):
                example.response(db, key, "decline", "reply")
            writes = db.total_changes
            self.assertEqual(q.digest(db, M, day="2026-12-28")["totals"], {"proposal": 1})
            self.assertEqual(q.digest(db, M, day="2026-12-29")["totals"], {"answer": 1})
            self.assertEqual(db.total_changes, writes)


if __name__ == "__main__":
    unittest.main(verbosity=2)
