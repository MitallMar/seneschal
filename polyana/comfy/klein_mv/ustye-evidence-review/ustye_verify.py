#!/usr/bin/env python3
"""Compare two controller decisions (before/after an intervention).

This checks whether the targeted defects disappeared and whether new blocking
contradictions or lost confirmations appeared.  It never edits or writes a
project and it does not assume that a new observation is correct.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

FAILED = "contradicted"
SUPPORTED = "supported"


def _iter_checks(decision):
    for view, vd in decision.get("views", {}).items():
        for cid, state in vd.get("checks", {}).items():
            yield view, cid, state


def _label(verification_class):
    return {
        "fixed": "исходное замечание снято прямым подтверждением",
        "still_failed": "исходное замечание всё ещё подтверждено",
        "target_now_unresolved": "исходное замечание не подтверждено заново, но и не опровергнуто",
        "new_regression": "была подтверждённая норма → появилось подтверждённое нарушение",
        "new_defect_from_unknown": "ранее было неизвестно → появилось подтверждённое нарушение",
        "evidence_lost": "было подтверждение → свидетельство стало неизвестным/противоречивым",
        "unknown_to_supported": "неизвестность разрешилась положительно",
        "unknown_to_failed": "неизвестность разрешилась в нарушение",
        "unchanged_supported": "подтверждённая норма сохранена",
        "unchanged_unresolved": "неизвестность сохраняется",
        "unchanged_advisory": "неблокирующее замечание сохраняется",
        "other": "прочее изменение состояния",
    }.get(verification_class, verification_class)


def compare_decisions(before, after):
    if before.get("case_id") != after.get("case_id"):
        raise ValueError("case_id differs between before and after decisions")
    if before.get("spec_sha256") != after.get("spec_sha256"):
        raise ValueError("spec_sha256 differs: compare the edited result with the same frozen spec")
    old = {(v, c): s for v, c, s in _iter_checks(before)}
    new = {(v, c): s for v, c, s in _iter_checks(after)}
    if set(old) != set(new):
        raise ValueError("check sets differ between before and after decisions")

    rows, regressions, new_defects, evidence_losses = [], [], [], []
    target = {f["check_id"] for f in before.get("findings", [])}
    for key in sorted(old, key=lambda k: (("F", "L", "B", "R").index(k[0]) if k[0] in ("F", "L", "B", "R") else 99, k[1])):
        view, cid = key
        a, b = old[key], new[key]
        cls = "other"
        if a == FAILED and b == SUPPORTED:
            cls = "fixed"
        elif a == FAILED and b == FAILED:
            cls = "still_failed"
        elif a == FAILED and b in {"unknown", "ambiguous"}:
            cls = "target_now_unresolved"
        elif a == SUPPORTED and b == FAILED:
            cls = "new_regression"
        elif a != FAILED and b == FAILED:
            cls = "new_defect_from_unknown"
        elif a == SUPPORTED and b in {"unknown", "ambiguous"}:
            cls = "evidence_lost"
        elif a in {"unknown", "ambiguous"} and b == SUPPORTED:
            cls = "unknown_to_supported"
        elif a in {"unknown", "ambiguous"} and b == FAILED:
            cls = "unknown_to_failed"
        elif a == SUPPORTED and b == SUPPORTED:
            cls = "unchanged_supported"
        elif a == b:
            if a in {"unknown", "ambiguous", "residual_unknown"}:
                cls = "unchanged_unresolved"
            elif a in {"advisory_mismatch", "not_described"}:
                cls = "unchanged_advisory"
        row = {"view": view, "check_id": cid, "before": a, "after": b,
               "class": cls, "meaning_ru": _label(cls), "was_baseline_finding": cid in target}
        rows.append(row)
        if cls == "new_regression":
            regressions.append(row)
        elif cls in {"new_defect_from_unknown", "unknown_to_failed"}:
            new_defects.append(row)
        elif cls == "evidence_lost":
            evidence_losses.append(row)

    remaining = [r for r in rows if r["was_baseline_finding"] and r["after"] == FAILED]
    unresolved_target = [r for r in rows if r["was_baseline_finding"] and r["after"] in {"unknown", "ambiguous"}]
    fixed_target = [r for r in rows if r["was_baseline_finding"] and r["after"] == SUPPORTED]
    if regressions:
        outcome = "regressed"
    elif new_defects and not before.get("findings"):
        outcome = "new_defect"
    elif remaining:
        outcome = "still_failed"
    elif before.get("findings") and (unresolved_target or new_defects or evidence_losses):
        outcome = "resolved_with_open_questions"
    elif before.get("findings"):
        outcome = "resolved"
    elif before.get("action") == "ACCEPT" and after.get("action") == "ACCEPT" and not new_defects and not evidence_losses:
        outcome = "no_baseline_contradictions"
    else:
        outcome = "not_decidable"

    if outcome == "resolved":
        recommendation = "VERIFIED_FOR_OPERATOR_NEXT_STEP"
    elif after.get("action") in {"FIX_LOCAL", "REBUILD", "RECHECK", "CAMERAS", "STOP_HUMAN"}:
        recommendation = after["action"]
    else:
        recommendation = "OPERATOR_REVIEW"

    return {
        "schema": "ustye.verify.v1",
        "case_id": before.get("case_id"),
        "spec_sha256": before.get("spec_sha256"),
        "outcome": outcome,
        "recommendation": recommendation,
        "before_action": before.get("action"),
        "after_action": after.get("action"),
        "baseline_findings": sorted(target),
        "baseline_findings_still_confirmed": [r["check_id"] for r in remaining],
        "baseline_findings_fixed": [r["check_id"] for r in fixed_target],
        "baseline_findings_now_unresolved": [r["check_id"] for r in unresolved_target],
        "regressions": regressions,
        "new_confirmed_defects": new_defects,
        "evidence_losses": evidence_losses,
        "rows": rows,
        "limits": {
            "write_authorization": False,
            "project_mutation_allowed": False,
            "requires_operator_approval": True,
            "note": "A repeated observation can itself be wrong. Verification means the frozen evidence protocol now passes, not that the asset is approved for project write.",
        },
    }


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", required=True)
    parser.add_argument("--after", required=True)
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    report = compare_decisions(load_json(args.before), load_json(args.after))
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"verification written: {args.out} ({report['outcome']}; {report['recommendation']})")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
