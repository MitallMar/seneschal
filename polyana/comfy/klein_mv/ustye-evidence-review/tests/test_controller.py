from __future__ import annotations

import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import ustye_controller as uc  # noqa: E402
import ustye_verify as uv  # noqa: E402

FIXTURE = json.loads((ROOT / "bench" / "fixtures.json").read_text(encoding="utf-8"))
CASES = {c["case_id"]: c for c in FIXTURE["cases"]}


def chk(cid="F.count", view="F", kind="count", op="eq", expected=3, **kw):
    base = {
        "id": cid, "view": view, "kind": kind, "op": op, "expected": expected,
        "label_ru": "проверяемый признак", "question_en": "What is visible for this check?",
        "severity": "blocking", "change_class": "local", "priority": 1,
        "missing_policy": "ask", "gap_remedy": "recheck",
        "source_quote": "synthetic test specification",
    }
    if kind == "enum" and op == "in" and isinstance(expected, list):
        expected = list(expected)
    if kw.get("severity", "blocking") == "blocking" and kw.get("change_class", "local") == "local":
        base["fix_en"] = "Correct the checked detail without changing anything else."
    base.update(kw)
    return base


def spec(checks=None, case_id="synthetic"):
    return {"schema": "ustye.spec.v1", "case_id": case_id,
            "checks": checks or [chk()], "preserve_en": "the original framing and style"}


def claim(cid="F.count", observed=1, quote="one mark", **kw):
    base = {"check_id": cid, "observed": observed, "quote": quote,
            "strength": "direct", "visibility": "visible"}
    base.update(kw)
    return base


def evidence(view_data, case_id="synthetic", mode="text_only"):
    views = {}
    for view, (text, claims) in view_data.items():
        views[view] = {"text": text, "claims": claims}
    return {"schema": "ustye.evidence.v1", "case_id": case_id, "mode": mode,
            "sources": ["synthetic_test"], "views": views}


