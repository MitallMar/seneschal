#!/usr/bin/env python3
"""Self-test on the open training material only.  Not a blind exam."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import ustye_controller as uc  # noqa: E402


def label_metrics(pairs):
    """pairs: iterable of (pred, ref) where ref is P or X, pred may be P/X/U/?."""
    pairs = list(pairs)
    counts = {"pairs": len(pairs), "exact": 0, "tp": 0, "tn": 0, "fp": 0,
              "fn": 0, "u_on_x": 0, "u_on_p": 0, "false_alarm_on_p": 0,
              "unresolved_on_x": 0}
    for pred, ref in pairs:
        if pred == ref:
            counts["exact"] += 1
        if ref == "X":
            if pred == "X":
                counts["tp"] += 1
            elif pred in ("U", "?"):
                counts["u_on_x"] += 1
            else:
                counts["fn"] += 1
        elif ref == "P":
            if pred == "P":
                counts["tn"] += 1
            elif pred in ("U", "?"):
                counts["u_on_p"] += 1
            else:
                counts["fp"] += 1
                counts["false_alarm_on_p"] += 1
    x_total = counts["tp"] + counts["fn"] + counts["u_on_x"]
    p_total = counts["tn"] + counts["fp"] + counts["u_on_p"]
    counts["x_labels"] = x_total
    counts["p_labels"] = p_total
    counts["recall_strict"] = round(counts["tp"] / x_total, 4) if x_total else None
    counts["sensitivity_with_unknown_not_missed"] = round(
        (counts["tp"] + counts["u_on_x"]) / x_total, 4) if x_total else None
    counts["specificity_strict"] = round(counts["tn"] / p_total, 4) if p_total else None
    counts["false_alarm_rate_on_p"] = round(counts["fp"] / p_total, 4) if p_total else None
    counts["precision"] = round(counts["tp"] / (counts["tp"] + counts["fp"]), 4) if (counts["tp"] + counts["fp"]) else None
    counts["exact_rate"] = round(counts["exact"] / len(pairs), 4) if pairs else None
    return counts


def main():
    started = time.perf_counter()
    fixture = json.loads((ROOT / "bench" / "fixtures.json").read_text(encoding="utf-8"))
    out_cases = []
    for case in fixture["cases"]:
        result = uc.evaluate(case["spec"], case["evidence"])
        pred = {}
        ref = case["reference"]["per_view"]
        old = case["baseline_old"]["per_view"]
        for view in ref:
            pred[view] = result["verdicts"].get(view, "?")
        out_cases.append({
            "case_id": case["case_id"], "suite": case["suite"],
            "predicted": pred, "reference": ref, "old": old,
            "action": result["action"], "target_view": result["target_view"],
            "findings": [f["check_id"] for f in result["findings"]],
            "unknowns": [u["check_id"] for u in result["unknowns"]],
            "notes": [n["kind"] + ":" + n["check_id"] for n in result["notes"]],
        })

    suites = {}
    for suite in ("five", "earlier_back"):
        selected = [c for c in out_cases if c["suite"] == suite]
        pairs_new, pairs_old = [], []
        for c in selected:
            for v in c["reference"]:
                pairs_new.append((c["predicted"][v], c["reference"][v]))
                pairs_old.append((c["old"].get(v, "?"), c["reference"][v]))
        suites[suite] = {
            "new_controller": label_metrics(pairs_new),
            "old_grades_in_training": label_metrics(pairs_old),
            "disagreements_with_reference": [
                {"case_id": c["case_id"], "view": v,
                 "predicted": c["predicted"][v], "reference": c["reference"][v],
                 "old": c["old"].get(v, "?")}
                for c in selected for v in c["reference"]
                if c["predicted"][v] != c["reference"][v]
            ],
        }

    five = [c for c in fixture["cases"] if c["suite"] == "five"]
    token_agreement = []
    for c, o in zip(five, [x for x in out_cases if x["suite"] == "five"]):
        predicted_token = o["target_view"] if o["action"] == "FIX_LOCAL" else o["action"]
        token_agreement.append({
            "case_id": c["case_id"], "predicted": predicted_token,
            "codex_field": c["reference"]["codex_target_or_action"],
            "old_field": c["baseline_old"]["target_or_action"],
            "match": predicted_token == c["reference"]["codex_target_or_action"],
            "old_match": c["baseline_old"]["target_or_action"] == c["reference"]["codex_target_or_action"],
        })
    # Keep the fixture order aligned with out_cases (both are built in the same order).
    five_out = [x for x in out_cases if x["suite"] == "five"]
    token_agreement = []
    for c, o in zip(five, five_out):
        predicted_token = o["target_view"] if o["action"] == "FIX_LOCAL" else o["action"]
        token_agreement.append({
            "case_id": c["case_id"], "predicted": predicted_token,
            "codex_field": c["reference"]["codex_target_or_action"],
            "old_field": c["baseline_old"]["target_or_action"],
            "match": predicted_token == c["reference"]["codex_target_or_action"],
            "old_match": c["baseline_old"]["target_or_action"] == c["reference"]["codex_target_or_action"],
        })
    summary = {
        "schema": "ustye.selftest.v1",
        "data_kind": "open_training_only_not_exam",
        "controller_version": uc.CONTROLLER_VERSION,
        "training_sha256": fixture["training_sha256"],
        "dataset_counts": fixture["counts"],
        "runtime_seconds": round(time.perf_counter() - started, 6),
        "suites": suites,
        "action_target_field": {
            "matches": sum(x["match"] for x in token_agreement),
            "old_matches": sum(x["old_match"] for x in token_agreement),
            "total": len(token_agreement),
            "note": "Comparison is only to the training field codex[2]; that field mixes a view target and REBUILD, so it is not a clean measure of intervention success.",
            "rows": token_agreement,
        },
        "cases": out_cases,
        "limitations": [
            "All 13 objects and 52 observations are from the open training set; they are not held-out data.",
            "Specs and evidence claims were normalized by the author from that same training set; extraction quality from fresh raw text is not measured.",
            "References are partly subjective training grades; disagreement can be a reference miss or a method error.",
            "Earlier cases are scored only on the back view because back_key labels only that view.",
            "Runtime is local Python time, not provider or generation cost.",
        ],
    }
    dest = ROOT / "bench" / "selftest_results.json"
    dest.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"controller {uc.CONTROLLER_VERSION}; open-training self-test only; runtime {summary['runtime_seconds']}s")
    for name, data in suites.items():
        for who in ("new_controller", "old_grades_in_training"):
            m = data[who]
            print(f"{name:12s} {who:24s} exact {m['exact']}/{m['pairs']} "
                  f"TP={m['tp']} FP={m['fp']} FN={m['fn']} U_on_X={m['u_on_x']} U_on_P={m['u_on_p']}")
    print(f"target/action field matches: new {summary['action_target_field']['matches']}/5; old {summary['action_target_field']['old_matches']}/5")
    for case in out_cases:
        diff = {v: (case['predicted'][v], case['reference'][v]) for v in case['reference'] if case['predicted'][v] != case['reference'][v]}
        if diff:
            print("disagreement", case["case_id"], diff, "action", case["action"])
    print("written", dest.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
