"""Aggregate actual offline test result files into bridge-report.json.

Run: python final/tests/build-report.py --job-root <job-result-root>
Writes both <job-root>/bridge-report.json and <final>/bridge-report.json.
The live SDK/model vision check is deliberately a single skipped entry: this
job did not start a real bridge, agent, SDK call, model, or network connection.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FINAL = HERE.parent

SOURCES = (
    "fixture-results.json",
    "executor-results.json",
    "integration-results.json",
    "powershell-static-results.json",
    "artifact-results.json",
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--job-root", default=str(FINAL.parent))
    args = parser.parse_args()
    job_root = Path(args.job_root).resolve()
    results_dir = HERE / "results"
    tests: list[dict[str, str]] = []
    seen = set()
    for name in SOURCES:
        path = results_dir / name
        if not path.exists():
            raise SystemExit(f"missing test result file: {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data.get("tests", []):
            test_name = str(item["name"])
            if test_name in seen:
                raise SystemExit(f"duplicate test name: {test_name}")
            seen.add(test_name)
            tests.append({
                "name": test_name,
                "status": item["status"],
                "details": str(item.get("details", ""))[:1200],
            })
    tests.append({
        "name": "live_isolated_dsh_sdk_model_vision",
        "status": "skipped",
        "details": (
            "Not run: this job forbids starting the real bridge, agents, SDK/network/model calls. "
            "All passed vision checks use an offline context and Pillow-validating attachment double, not the real DSH SDK or a model. "
            "Actual SDK/model vision remains unverified; see REPORT.md live-test plan."
        ),
    })
    passed = sum(item["status"] == "passed" for item in tests)
    failed = sum(item["status"] in ("failed", "error") for item in tests)
    skipped = sum(item["status"] == "skipped" for item in tests)
    summary = (
        f"Bridge vision 1.2.1 offline candidate: {passed} passed, {failed} failed, {skipped} skipped; "
        "explicit -Vision client-queue-worker path validated with Pillow-valid PNG/JPEG and offline doubles only; "
        "real DSH SDK/model vision remains unverified."
    )
    report = {"summary": summary, "tests": tests}
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    for target in (job_root / "bridge-report.json", FINAL / "bridge-report.json"):
        target.write_text(text, encoding="utf-8")
    aggregate = {"total": len(tests), "passed": passed, "failed": failed, "skipped": skipped, "tests": tests}
    (results_dir / "aggregate-results.json").write_text(json.dumps(aggregate, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"total": len(tests), "passed": passed, "failed": failed, "skipped": skipped}, ensure_ascii=False))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