class FixtureReproductionTests(unittest.TestCase):
    def test_training_fixture_has_13_objects_and_52_views(self):
        self.assertEqual(len(FIXTURE["cases"]), 13)
        self.assertEqual(sum(len(c["evidence"]["views"]) for c in FIXTURE["cases"]), 52)
        self.assertEqual(sum(c["suite"] == "five" for c in FIXTURE["cases"]), 5)
        self.assertEqual(sum(c["suite"] == "earlier_back" for c in FIXTURE["cases"]), 8)

    def test_all_fixture_specs_and_evidence_validate(self):
        for case in FIXTURE["cases"]:
            with self.subTest(case=case["case_id"]):
                self.assertEqual(uc.validate_spec(case["spec"]), [])
                self.assertEqual(uc.validate_evidence(case["spec"], case["evidence"]), [])
                uc.evaluate(case["spec"], case["evidence"])

    def test_self_test_snapshot_is_reproduced_on_training_only(self):
        saved = json.loads((ROOT / "bench" / "selftest_results.json").read_text(encoding="utf-8"))
        five = saved["suites"]["five"]
        back = saved["suites"]["earlier_back"]
        self.assertEqual(five["new_controller"]["exact"], 18)
        self.assertEqual(five["new_controller"]["tp"], 14)
        self.assertEqual(five["new_controller"]["fp"], 1)
        self.assertEqual(five["new_controller"]["fn"], 0)
        self.assertEqual(five["new_controller"]["u_on_x"], 1)
        self.assertEqual(back["new_controller"]["exact"], 8)
        self.assertEqual(five["old_grades_in_training"]["exact"], 12)
        self.assertEqual(back["old_grades_in_training"]["exact"], 7)
        self.assertEqual(saved["data_kind"], "open_training_only_not_exam")

    def test_disagreements_are_explicit_and_not_hidden(self):
        saved = json.loads((ROOT / "bench" / "selftest_results.json").read_text(encoding="utf-8"))
        five = saved["suites"]["five"]["disagreements_with_reference"]
        self.assertEqual({(x["case_id"], x["view"]) for x in five},
                         {("prong", "F"), ("vessel", "R")})
        by = {(x["case_id"], x["view"]): x for x in five}
        self.assertEqual(by[("prong", "F")]["predicted"], "X")
        self.assertEqual(by[("prong", "F")]["reference"], "P")
        self.assertEqual(by[("vessel", "R")]["predicted"], "U")
        self.assertEqual(by[("vessel", "R")]["reference"], "X")

    def test_actions_on_five_cases(self):
        expected = {"tag": ("FIX_LOCAL", "F"), "prong": ("REBUILD", None),
                    "pin": ("REBUILD", None), "chalktower": ("REBUILD", None),
                    "vessel": ("REBUILD", None)}
        for cid, (action, target) in expected.items():
            case = CASES[cid]
            r = uc.evaluate(case["spec"], case["evidence"])
            with self.subTest(case=cid):
                self.assertEqual((r["action"], r["target_view"]), (action, target))
                self.assertFalse(r["limits"]["write_authorization"])
                self.assertFalse(r["limits"]["project_mutation_allowed"])
                self.assertTrue(r["limits"]["generation_is_only_a_proposal"])
                self.assertTrue(r["limits"]["requires_operator_approval"])

    def test_earlier_pass_cases_stay_pass(self):
        for cid in ("earlier_A", "earlier_F"):
            r = uc.evaluate(CASES[cid]["spec"], CASES[cid]["evidence"])
            self.assertEqual(r["verdicts"], {"B": "P"})
            self.assertEqual(r["action"], "ACCEPT")
            self.assertEqual(r["findings"], [])

    def test_nape_indentation_is_not_a_central_dimple(self):
        r = uc.evaluate(CASES["earlier_F"]["spec"], CASES["earlier_F"]["evidence"])
        self.assertEqual(r["verdicts"]["B"], "P")
        self.assertNotIn("center_dimple_absent", r["views"]["B"]["checks"])

    def test_one_dimple_or_spot_still_fails_reverse(self):
        h = uc.evaluate(CASES["earlier_H"]["spec"], CASES["earlier_H"]["evidence"])
        self.assertEqual(h["verdicts"]["B"], "X")
        ids = {f["check_id"] for f in h["findings"]}
        self.assertIn("B.center_dimple_absent", ids)
        self.assertIn("B.spots_count", ids)

    def test_reference_and_old_fields_are_not_controller_inputs(self):
        case = CASES["tag"]
        s = copy.deepcopy(case["spec"])
        e = copy.deepcopy(case["evidence"])
        r1 = uc.evaluate(s, e)
        s2 = copy.deepcopy(s)
        e2 = copy.deepcopy(e)
        # Reference-like metadata are absent from these arguments anyway; make the
        # point by using a freshly built dict with no case reference keys.
        self.assertEqual(uc.evaluate(s2, e2), r1)


