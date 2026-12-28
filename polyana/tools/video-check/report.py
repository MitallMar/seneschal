"""Verify the comparison and rebuild the local report from retained measurements."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench import HERE, RESULTS, RUNS, digest, need, read

CASES = [
    "control",
    "drop",
    "append",
    "cut_swap",
    "motion_swap",
    "near_swap",
    "repeat",
    "empty_panel",
]


def summarize(label):
    tag = "two" if label == "family01" else "one"
    old = read(RESULTS / f"{label}-legacy-{tag}.json")
    new = read(RESULTS / f"{label}-shared-two.json")
    test = read(RESULTS / f"{label}-challenge-final.json")
    manifest = read(RESULTS / f"{label}-files.json")
    # Only the exact CLI revision adding local statistics may replay the earlier archive.
    source = HERE / "video.py"
    methods = {digest(source)}
    if (
        hashlib.sha256(source.read_text(encoding="utf-8").encode()).hexdigest()
        == "58bc274e1d275ed182f70b171556f73214ec476522e604d99c7d30728085ac9d"
    ):
        methods.add("9f5ab46a769859f47c8cbc3bcea22bacccd08875500f803142f3ff9714262036")
    need(test["method"] == new["script"] and new["script"] in methods, "method changed")
    need(manifest["source/check_video.py"] == old["script"], "wrong legacy version")
    need(
        old["archive_equal"]
        and new["archive_equal"]
        and old["report"] == new["report"],
        "clean pass mismatch",
    )
    frames = new["report"]["files"]
    need(
        frames == sum(key.endswith(".jpg") for key in manifest), "missing source files"
    )
    need(
        all(new["report"][str(w)]["frames"] == frames for w in [3840, 1920]),
        "frame count",
    )
    rows = test["rows"]
    need(
        [(r["width"], r["case"]) for r in rows]
        == [(w, name) for w in (3840, 1920) for name in CASES],
        "unexpected challenge list",
    )
    for row in rows:
        row["identical"] = False
        if row["case"].endswith("_swap") or row["case"] == "repeat":
            first = row["at"] - int(row["case"] == "repeat")
            pair = [
                manifest[f"50-trials/{label}/frames/{i:05d}.jpg"]
                for i in [first, first + 1]
            ]
            row["identical"] = pair[0] == pair[1]
        if row["case"] == "control":
            need(
                row["old"] is None and row["new"] is None and row["at"] is None,
                "false positive",
            )
        else:
            need(type(row["at"]) is int and 0 <= row["at"] < frames, "invalid index")
            need(row["old"] is None or row["new"] is not None, "lost detection")
        if "mae" in row and row["reason"] == "adjacent swap":
            need(
                all(
                    a - b > 0.1
                    for a, b in zip(row["mae"], row["restored"], strict=True)
                ),
                "ambiguous swap",
            )

    def metrics(record):
        return {
            "seconds": round(record["seconds"], 2),
            "peak_mib": round(record["job_peak"] / 2**20, 2)
            if record.get("job_peak")
            else None,
            "python_mib": round(record["python_peak"] / 2**20, 2),
        }

    return {
        "label": label,
        "method": new["script"],
        "title": RUNS[label][1],
        "frames": frames,
        "held": label in ("turns02", "combo02"),
        "old": metrics(old),
        "new": metrics(new),
        "rows": rows,
    }


def results(data):
    rows = [row for item in data for row in item["rows"] if row["case"] != "control"]
    summary = {
        "frames": sum(c["frames"] for c in data),
        "trials": len(rows),
        "identical_pairs": sum(r["identical"] for r in rows) // 2,
    }
    for key in ["old", "new"]:
        summary[key] = {
            "hits": sum(r[key] is not None for r in rows),
            "exact": sum(r[key] == r["at"] for r in rows),
            "paired_exact": sum(
                all(r[key] == r["at"] for r in item["rows"] if r["case"] == case)
                for item in data
                for case in CASES[1:]
            ),
            "distinct_hits": sum(
                all(
                    r[key] is not None and not r["identical"]
                    for r in item["rows"]
                    if r["case"] == case
                )
                for item in data
                for case in CASES[1:]
            ),
            "miss": dict(Counter(r["case"] for r in rows if r[key] is None)),
            "seconds": round(sum(c[key]["seconds"] for c in data), 2),
            "paired_hits": sum(
                all(r[key] is not None for r in item["rows"] if r["case"] == case)
                for item in data
                for case in CASES[1:]
            ),
        }
    return summary


if __name__ == "__main__":
    data = [summarize(label) for label in RUNS]
    need(len({r["method"] for r in data}) == 1, "mixed releases")
    payload = {"data": data, "all": results(data), "held": results(data[2:])}
    print(
        json.dumps(
            {k: v for k, v in payload.items() if k != "data"},
            ensure_ascii=False,
            indent=2,
        )
    )
    raw = json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2)
    html = (HERE / "page.html").read_text(encoding="utf-8")
    need(html.count("/*RESULTS*/") == 1, "template")
    for filename, content in [
        ("summary.json", raw),
        ("index.html", html.replace("/*RESULTS*/", raw.replace("<", r"\u003c"))),
    ]:
        path = RESULTS / filename
        need(path.resolve() == path, "redirected output")
        path.write_text(content, encoding="utf-8")
