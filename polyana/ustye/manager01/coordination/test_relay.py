"""Проверки на искусственных входах. Все базы и контрольные копии живут в памяти."""
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from coordination import demo, relay, study
from receiver import observe, protocol as p, store


class Coordination(unittest.TestCase):
    def setUp(self):
        self.db = study.issued()
        self.addCleanup(self.db.close)

    def status(self, name="fit"):
        return relay.view(self.db, name)

    def actor(self, job, verb, **args):
        return demo._worker(self.db, job, verb, **args)

    def begin(self, name="fit"):
        self.actor(name, "accept")
        demo.start(self.db, name)

    def change(self, value="Скоба"):
        return study.rule(self.db, study.FIELD, value)

    def test_handoff_with_fifty_reports(self):
        db = study.database()
        self.addCleanup(db.close)
        study.rule(db, study.FIELD, "Ремень")
        study.rule(db, study.ART, "Волна")

        def submit(job):
            run, ref = "run-" + job, "proof-" + job
            relay.witness(db, "fit-lab", ref, job, run, relay.view(db, job)["basis"])
            return relay.apply(db, "submit-" + job, job, "fit-lab", "submit", run=run, proof=ref)

        for i in range(1, 52):
            job = f"order-{i}"
            rule = study.FIELD if i == 3 else study.ART
            relay.apply(db, "give-" + job, job, "studio-a", "assign", work=study.PARENT,
                        worker="fit-lab", rules=[rule], revision=2)
            relay.apply(db, "ack-" + job, job, "fit-lab", "accept")
            relay.apply(db, "run-" + job, job, "fit-lab", "start", basis=relay.view(db, job)["current"])
            if i <= 50:
                submit(job)
            if 4 <= i <= 50:
                demo.review(db, job)
        study.rule(db, study.FIELD, "Скоба")
        self.assertEqual(db.execute("SELECT COUNT(*) FROM evidence").fetchone()[0], 50)
        study.handoff(db, "bench-b")
        self.assertEqual(submit("order-51")["at_submission"], "held")
        submit("order-12")  # повтор уже принятого отчёта

        restored = study.database()
        self.addCleanup(restored.close)
        db.backup(restored)
        acceptance = study.take(restored)["event_id"]
        relay.resume(restored, study.PARENT, "bench-b", acceptance, persistent=True, command="go")
        brief = relay.overview(restored, study.PARENT)
        self.assertEqual(brief["customer"], "bench-b")
        self.assertEqual(brief["open"], ["order-1", "order-2", "order-3", "order-51"])
        self.assertEqual(sum(r["valid"] for r in brief["orders"].values()), 47)
        self.assertEqual(sum(r["ready"] for r in brief["orders"].values()), 3)
        self.assertEqual(brief["orders"]["order-3"]["old"], 1)
        self.assertEqual(restored.execute("SELECT COUNT(*) FROM evidence").fetchone()[0], 51)

    def test_issue_does_not_transfer_parent(self):
        parent = study.parent(self.db)
        self.actor("fit", "accept")
        self.assertEqual(self.status()["state"], "ready")
        self.assertEqual(self.status()["owner"], "fit-lab")
        self.assertEqual(self.status("cost")["owner"], "studio-a")
        self.assertEqual(self.status("paint")["state"], "issued")
        self.assertEqual(study.parent(self.db), parent)
        self.assertEqual(parent["state"], "active")
        with self.assertRaisesRegex(ValueError, "cannot_start"):
            demo.start(self.db, "cost")

    def test_scope_and_two_changes(self):
        self.begin()
        study.rule(self.db, "mount/test", "Пробное", status="trial")
        self.assertEqual(relay.inbox(self.db, "fit-lab"), [])
        self.change()
        first, = relay.inbox(self.db, "fit-lab")
        self.change("Две скобы")
        latest, = relay.inbox(self.db, "fit-lab")
        self.assertEqual(first["from"], latest["from"])
        self.assertNotEqual(first["to"], latest["to"])
        with self.assertRaisesRegex(ValueError, "outdated_notice"):
            self.actor("fit", "see", rule=first["rule"], event=first["to"])
        self.assertEqual(relay.inbox(self.db, "fit-lab"), [latest])
        self.assertEqual(relay.inbox(self.db, "paint-lab"), [])

    def test_notices_are_deltas_and_reading_alone_changes_nothing(self):
        self.begin()
        self.change()
        sql = []
        self.db.set_trace_callback(sql.append)
        one = relay.inbox(self.db, "fit-lab")
        self.assertEqual(one, relay.inbox(self.db, "fit-lab"))
        self.assertFalse(any(" from turns" in stmt.lower() for stmt in sql))
        self.assertLess(len(p.encode(one).encode()), 1024)
        self.assertNotIn("summary", one[0])
        demo.read_notice(self.db, "fit")
        self.assertEqual(relay.inbox(self.db, "fit-lab"), [])
        self.assertNotEqual(self.status()["basis"], self.status()["current"])
        with self.assertRaisesRegex(ValueError, "cannot_start"):
            demo.start(self.db, "fit", 2)
        demo.submit(self.db, "fit")
        self.assertFalse(self.status()["results"][0]["current"])
        with self.assertRaisesRegex(ValueError, "not_reviewable"):
            demo.review(self.db, "fit")
        demo.start(self.db, "fit", 2)
        self.assertEqual(self.status()["basis"], self.status()["current"])
        demo.submit(self.db, "fit", 2)
        demo.review(self.db, "fit")
        self.assertEqual([x["current"] for x in self.status()["results"]], [False, True])
        self.assertEqual(self.status()["results"][0]["proof"], "fit-report-1")

    def test_freshness_checked_at_start_and_review(self):
        self.actor("fit", "accept")
        first = self.status()["current"]
        self.change()
        with self.assertRaisesRegex(ValueError, "unverified_basis"):
            self.actor("fit", "start", basis=first)
        with self.assertRaisesRegex(ValueError, "unread_change"):
            demo.start(self.db, "fit")
        demo.read_notice(self.db, "fit")
        demo.start(self.db, "fit")
        demo.submit(self.db, "fit")
        self.assertTrue(self.status()["can_review"])
        self.change("Новое крепление")
        with self.assertRaisesRegex(ValueError, "not_reviewable"):
            demo.review(self.db, "fit")
        with self.assertRaisesRegex(ValueError, "unread_change"):
            demo.start(self.db, "fit", 2)

    def test_historical_review_is_preserved(self):
        self.begin()
        demo.submit(self.db, "fit")
        demo.review(self.db, "fit")
        self.assertTrue(self.status()["current_result"])
        self.change()
        self.assertFalse(self.status()["current_result"])
        self.assertEqual(self.status()["results"][0]["reviewer"], "studio-a")
        self.assertIsNone(self.status()["run"])

    def test_persistent_waits_for_both_conditions(self):
        self.begin()
        study.handoff(self.db, "bench-b")
        demo.submit(self.db, "fit")
        self.assertEqual(self.status()["customer"], "studio-a")
        with self.assertRaisesRegex(ValueError, "not_reviewable"):
            demo.review(self.db, "fit")
        ack = study.take(self.db)["event_id"]
        self.assertEqual(self.status()["customer"], "bench-b")
        for mode, command in ((False, "start"), (True, None)):
            with self.assertRaisesRegex(ValueError, "start_not_confirmed"):
                relay.resume(self.db, "shield", "bench-b", ack, persistent=mode, command=command)
        with self.assertRaisesRegex(ValueError, "not_reviewable"):
            demo.review(self.db, "fit")
        relay.resume(self.db, "shield", "bench-b", ack, persistent=True, command="start")
        with self.assertRaisesRegex(ValueError, "not_customer"):
            relay.apply(self.db, "review-old", "fit", "studio-a", "review", run="fit-start-1")
        demo.review(self.db, "fit")
        self.assertEqual(self.status()["results"][0]["reviewer"], "bench-b")
        self.assertEqual(self.status("cost")["owner"], "bench-b")

    def test_duplicates_and_wrong_actors(self):
        a = self.actor("fit", "accept")
        self.assertEqual(self.actor("fit", "accept"), a)
        with self.assertRaisesRegex(ValueError, "key_conflict"):
            relay.apply(self.db, a["key"], "cost", "cost-lab", "accept")
        with self.assertRaisesRegex(ValueError, "not_worker"):
            relay.apply(self.db, "grant", "fit", "cost-lab", "start", basis=self.status()["current"])
        demo.start(self.db, "fit")
        with self.assertRaisesRegex(ValueError, "invalid_fields"):
            self.actor("fit", "submit", basis={"forged": "yes"}, proof="fake", run="fit-start-1")
        demo.submit(self.db, "fit")
        demo.submit(self.db, "fit")
        self.assertEqual(len(self.status()["results"]), 1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM changes").fetchone()[0], 6)

    def test_conflict_blocks_only_affected_work(self):
        self.begin()
        self.begin("paint")
        demo.submit(self.db, "fit")
        demo.submit(self.db, "paint")
        bad = study.rule(self.db, study.FIELD, "Конкурирующее изменение", base=1)
        self.assertEqual(bad["reason"], "stale_revision")
        self.assertEqual(relay.inbox(self.db, "fit-lab"), [])
        self.assertEqual(self.status()["issues"], {study.FIELD: "unresolved"})
        self.assertFalse(self.status()["can_review"])
        self.assertTrue(self.status("paint")["can_review"])

    def test_cancelled_and_unreachable(self):
        self.begin()
        study.rule(self.db, study.FIELD, "Отмена", status="cancelled")
        demo.read_notice(self.db, "fit")
        demo.submit(self.db, "fit")
        self.assertEqual(self.status()["issues"][study.FIELD], "inactive")
        with self.assertRaisesRegex(ValueError, "unverified_basis"):
            demo.start(self.db, "fit", 2)
        access = observe.info(self.db, "studio-a")
        store.append(self.db, "observe", {"thread": "studio-a", "new": [],
                                          "info": {**access, "access": "unavailable"}})
        self.assertEqual(self.status("paint")["issues"][study.ART], "source_unverified")

    def test_backup_keeps_open_orders(self):
        self.begin()
        self.change()
        demo.read_notice(self.db, "fit")
        study.handoff(self.db, "bench-b")
        fresh = study.database()
        self.addCleanup(fresh.close)
        self.db.backup(fresh)
        for job in study.ORDERS:
            self.assertEqual(relay.view(fresh, job), self.status(job))
        demo.submit(fresh, "fit")
        self.assertFalse(relay.view(fresh, "fit")["can_review"])
        self.assertEqual(self.status()["state"], "running")

    def test_customer_discovers_each_order_and_open_work(self):
        first = relay.overview(self.db, study.PARENT)
        self.assertEqual(first["open"], ["fit", "cost", "paint"])
        self.begin("fit")
        self.begin("cost")
        self.begin("paint")
        self.change()
        self.assertEqual(demo.submit(self.db, "cost")["at_submission"], "outdated")
        study.handoff(self.db, "bench-b")
        self.assertEqual(demo.submit(self.db, "paint")["at_submission"], "held")
        receipt = study.take(self.db)["event_id"]
        second = relay.overview(self.db, study.PARENT)
        self.assertEqual(second["customer"], "bench-b")
        self.assertEqual(second["session"], "awaiting_start")
        self.assertEqual(second["open"], first["open"])
        relay.resume(self.db, study.PARENT, "bench-b", receipt, persistent=True, command="go")
        demo.review(self.db, "paint")
        self.assertEqual(relay.overview(self.db, study.PARENT)["open"], ["fit", "cost"])
        self.assertEqual(self.status("cost")["owner"], "cost-lab")
        study.handoff(self.db, "studio-a")
        back = study.take(self.db)["event_id"]
        with self.assertRaisesRegex(ValueError, "start_already_used"):
            relay.resume(self.db, study.PARENT, "studio-a", back, persistent=True, command="go")
        self.assertEqual(self.status()["session"], "awaiting_start")

    def test_two_dependencies_in_same_workshop(self):
        relay.apply(self.db, "give-kit", "kit", "studio-a", "assign", work="shield",
                    worker="fit-lab", rules=[study.FIELD, study.ART], revision=2)
        relay.apply(self.db, "receive-kit", "kit", "fit-lab", "accept")
        self.change()
        study.rule(self.db, study.ART, "Три волны")
        box = relay.inbox(self.db, "fit-lab")
        self.assertCountEqual([c["order"] for c in box], ["fit", "kit", "kit"])
        notices = [n for n in box if n["order"] == "kit"]
        for i, n in enumerate(notices):
            relay.apply(self.db, f"see-kit-{i}", "kit", "fit-lab", "see", rule=n["rule"], event=n["to"])
            if not i:
                with self.assertRaisesRegex(ValueError, "unread_change"):
                    relay.apply(self.db, "begin-kit", "kit", "fit-lab", "start",
                                basis=self.status("kit")["current"])
        relay.apply(self.db, "begin-kit", "kit", "fit-lab", "start", basis=self.status("kit")["current"])
        self.assertEqual([n["order"] for n in relay.inbox(self.db, "fit-lab")], ["fit"])

    def test_approval_becomes_historical_on_either_order_of_arrival(self):
        # Обе допустимые последовательности на границе решения и приёмки.
        self.begin()
        self.assertEqual(demo.submit(self.db, "fit")["at_submission"], "ready")
        alternate = study.database()
        self.addCleanup(alternate.close)
        self.db.backup(alternate)
        demo.review(self.db, "fit")
        self.change()
        study.rule(alternate, study.FIELD, "Скоба")
        with self.assertRaisesRegex(ValueError, "not_reviewable"):
            demo.review(alternate, "fit")
        for db in (self.db, alternate):
            self.assertFalse(relay.view(db, "fit")["current_result"])
            self.assertIn("fit", relay.overview(db, study.PARENT)["open"])
            self.assertEqual(len(relay.inbox(db, "fit-lab")), 1)

    def test_old_proof_cannot_be_submitted_under_a_new_run(self):
        self.begin("cost")
        original = self.status("cost")["basis"]
        self.change()
        self.assertEqual(demo.submit(self.db, "cost")["at_submission"], "outdated")
        demo.read_notice(self.db, "cost")
        demo.start(self.db, "cost", 2)
        run = "cost-start-2"
        with self.assertRaisesRegex(ValueError, "unverified_proof"):
            relay.apply(self.db, "copy", "cost", "cost-lab", "submit", run=run, proof="cost-report-1")
        with self.assertRaisesRegex(ValueError, "proof_already_bound"):
            relay.witness(self.db, "cost-lab", "cost-report-1", "cost", run, self.status("cost")["basis"])
        with self.assertRaisesRegex(ValueError, "proof_basis_mismatch"):
            relay.witness(self.db, "cost-lab", "cost-report-2", "cost", run, original)
        with self.assertRaisesRegex(ValueError, "unverified_proof"):
            relay.apply(self.db, "fake", "cost", "cost-lab", "submit", run=run, proof="not-found")
        self.assertEqual(self.status("cost")["run"], run)
        self.assertFalse(self.status("cost")["can_review"])
        self.assertEqual(demo.submit(self.db, "cost", 2)["at_submission"], "ready")
        demo.review(self.db, "cost")
        self.assertEqual([r["current"] for r in self.status("cost")["results"]], [False, True])

    def test_four_paths_against_expected_outcomes(self):
        for replace, confirmed in product((False, True), repeat=2):
            with self.subTest(replace=replace, confirmed=confirmed):
                trace = demo.play(replace=replace, confirmed=confirmed)
                self.assertEqual(len(trace), 8)
                self.assertEqual([v["notice"] for v in trace[2]["rows"].values()],
                                 ["seen", "unread", "none"] if replace else ["none"] * 3)
                self.assertEqual(trace[3]["rows"]["cost"]["ready"], not replace)
                self.assertFalse(any(r["ready"] for r in trace[4]["rows"].values()))
                self.assertEqual(trace[5]["session"], "awaiting_start" if confirmed else "handoff")
                last = trace[-1]
                self.assertEqual(last["owner"], "bench-b" if confirmed else "studio-a")
                self.assertEqual(sum(r["valid"] for r in last["rows"].values()), 3 if confirmed else 0)
                self.assertEqual(sum(r["old"] for r in last["rows"].values()), 2 if replace else 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