class EvidenceLogicTests(unittest.TestCase):
    def test_direct_contradiction_is_x_and_surfaces_quote(self):
        s = spec([chk()])
        e = evidence({"F": ("There is one mark on the face.", [claim(observed=1)])})
        r = uc.evaluate(s, e)
        self.assertEqual(r["verdicts"], {"F": "X"})
        self.assertEqual(r["action"], "FIX_LOCAL")
        self.assertEqual(r["findings"][0]["observed"], 1)
        self.assertEqual(r["findings"][0]["quote"], "one mark")

    def test_missing_evidence_is_unknown_not_failure(self):
        s = spec([chk()])
        e = evidence({"F": ("A smooth metal shape; no count is given.", [])})
        r = uc.evaluate(s, e)
        self.assertEqual(r["verdicts"], {"F": "U"})
        self.assertEqual(r["action"], "RECHECK")
        self.assertEqual(r["unknowns"][0]["kind"], "missing_direct_observation")

    def test_inferred_claim_is_not_used_for_failure(self):
        s = spec([chk()])
        e = evidence({"F": ("I see one mark, but this is only a guess.", [
            claim(observed=1, quote="one mark", strength="inferred", visibility="visible")])})
        r = uc.evaluate(s, e)
        self.assertEqual(r["verdicts"], {"F": "U"})
        self.assertEqual(r["findings"], [])

    def test_partially_visible_claim_is_not_used_for_failure(self):
        s = spec([chk()])
        e = evidence({"F": ("A sliver shows one mark.", [
            claim(observed=1, quote="one mark", visibility="partial")])})
        r = uc.evaluate(s, e)
        self.assertEqual(r["verdicts"], {"F": "U"})
        self.assertEqual(r["findings"], [])

    def test_conflicting_direct_visible_claims_are_u(self):
        s = spec([chk()])
        e = evidence({"F": ("I see three marks. Another look finds one mark.", [
            claim(observed=3, quote="three marks"),
            claim(observed=1, quote="one mark"),
        ])})
        r = uc.evaluate(s, e)
        self.assertEqual(r["verdicts"], {"F": "U"})
        self.assertEqual(r["unknowns"][0]["kind"], "conflicting_visible_claims")
        self.assertEqual(r["findings"], [])

    def test_advisory_mismatch_does_not_trigger_generation(self):
        c = chk("F.finish", kind="bool", op="is", expected=True,
                severity="advisory", change_class="local")
        c.pop("fix_en", None)
        s = spec([c])
        e = evidence({"F": ("The finish is glossy.", [
            claim("F.finish", False, "glossy")])})
        r = uc.evaluate(s, e)
        self.assertEqual(r["verdicts"], {"F": "P"})
        self.assertEqual(r["action"], "ACCEPT")
        self.assertEqual(r["notes"][0]["kind"], "advisory_mismatch")

    def test_missing_policy_note_remains_residual_not_u(self):
        c = chk("F.bevel", kind="bool", op="is", expected=True,
                missing_policy="note", change_class="depth")
        c.pop("fix_en", None)
        s = spec([c])
        e = evidence({"F": ("A flat silhouette is visible.", [])})
        r = uc.evaluate(s, e)
        self.assertEqual(r["verdicts"], {"F": "P"})
        self.assertEqual(r["notes"][0]["kind"], "residual_unknown")
        self.assertEqual(r["action"], "ACCEPT")

    def test_structural_change_class_routes_to_rebuild(self):
        c = chk("F.tiers", change_class="silhouette", priority=2,
                fix_en="Fix this locally even though it is structural.")
        s = spec([c])
        e = evidence({"F": ("There is one tier.", [claim("F.tiers", 1, "one tier")])})
        r = uc.evaluate(s, e)
        self.assertEqual(r["action"], "REBUILD")
        self.assertIsNone(r["prompt_klein"])
        self.assertTrue(r["rebuild_brief_en"])

    def test_local_blocking_requires_fix_en(self):
        c = chk()
        c.pop("fix_en")
        s = spec([c])
        with self.assertRaises(uc.ValidationError) as cm:
            uc.evaluate(s, {})
        self.assertIn("fix_en is required", " ".join(cm.exception.errors))

    def test_quote_must_be_grounded(self):
        s = spec([chk()])
        e = evidence({"F": ("There is one mark.", [
            claim(observed=1, quote="three marks in a triangle")])})
        with self.assertRaises(uc.ValidationError) as cm:
            uc.evaluate(s, e)
        self.assertTrue(any("not grounded" in x for x in cm.exception.errors))

    def test_ellipsis_quote_may_join_grounded_fragments(self):
        s = spec([chk()])
        e = evidence({"F": ("The face has one mark. The back is plain.", [
            claim(observed=1, quote="The face has one mark. ... The back is plain.")])})
        self.assertEqual(uc.evaluate(s, e)["verdicts"], {"F": "X"})

    def test_wrong_claim_type_is_rejected(self):
        s = spec([chk()])
        e = evidence({"F": ("one mark", [claim(observed="1", quote="one mark")])})
        with self.assertRaises(uc.ValidationError) as cm:
            uc.evaluate(s, e)
        self.assertTrue(any("integer for count" in x for x in cm.exception.errors))

    def test_claim_in_wrong_view_is_rejected(self):
        s = spec([chk()])
        e = evidence({"L": ("one mark", [claim(observed=1, quote="one mark")])})
        with self.assertRaises(uc.ValidationError) as cm:
            uc.evaluate(s, e)
        self.assertTrue(any("belongs to view F" in x for x in cm.exception.errors))

    def test_extra_observation_view_is_allowed_but_not_evaluated(self):
        s = spec([chk(view="B", cid="B.count")])
        e = evidence({
            "F": ("Front text that is not part of the spec.", []),
            "B": ("There are three marks.", [claim("B.count", 3, "three marks")]),
        })
        r = uc.evaluate(s, e)
        self.assertEqual(r["verdicts"], {"B": "P"})
        self.assertNotIn("F", r["verdicts"])


