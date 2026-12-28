"""Rebuild the local view from the three Blender runs. Does not read models."""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
folder = Path(sys.argv[1])
method = hashlib.sha256((HERE / "integrity.py").read_bytes()).hexdigest()
# Preserve the original trial only for the exact CLI revision adding local statistics.
methods = {method}
if (
    hashlib.sha256(
        (HERE / "integrity.py").read_text(encoding="utf-8").encode()
    ).hexdigest()
    == "e1f985d20ae284c42c4c755512c75030ffc95d8d10c6358779e88ddec98ccb6b"
):
    methods.add("d5a2842d1b3fc6a08821530275a5671655de015f3f191b450190bd657d8226f8")
reports = {}
for label in ["jump", "run", "carrier"]:
    report = json.loads((folder / (label + "-result.json")).read_bytes())
    if (
        report["method"] not in methods
        or report["scrub"] != "UNCHANGED"
        or report["real"]["protected_changes"]
    ):
        raise ValueError(f"not a clean run: {label}")
    if label != "carrier" and not (
        report["reference"]["matches"] and report["legacy_same"]
    ):
        raise ValueError(f"check reference: {label}")
    if len(report["cases"]) != (12 if label == "jump" else 10) or any(
        row[2] != "REVIEW" for row in report["cases"]
    ):
        raise ValueError(f"check challenges: {label}")
    reports[label] = report
if len({r["method"] for r in reports.values()}) != 1:
    raise ValueError("mixed releases")
data = json.dumps(reports, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
page = (HERE / "page.html").read_text(encoding="utf-8").replace("/*DATA*/", data)
(folder / "index.html").write_text(page, encoding="utf-8")
