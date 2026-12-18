import json
import unittest

from meter_core import Meter, cost_nano


class MeterTest(unittest.TestCase):
    def test_full_step_and_cost(self):
        m = Meter()
        m.feed({"type": "status", "phase": "step_end", "turn": 1, "step": 1, "usage": {"inputTokens": 2804, "outputTokens": 952, "totalTokens": 188332, "cacheReadTokens": 184576}})
        m.feed({"type": "final", "reason": {"kind": "completed"}})
        self.assertEqual(m.finish(), {"steps": 1, "fresh": 2804, "cached": 184576, "output": 952, "unknown": 0, "total": 188332, "partial": False, "status": "completed"})
        self.assertEqual(cost_nano(m.finish(), (90, 0.6, 300)), 648706)
        self.assertEqual(cost_nano({"fresh": 1, "cached": 1, "output": 1}, (1, 0.5, 2)), 4)

    def test_missing_cache_goes_to_unknown(self):
        m = Meter()
        m.feed({"type": "status", "phase": "step_end", "turn": 1, "step": 1, "usage": {"inputTokens": 10, "outputTokens": 5, "totalTokens": 100}})
        m.feed({"type": "status", "phase": "step_end", "turn": 1, "step": 2, "usage": {"inputTokens": 4, "outputTokens": 2, "totalTokens": 6}})
        m.feed({"type": "status", "phase": "step_end", "turn": 1, "step": 3, "usage": {"inputTokens": 7, "outputTokens": 3}})
        r = m.finish()
        self.assertEqual((r["steps"], r["fresh"], r["cached"], r["output"], r["unknown"], r["total"], r["partial"]), (3, 21, 0, 10, 85, 116, False))

    def test_partial_and_missing_usage(self):
        m = Meter()
        m.feed({"type": "status", "phase": "step_end", "turn": 1, "step": 1, "usage": {"inputTokens": 10, "outputTokens": 5, "totalTokens": 12}})
        r = m.finish()
        self.assertTrue(r["partial"])
        self.assertEqual((r["unknown"], r["total"]), (0, 12))
        m.feed({"type": "status", "phase": "step_end", "turn": 1, "step": 2})
        r = m.finish()
        self.assertEqual((r["steps"], r["fresh"], r["output"], r["total"]), (2, 10, 5, 12))
        self.assertTrue(r["partial"])

    def test_dedupe_requires_both_ids(self):
        m = Meter()
        event = {"type": "status", "phase": "step_end", "turn": 1, "step": 1, "usage": {"inputTokens": 10, "totalTokens": 10}}
        m.feed(event)
        m.feed(dict(event))
        m.feed({"type": "status", "phase": "step_end", "turn": 1, "usage": {"inputTokens": 5, "totalTokens": 5}})
        m.feed({"type": "status", "phase": "step_end", "usage": {"inputTokens": 2, "totalTokens": 2}})
        m.feed({"type": "status", "phase": "start", "turn": 2, "step": 1, "usage": {"inputTokens": 999, "totalTokens": 999}})
        r = m.finish()
        self.assertEqual((r["steps"], r["fresh"], r["total"]), (3, 17, 17))
        self.assertEqual(m.finish()["steps"], 3)

    def test_statuses(self):
        m = Meter()
        m.feed({"type": "error", "message": "boom"})
        self.assertEqual(m.finish()["status"], "incomplete")
        m = Meter()
        m.feed({"type": "final", "reason": {"kind": "error", "message": "boom"}})
        self.assertEqual(m.finish()["status"], "failed")
        m = Meter()
        m.feed({"type": "final"})
        self.assertEqual(m.finish()["status"], "failed")

    def test_no_strings_leak_or_affect_stats(self):
        m = Meter()
        secret = "TOP SECRET session-42 key=sk-xyz answer text"
        events = [
            {"type": "status", "phase": "step_end", "turn": 1, "step": 1, "sessionId": secret, "apiKey": secret, "usage": {"inputTokens": 3, "outputTokens": 2, "totalTokens": 5, "text": secret}},
            {"type": "status", "phase": "step_end", "turn": 1, "step": 1, "text": secret, "usage": {"inputTokens": 999, "outputTokens": 999, "totalTokens": 1998}},
            {"type": "final", "reason": {"kind": "completed"}, "text": secret, "sessionId": secret},
        ]
        for event in events:
            m.feed(event)
        r = m.finish()
        self.assertEqual((r["fresh"], r["output"]), (3, 2))
        self.assertNotIn(secret, json.dumps(r))
        self.assertNotIn(secret, repr(m.__dict__))


if __name__ == "__main__":
    unittest.main()