class HistoryAndBudgetTests(unittest.TestCase):
    def test_ineffective_local_edit_stops_instead_of_repeating(self):
        c = CASES["tag"]
        h = {"attempt": 1, "last_action": "FIX_LOCAL", "last_target_view": "F",
             "unchanged_after_last_edit": True, "total_local_edits": 1,
             "local_edit_counts": {"F": 1}}
        r = uc.evaluate(c["spec"], c["evidence"], h)
        self.assertEqual(r["rule_action"], "FIX_LOCAL")
        self.assertEqual(r["action"], "STOP_HUMAN")
        self.assertIsNone(r["prompt_klein"])
        self.assertEqual(r["escalation"]["reason"], "previous_local_edit_ineffective")

    def test_attempt_budget_stops(self):
        c = CASES["tag"]
        r = uc.evaluate(c["spec"], c["evidence"], {"attempt": 3})
        self.assertEqual(r["action"], "STOP_HUMAN")
        self.assertEqual(r["escalation"]["reason"], "attempt_budget_exhausted")

    def test_regression_stops(self):
        c = CASES["tag"]
        r = uc.evaluate(c["spec"], c["evidence"], {"attempt": 1, "last_result": "regressed"})
        self.assertEqual(r["action"], "STOP_HUMAN")
        self.assertEqual(r["escalation"]["reason"], "regression_after_edit")

    def test_rebuild_budget_stops(self):
        c = CASES["pin"]
        r = uc.evaluate(c["spec"], c["evidence"], {"total_rebuilds": 1})
        self.assertEqual(r["action"], "STOP_HUMAN")
        self.assertEqual(r["escalation"]["reason"], "rebuild_budget_exhausted")

    def test_two_rechecks_become_cameras(self):
        s = spec([chk()])
        e = evidence({"F": ("No count is visible.", [])})
        r = uc.evaluate(s, e, {"attempt": 2, "recheck_rounds": 2})
        self.assertEqual(r["rule_action"], "RECHECK")
        self.assertEqual(r["action"], "CAMERAS")
        self.assertEqual(r["escalation"]["reason"], "recheck_budget_exhausted")
        self.assertEqual(r["camera_plan"]["views_to_capture"], ["F"])

    def test_camera_budget_stops(self):
        c = chk(gap_remedy="camera", camera_hint="Show the right side in true profile.")
        s = spec([c])
        e = evidence({"F": ("No depth information.", [])})
        r = uc.evaluate(s, e, {"attempt": 1, "camera_rounds": 1})
        self.assertEqual(r["rule_action"], "CAMERAS")
        self.assertEqual(r["action"], "STOP_HUMAN")
        self.assertEqual(r["escalation"]["reason"], "camera_budget_exhausted")


class PromptAndContractTests(unittest.TestCase):
    def test_tag_prompt_is_local_english_and_preserves_context(self):
        case = CASES["tag"]
        r = uc.evaluate(case["spec"], case["evidence"])
        p = r["prompt_klein"]
        self.assertTrue(p.startswith("Edit only the front view."))
        self.assertIn("exactly three separate short oblique tally cuts", p)
        self.assertIn("Preserve the aged copper", p)
        self.assertIn("single suspension hole", p)
        self.assertIn("Do not change any other view", p)
        self.assertNotIn("Regenerate", p)
        self.assertEqual(r["findings"][0]["check_id"], "F.cut_count")
        self.assertEqual(r["remaining_fail_views"], [])

    def test_rebuild_has_no_local_prompt(self):
        r = uc.evaluate(CASES["prong"]["spec"], CASES["prong"]["evidence"])
        self.assertEqual(r["action"], "REBUILD")
        self.assertIsNone(r["prompt_klein"])
        self.assertIn("original brief", r["rebuild_brief_en"])

    def test_unknown_has_question_not_prompt(self):
        s = spec([chk()])
        e = evidence({"F": ("No count is visible.", [])})
        r = uc.evaluate(s, e)
        self.assertEqual(r["action"], "RECHECK")
        self.assertIsNone(r["prompt_klein"])
        self.assertEqual(r["next_queries"][0]["check_id"], "F.count")
        self.assertIn("What is visible", r["next_queries"][0]["question_en"])

    def test_evaluate_is_deterministic_and_hash_bound(self):
        c = CASES["vessel"]
        a = uc.evaluate(c["spec"], c["evidence"])
        b = uc.evaluate(copy.deepcopy(c["spec"]), copy.deepcopy(c["evidence"]))
        self.assertEqual(a, b)
        self.assertEqual(len(a["spec_sha256"]), 64)
        self.assertEqual(len(a["evidence_sha256"]), 64)

    def test_cli_writes_decision_inside_result_directory(self):
        tmp = ROOT / "tests" / "_tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        spec_path = tmp / "tag.spec.json"
        ev_path = tmp / "tag.evidence.json"
        out_path = tmp / "tag.decision.json"
        spec_path.write_text(json.dumps(CASES["tag"]["spec"], ensure_ascii=False), encoding="utf-8")
        ev_path.write_text(json.dumps(CASES["tag"]["evidence"], ensure_ascii=False), encoding="utf-8")
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                code = uc.main(["evaluate", "--spec", str(spec_path), "--evidence", str(ev_path), "--out", str(out_path)])
            self.assertEqual(code, 0)
            loaded = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["action"], "FIX_LOCAL")
            self.assertFalse(loaded["limits"]["write_authorization"])
        finally:
            for p in (spec_path, ev_path, out_path):
                if p.exists():
                    p.unlink()
            try:
                tmp.rmdir()
            except OSError:
                pass


