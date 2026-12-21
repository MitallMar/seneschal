#!/usr/bin/env python3
"""Deterministic evidence controller for the Ustye visual-review skill.

This program does not inspect pixels.  It validates normalized artist checks and
grounded observation claims, then applies an explicit, auditable routing policy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

CONTROLLER_VERSION = "0.2.0"
VIEWS = ("F", "L", "B", "R")
VIEW_NAMES = {"F": "front", "L": "left profile", "B": "back", "R": "right profile"}
ALLOWED_MODES = {"text_only", "image_assisted"}
ALLOWED_STRENGTH = {"direct", "inferred", "guess"}
ALLOWED_VISIBILITY = {"visible", "partial", "occluded", "not_applicable"}
STRUCTURAL_CLASSES = {"topology", "silhouette", "depth"}
ALLOWED_CLASSES = {"local", "topology", "silhouette", "depth", "material"}
KIND_OPS = {"count": {"eq", "ge", "le"}, "bool": {"is"}, "enum": {"eq", "in"}}
BUDGET_DEFAULTS = {
    "max_attempts": 3,
    "max_local_edits_per_object": 2,
    "max_rebuilds_per_object": 1,
    "max_recheck_rounds": 2,
    "max_camera_rounds": 1,
}


class ValidationError(ValueError):
    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("; ".join(self.errors[:8]))


def normalize_ws(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def quote_is_grounded(quote: str, text: str) -> bool:
    """Allow a quote to join exact fragments with '...' or an ellipsis."""
    if not isinstance(quote, str) or not quote.strip():
        return False
    fragments = [f.strip() for f in re.split(r"\.\.\.|…", quote) if f.strip()]
    body = normalize_ws(text)
    return bool(fragments) and all(normalize_ws(f) in body for f in fragments)


def canonical_hash(value) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_spec(spec) -> list[str]:
    errors = []
    if not isinstance(spec, dict):
        return ["spec must be an object"]
    if spec.get("schema") != "ustye.spec.v1":
        errors.append("spec.schema must be 'ustye.spec.v1'")
    if not isinstance(spec.get("case_id"), str) or not spec["case_id"].strip():
        errors.append("spec.case_id must be a non-empty string")
    checks = spec.get("checks")
    if not isinstance(checks, list) or not checks:
        return errors + ["spec.checks must be a non-empty array"]
    seen = set()
    for i, c in enumerate(checks):
        at = f"spec.checks[{i}]"
        if not isinstance(c, dict):
            errors.append(f"{at} must be an object")
            continue
        cid = c.get("id")
        if not isinstance(cid, str) or not cid.strip():
            errors.append(f"{at}.id must be non-empty")
        elif cid in seen:
            errors.append(f"duplicate check id: {cid}")
        else:
            seen.add(cid)
        if c.get("view") not in VIEWS:
            errors.append(f"{at}.view must be one of {VIEWS}")
        kind = c.get("kind")
        if kind not in KIND_OPS:
            errors.append(f"{at}.kind must be one of {sorted(KIND_OPS)}")
            continue
        if c.get("op") not in KIND_OPS[kind]:
            errors.append(f"{at}.op is not valid for {kind}")
        expected = c.get("expected")
        if kind == "count" and (not isinstance(expected, int) or isinstance(expected, bool)):
            errors.append(f"{at}.expected must be an integer for count")
        elif kind == "bool" and not isinstance(expected, bool):
            errors.append(f"{at}.expected must be a boolean for bool")
        elif kind == "enum" and not isinstance(expected, str):
            # Lists are accepted only for op=in, checked below.
            if not (c.get("op") == "in" and isinstance(expected, list) and all(isinstance(x, str) for x in expected)):
                errors.append(f"{at}.expected must be a string (or string list for op=in) for enum")
        if c.get("severity") not in {"blocking", "advisory"}:
            errors.append(f"{at}.severity must be blocking or advisory")
        if c.get("change_class") not in ALLOWED_CLASSES:
            errors.append(f"{at}.change_class must be one of {sorted(ALLOWED_CLASSES)}")
        p = c.get("priority")
        if not isinstance(p, int) or isinstance(p, bool) or not (1 <= p <= 5):
            errors.append(f"{at}.priority must be an integer from 1 to 5")
        if c.get("missing_policy", "ask") not in {"ask", "note"}:
            errors.append(f"{at}.missing_policy must be ask or note")
        if c.get("gap_remedy", "recheck") not in {"recheck", "camera"}:
            errors.append(f"{at}.gap_remedy must be recheck or camera")
        if not isinstance(c.get("label_ru"), str) or not c["label_ru"].strip():
            errors.append(f"{at}.label_ru is required")
        if not isinstance(c.get("source_quote"), str) or not c["source_quote"].strip():
            errors.append(f"{at}.source_quote is required for traceability")
        if c.get("severity") == "blocking":
            if not isinstance(c.get("question_en"), str) or not c["question_en"].strip():
                errors.append(f"{at}.question_en is required for a blocking check")
            if c.get("change_class") == "local" and (
                not isinstance(c.get("fix_en"), str) or not c["fix_en"].strip()
            ):
                errors.append(f"{at}.fix_en is required for a blocking local edit")
    return errors


def validate_evidence(spec, evidence) -> list[str]:
    errors = []
    if not isinstance(evidence, dict):
        return ["evidence must be an object"]
    if evidence.get("schema") != "ustye.evidence.v1":
        errors.append("evidence.schema must be 'ustye.evidence.v1'")
    if evidence.get("case_id") != spec.get("case_id"):
        errors.append("evidence.case_id must equal spec.case_id")
    if evidence.get("mode") not in ALLOWED_MODES:
        errors.append(f"evidence.mode must be one of {sorted(ALLOWED_MODES)}")
    views = evidence.get("views")
    if not isinstance(views, dict):
        return errors + ["evidence.views must be an object"]
    checks = {c["id"]: c for c in spec.get("checks", []) if isinstance(c, dict) and isinstance(c.get("id"), str)}
    spec_views = {c.get("view") for c in checks.values()}
    if not spec_views.issubset(set(views)):
        errors.append(f"evidence.views keys {sorted(views)} must include spec views {sorted(spec_views)}")
    for view, view_data in views.items():
        at = f"evidence.views.{view}"
        if view not in VIEWS:
            errors.append(f"{at}: unknown view")
            continue
        if not isinstance(view_data, dict):
            errors.append(f"{at} must be an object")
            continue
        text = view_data.get("text", "")
        if not isinstance(text, str):
            errors.append(f"{at}.text must be a string")
            text = ""
        if evidence.get("mode") == "text_only" and not text.strip():
            errors.append(f"{at}.text must be non-empty in text_only mode")
        claims = view_data.get("claims")
        if not isinstance(claims, list):
            errors.append(f"{at}.claims must be an array")
            continue
        for j, claim in enumerate(claims):
            cat = f"{at}.claims[{j}]"
            if not isinstance(claim, dict):
                errors.append(f"{cat} must be an object")
                continue
            cid = claim.get("check_id")
            check = checks.get(cid)
            if check is None:
                errors.append(f"{cat}: unknown check_id {cid!r}")
                continue
            if check.get("view") != view:
                errors.append(f"{cat}: check {cid} belongs to view {check.get('view')}, not {view}")
            if claim.get("strength") not in ALLOWED_STRENGTH:
                errors.append(f"{cat}.strength must be one of {sorted(ALLOWED_STRENGTH)}")
            if claim.get("visibility") not in ALLOWED_VISIBILITY:
                errors.append(f"{cat}.visibility must be one of {sorted(ALLOWED_VISIBILITY)}")
            quote = claim.get("quote", "")
            if not isinstance(quote, str) or not quote.strip():
                errors.append(f"{cat}.quote must be non-empty")
            elif evidence.get("mode") == "text_only" and not quote_is_grounded(quote, text):
                errors.append(f"{cat}.quote is not grounded in {at}.text: {quote[:80]!r}")
            if "observed" not in claim:
                errors.append(f"{cat}.observed is required")
                continue
            obs = claim["observed"]
            kind = check.get("kind")
            if kind == "count" and (not isinstance(obs, int) or isinstance(obs, bool)):
                errors.append(f"{cat}.observed must be integer for count")
            elif kind == "bool" and not isinstance(obs, bool):
                errors.append(f"{cat}.observed must be boolean for bool")
            elif kind == "enum" and not isinstance(obs, str):
                errors.append(f"{cat}.observed must be string for enum")
    return errors


def compare_observed(check, observed) -> bool:
    op = check["op"]
    expected = check["expected"]
    if op == "eq":
        return observed == expected
    if op == "is":
        return observed is expected
    if op == "in":
        allowed = expected if isinstance(expected, list) else [expected]
        return observed in allowed
    if op == "ge":
        return observed >= expected
    if op == "le":
        return observed <= expected
    raise ValueError(f"unsupported op: {op}")


def _evidence_record(claim, satisfied: bool) -> dict:
    rec = {"observed": claim["observed"], "quote": claim["quote"],
           "satisfies": satisfied, "strength": claim["strength"],
           "visibility": claim["visibility"]}
    return rec


def _make_camera_plan(unknowns, *, camera_only=False):
    gaps = unknowns if not camera_only else [u for u in unknowns if u.get("gap_remedy") == "camera"]
    if not gaps:
        return None
    by_view = {}
    for gap in gaps:
        by_view.setdefault(gap["view"], []).append(gap)
    instructions = []
    for view in sorted(by_view, key=VIEWS.index):
        for gap in sorted(by_view[view], key=lambda u: (u["priority"], u["check_id"])):
            instructions.append(
                gap.get("camera_hint")
                or f"Capture a clear, uncropped {VIEW_NAMES[view]} view that can reveal {gap['label_ru']}."
            )
    return {
        "views_to_capture": sorted(by_view, key=VIEWS.index),
        "reason_check_ids": sorted({u["check_id"] for u in gaps}),
        "instructions": instructions,
    }


def _make_local_prompt(spec, target_view, findings):
    target_findings = sorted(
        [f for f in findings if f["view"] == target_view],
        key=lambda f: (f["priority"], f["check_id"]),
    )
    instructions = [f.get("fix_en") or f"Correct the failed check {f['check_id']}." for f in target_findings]
    preserve = spec.get("preserve_en") or (
        "the original silhouette, camera angle, framing, lighting, material, brushwork and background"
    )
    return (
        f"Edit only the {VIEW_NAMES[target_view]} view. "
        + " ".join(x.strip().rstrip(".") + "." for x in instructions)
        + " Preserve " + preserve.strip().rstrip(".") + ". "
        + "Do not change any other view or any unrelated detail. "
        + "Return a single image with a plain black background."
    )


def _history_ints(history):
    def n(name, default=0):
        value = history.get(name, default)
        return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else default

    counts = history.get("local_edit_counts", {})
    counts = counts if isinstance(counts, dict) else {}
    return {
        "attempt": n("attempt"),
        "total_local_edits": n("total_local_edits"),
        "total_rebuilds": n("total_rebuilds"),
        "recheck_rounds": n("recheck_rounds"),
        "camera_rounds": n("camera_rounds"),
        "local_edit_counts": counts,
    }


def _apply_history(rule_action, target_view, unknowns, history):
    """Escalate instead of blindly repeating an ineffective or over-budget action."""
    if not isinstance(history, dict) or not history:
        return rule_action, target_view, None, None
    h = _history_ints(history)
    last_action = history.get("last_action")
    last_target = history.get("last_target_view")
    last_unchanged = bool(history.get("unchanged_after_last_edit"))
    last_result = history.get("last_result")
    local_counts = h["local_edit_counts"]
    prior_local = local_counts.get(target_view, 0) if target_view else 0
    if not isinstance(prior_local, int) or isinstance(prior_local, bool):
        prior_local = 0

    def stop(reason, detail):
        return "STOP_HUMAN", None, reason, detail

    if rule_action != "ACCEPT" and last_result == "regressed":
        return stop("regression_after_edit", "The last observation showed a new contradiction; do not continue automatically.")
    if rule_action != "ACCEPT" and h["attempt"] >= BUDGET_DEFAULTS["max_attempts"]:
        return stop("attempt_budget_exhausted", "Three completed review/intervention rounds did not close the decision.")

    if rule_action == "FIX_LOCAL":
        if last_unchanged and last_action == "FIX_LOCAL" and last_target == target_view:
            return stop("previous_local_edit_ineffective",
                        f"A previous local edit of {target_view} left a contradiction unresolved; do not repeat it.")
        if prior_local >= BUDGET_DEFAULTS["max_local_edits_per_object"]:
            return stop("local_edit_budget_exhausted",
                        f"{target_view} already received the allowed local edits without a clean recheck.")
        if h["total_local_edits"] >= BUDGET_DEFAULTS["max_local_edits_per_object"]:
            return stop("local_edit_budget_exhausted", "The object-level local-edit budget is exhausted.")
    elif rule_action == "REBUILD":
        if h["total_rebuilds"] >= BUDGET_DEFAULTS["max_rebuilds_per_object"]:
            return stop("rebuild_budget_exhausted", "The single rebuild budget has already been used.")
        if last_unchanged and last_action == "REBUILD":
            return stop("previous_rebuild_ineffective", "The previous rebuild did not clear the structural contradiction.")
    elif rule_action == "RECHECK":
        if h["recheck_rounds"] >= BUDGET_DEFAULTS["max_recheck_rounds"]:
            return "CAMERAS", None, "recheck_budget_exhausted", "Two text rechecks did not resolve the gap; request a decisive camera view."
    elif rule_action == "CAMERAS":
        if h["camera_rounds"] >= BUDGET_DEFAULTS["max_camera_rounds"]:
            return stop("camera_budget_exhausted", "A camera round was already used; a human must resolve the remaining ambiguity.")
    return rule_action, target_view, None, None


def evaluate(spec, evidence, history=None) -> dict:
    """Validate and evaluate one spec/evidence pair. No reference labels are read."""
    spec_errors = validate_spec(spec)
    if not spec_errors:
        evidence_errors = validate_evidence(spec, evidence)
        spec_errors += evidence_errors
    if spec_errors:
        raise ValidationError(spec_errors)

    checks_by_view = defaultdict(list)
    for check in spec["checks"]:
        checks_by_view[check["view"]].append(check)

    views_out = {}
    states = {}
    findings = []
    unknowns = []
    notes = []

    for view in VIEWS:
        if not checks_by_view.get(view):
            continue
        claims_by_check = defaultdict(list)
        for claim in evidence["views"][view]["claims"]:
            claims_by_check[claim["check_id"]].append(claim)
        statuses = {}
        for check in sorted(checks_by_view[view], key=lambda c: (c["priority"], c["id"])):
            cid = check["id"]
            claims = claims_by_check.get(cid, [])
            direct = [c for c in claims if c["strength"] == "direct" and c["visibility"] == "visible"]
            strength = check["severity"]
            if not direct:
                if strength == "advisory":
                    state = "not_described"
                    notes.append({
                        "check_id": cid, "view": view, "kind": "advisory_not_described",
                        "label_ru": check["label_ru"],
                        "severity": strength,
                    })
                elif check.get("missing_policy", "ask") == "note":
                    state = "residual_unknown"
                    notes.append({
                        "check_id": cid, "view": view, "kind": "residual_unknown",
                        "label_ru": check["label_ru"],
                        "question_en": check.get("question_en", ""),
                        "policy": "do not regenerate for this alone",
                    })
                else:
                    state = "unknown"
                    unknowns.append({
                        "check_id": cid, "view": view, "kind": "missing_direct_observation",
                        "label_ru": check["label_ru"],
                        "question_en": check.get("question_en", ""),
                        "gap_remedy": check.get("gap_remedy", "recheck"),
                        "camera_hint": check.get("camera_hint", ""),
                        "priority": check["priority"],
                        "change_class": check["change_class"],
                    })
            else:
                evaluated = [compare_observed(check, c["observed"]) for c in direct]
                records = [_evidence_record(c, ok) for c, ok in zip(direct, evaluated)]
                if all(evaluated):
                    state = "supported"
                elif not any(evaluated):
                    if strength == "advisory":
                        state = "advisory_mismatch"
                        first = direct[0]
                        notes.append({
                            "check_id": cid, "view": view, "kind": "advisory_mismatch",
                            "label_ru": check["label_ru"], "expected": check["expected"],
                            "observed": first["observed"], "quote": first["quote"],
                            "source_quote": check.get("source_quote", ""),
                            "policy": "record as note; do not regenerate for this alone",
                        })
                    else:
                        state = "contradicted"
                        first = direct[0]
                        finding = {
                            "check_id": cid, "view": view,
                            "label_ru": check["label_ru"],
                            "expected": check["expected"], "observed": first["observed"],
                            "quote": first["quote"], "evidence": records,
                            "source_quote": check.get("source_quote", ""),
                            "severity": strength, "change_class": check["change_class"],
                            "priority": check["priority"],
                        }
                        if check.get("fix_en"):
                            finding["fix_en"] = check["fix_en"]
                        findings.append(finding)
                else:
                    state = "ambiguous"
                    unknowns.append({
                        "check_id": cid, "view": view, "kind": "conflicting_visible_claims",
                        "label_ru": check["label_ru"],
                        "question_en": check.get("question_en", ""),
                        "gap_remedy": "recheck",
                        "camera_hint": check.get("camera_hint", ""),
                        "priority": check["priority"],
                        "change_class": check["change_class"],
                        "evidence": records,
                    })
            statuses[cid] = {
                "state": state, "severity": strength,
                "change_class": check["change_class"], "priority": check["priority"],
            }

        if any(f["view"] == view for f in findings):
            verdict = "X"
        elif any(u["view"] == view for u in unknowns):
            verdict = "U"
        else:
            verdict = "P"
        states[view] = verdict
        views_out[view] = {
            "verdict": verdict,
            "checks": {cid: statuses[cid]["state"] for cid in sorted(statuses)},
            "n_checks": len(statuses),
            "n_supported": sum(1 for x in statuses.values() if x["state"] == "supported"),
            "n_residual": sum(
                1 for x in statuses.values()
                if x["state"] in {"residual_unknown", "not_described", "advisory_mismatch"}
            ),
        }

    # Route the rule action.  A structural contradiction is the only reason to
    # rebuild; a local contradiction is a proposal for one masked Klein edit.
    fail_views = [v for v in VIEWS if states.get(v) == "X"]
    unknown_views = [v for v in VIEWS if states.get(v) == "U"]
    rule_action, rule_target = "ACCEPT", None
    if fail_views:
        structural = [f for f in findings if f["change_class"] in STRUCTURAL_CLASSES]
        if structural:
            rule_action = "REBUILD"
        else:
            rule_action = "FIX_LOCAL"
            rule_target = min(
                fail_views,
                key=lambda v: (min(f["priority"] for f in findings if f["view"] == v), VIEWS.index(v)),
            )
    elif unknown_views:
        rule_action = "CAMERAS" if any(u.get("gap_remedy") == "camera" for u in unknowns) else "RECHECK"

    action, target_view, escalation_reason, escalation_detail = _apply_history(
        rule_action, rule_target, unknowns, history
    )
    prompt_klein = None
    rebuild_brief = None
    next_queries = []
    camera_plan = None
    if action == "FIX_LOCAL":
        prompt_klein = _make_local_prompt(spec, target_view, findings)
    elif action == "REBUILD":
        rebuild_brief = spec.get("rebuild_brief_en") or (
            "Regenerate the full F/L/B/R view set from the original artist brief. "
            "Use one consistent object in all views, then rerun the same checks."
        )
    elif action == "RECHECK":
        next_queries = [
            {"view": u["view"], "check_id": u["check_id"],
             "question_en": u["question_en"] or
             f"Report the observed value for {u['check_id']}, or UNKNOWN if it cannot be seen."}
            for u in sorted(unknowns, key=lambda u: (VIEWS.index(u["view"]), u["priority"]))
        ]
    elif action == "CAMERAS":
        camera_plan = _make_camera_plan(
            unknowns, camera_only=(rule_action == "CAMERAS")
        )

    # Other questionable views stay visible as notes/unknowns but do not create
    # an additional generation command.
    result = {
        "schema": "ustye.decision.v1",
        "case_id": spec["case_id"],
        "mode": evidence.get("mode", "text_only"),
        "sources": evidence.get("sources", []),
        "controller_version": CONTROLLER_VERSION,
        "spec_sha256": canonical_hash(spec),
        "evidence_sha256": canonical_hash(evidence),
        "verdicts": states,
        "views": views_out,
        "verdict_semantics": "P = no confirmed blocking defect (residual notes may remain); X = confirmed blocking contradiction; U = unresolved blocking ambiguity/gap.",
        "action": action,
        "target_view": target_view,
        "rule_action": rule_action,
        "rule_target_view": rule_target,
        "fail_views": fail_views,
        "remaining_fail_views": (
            [v for v in fail_views if v != target_view] if action == "FIX_LOCAL" else fail_views
        ),
        "escalation": None if escalation_reason is None else {
            "reason": escalation_reason, "detail": escalation_detail,
        },
        "findings": sorted(findings, key=lambda f: (VIEWS.index(f["view"]), f["priority"], f["check_id"])),
        "unknowns": unknowns,
        "notes": notes,
        "next_queries": next_queries,
        "camera_plan": camera_plan,
        "prompt_klein": prompt_klein,
        "rebuild_brief_en": rebuild_brief,
        "budget": {"defaults": BUDGET_DEFAULTS, "history": history or {}},
        "limits": {
            "write_authorization": False,
            "project_mutation_allowed": False,
            "generation_is_only_a_proposal": True,
            "requires_operator_approval": True,
            "scope": "text/evidence review checkpoint only; no project, generator, or Blender write",
        },
        "assumptions": [
            "Claims are honest normalizations of the supplied observations; quote grounding only proves that words occur, not that the perception is right.",
            "Absence of a mention is not treated as absence of the feature.",
            "A contradiction is not a repair; post-edit observation and the same spec are required.",
        ],
    }
    return result


def evaluate_checked(spec, evidence, history=None) -> dict:
    """Compatibility alias for callers that want validation built in."""
    return evaluate(spec, evidence, history)


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    ev = sub.add_parser("evaluate", help="validate and evaluate a spec/evidence pair")
    ev.add_argument("--spec", required=True)
    ev.add_argument("--evidence", required=True)
    ev.add_argument("--history", help="optional JSON attempt ledger for escalation/budget rules")
    ev.add_argument("--out")
    ev.add_argument("--pretty", action="store_true")
    args = parser.parse_args(argv)
    try:
        history = load_json(args.history) if args.history else None
        result = evaluate(load_json(args.spec), load_json(args.evidence), history=history)
    except ValidationError as exc:
        print(json.dumps({"ok": False, "errors": exc.errors}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2
    text = json.dumps(result, ensure_ascii=False, indent=2 if args.pretty or args.out else None)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"decision written: {args.out} ({result['action']}; {result['verdicts']})")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
