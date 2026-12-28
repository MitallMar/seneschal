"""Rebuild the local view from the three Blender runs. Does not read models."""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
folder = Path(sys.argv[1])
method = hashlib.sha256((HERE / "integrity.py").read_bytes()).hexdigest()
reports = {}
for label in ["jump", "run", "carrier"]:
    report = json.loads((folder / (label + "-result.json")).read_bytes())
    if (
        report["method"] != method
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
data = json.dumps(reports, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
page = (HERE / "page.html").read_text(encoding="utf-8").replace("/*DATA*/", data)
(folder / "index.html").write_text(page, encoding="utf-8")