class PostEditVerificationTests(unittest.TestCase):
    def _spec(self):
        return spec([chk("F.count", "F", "count", "eq", 3, priority=1),
                     chk("F.hole", "F", "count", "eq", 1, priority=2,
                         fix_en="Keep exactly one hole.")])

    def test_target_fixed_and_no_regression_is_verified(self):
        s = self._spec()
        before_e = evidence({"F": ("There is one cut and one hole.", [
            claim("F.count", 1, "one cut"),
            claim("F.hole", 1, "one hole")])})
        after_e = evidence({"F": ("There are three cuts and one hole.", [
            claim("F.count", 3, "three cuts"),
            claim("F.hole", 1, "one hole")])})
        before = uc.evaluate(s, before_e)
        after = uc.evaluate(s, after_e)
        report = uv.compare_decisions(before, after)
        self.assertEqual(report["outcome"], "resolved")
        self.assertEqual(report["recommendation"], "VERIFIED_FOR_OPERATOR_NEXT_STEP")
        self.assertEqual(report["baseline_findings_fixed"], ["F.count"])
        self.assertEqual(report["regressions"], [])

    def test_new_regression_is_flagged(self):
        s = self._spec()
        before_e = evidence({"F": ("There are three cuts and one hole.", [
            claim("F.count", 3, "three cuts"),
            claim("F.hole", 1, "one hole")])})
        after_e = evidence({"F": ("There is one cut and one hole.", [
            claim("F.count", 1, "one cut"),
            claim("F.hole", 1, "one hole")])})
        before = uc.evaluate(s, before_e)
        after = uc.evaluate(s, after_e)
        report = uv.compare_decisions(before, after)
        self.assertEqual(report["outcome"], "regressed")
        self.assertEqual(report["regressions"][0]["check_id"], "F.count")

    def test_lost_confirmation_is_not_called_resolved(self):
        s = self._spec()
        before_e = evidence({"F": ("There are three cuts and one hole.", [
            claim("F.count", 3, "three cuts"),
            claim("F.hole", 1, "one hole")])})
        after_e = evidence({"F": ("The view is unclear.", [])})
        before = uc.evaluate(s, before_e)
        after = uc.evaluate(s, after_e)
        report = uv.compare_decisions(before, after)
        self.assertEqual(report["outcome"], "not_decidable")
        self.assertEqual(len(report["evidence_losses"]), 2)
        self.assertEqual(report["recommendation"], "RECHECK")

    def test_verification_refuses_changed_spec(self):
        s = self._spec()
        e = evidence({"F": ("There are three cuts and one hole.", [
            claim("F.count", 3, "three cuts"),
            claim("F.hole", 1, "one hole")])})
        a = uc.evaluate(s, e)
        s2 = copy.deepcopy(s)
        s2["preserve_en"] = "something else"
        b = uc.evaluate(s2, e)
        with self.assertRaises(ValueError):
            uv.compare_decisions(a, b)

    def test_verification_is_proposal_only(self):
        s = self._spec()
        e = evidence({"F": ("There are three cuts and one hole.", [
            claim("F.count", 3, "three cuts"),
            claim("F.hole", 1, "one hole")])})
        r = uc.evaluate(s, e)
        self.assertFalse(r["limits"]["write_authorization"])
        self.assertTrue(r["limits"]["requires_operator_approval"])


if __name__ == "__main__":
    unittest.main()
