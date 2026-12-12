"""Summarize manually evidenced checks. Does not infer that a skill was read."""

import argparse
import json
from collections import Counter
from pathlib import Path


def summarize(plan, folder):
    required = plan["checks"]
    if (
        not isinstance(required, list)
        or not required
        or not all(isinstance(k, str) and k.strip() for k in required)
        or len(set(required)) != len(required)
    ):
        raise ValueError("Provide unique check IDs")
    totals = Counter()
    runs = {}
    for run in plan["runs"]:
        name = run["id"]
        events = run["observations"]
        if (
            not isinstance(name, str)
            or not name.strip()
            or name in runs
            or not isinstance(events, dict)
            or set(events) - set(required)
        ):
            raise ValueError("Invalid run or unknown check")
        statuses = {}
        for key in required:
            item = events.get(key, {"status": "unknown"})
            status = item["status"]
            if status not in ("pass", "fail", "na", "unknown"):
                raise ValueError(status)
            if status != "unknown" and not item.get("note", "").strip():
                raise ValueError(f"{name}/{key}: missing note")
            if status in ("pass", "fail"):
                file = (folder / item["evidence"]).resolve()
                if (
                    not file.is_relative_to(folder)
                    or not file.is_file()
                    or file.stat().st_size == 0
                ):
                    raise ValueError(f"{name}/{key}: missing local evidence")
            statuses[key] = status
            totals[status] += 1
        runs[name] = statuses
    if not runs:
        raise ValueError("Empty run list")
    observed = totals["pass"] + totals["fail"]
    applicable = observed + totals["unknown"]
    return {
        "runs": runs,
        "totals": dict(totals),
        "observed_fraction": observed / applicable if applicable else None,
        "passed_among_observed": totals["pass"] / observed if observed else None,
        "complete": bool(
            observed
            and not totals["fail"]
            and not totals["unknown"]
            and all("pass" in row.values() for row in runs.values())
        ),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan", type=Path)
    p = cli.parse_args().plan.resolve(strict=True)
    out = summarize(json.loads(p.read_text(encoding="utf-8-sig")), p.parent)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    raise SystemExit(0 if out["complete"] else 1)
