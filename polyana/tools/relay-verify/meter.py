"""Read metrics only from the explicitly supplied local Codex rollouts. No transcripts."""
import argparse
from collections import Counter
import datetime as dt
import json
import os
from pathlib import Path
import re

KEYS = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens", "total_tokens")
def require(test, *msg):
    if not test:
        raise ValueError(msg)

def events(thread):
    require(re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", thread), "invalid reference")
    root = Path(os.environ.get("CODEX_HOME") or Path.home()/".codex")/"sessions"
    date = dt.datetime.fromtimestamp(int(thread.replace("-", "")[:12],16)/1000, dt.timezone.utc)
    found = [f for k in (0,-1,1) for f in (root / (date + dt.timedelta(days=k)).strftime("%Y/%m/%d")).glob(f"rollout-*-{thread}.jsonl")]
    require(len(found) == 1, "unique rollout unavailable")
    with found[0].open(encoding="utf-8") as file:
        for line in file:
            if not any(k in line for k in ('"event_msg"', '"turn_context"')):
                continue
            row = json.loads(line)
            if row["type"] not in ("turn_context", "event_msg"):
                continue
            p = row["payload"]
            if row["type"] == "turn_context":
                yield row["timestamp"], "model", (p.get("model"),p.get("effort"))
            elif p["type"] == "token_count" and p.get("info"):
                yield row["timestamp"], "usage", p["info"]
            elif p["type"] in ("task_started", "task_complete", "turn_aborted"):
                yield row["timestamp"], p["type"], p.get("duration_ms")

def summarize(tid, block=None):
    seen = set()
    rows = []
    start, end = [], []
    windows = set()
    flags = set()
    models = set()
    cum = Counter()
    for ts, what, data in events(tid):
        if what == "model":
            models.add(data)
        elif what == "task_started":
            start.append(ts)
        elif what == "task_complete":
            end.append((ts,data))
        elif what == "turn_aborted":
            raise ValueError("aborted turn")
        elif what == "usage":
            accum = {k:data["total_token_usage"][k] for k in KEYS}
            last = {k:data["last_token_usage"][k] for k in KEYS}
            if accum == cum:
                continue
            cum.update(last)
            require(cum == accum, "cumulative mismatch", ts, cum, accum)
            require(0 <= last["cached_input_tokens"] <= last["input_tokens"], "cache", ts)
            require(last["input_tokens"] + last["output_tokens"] == last["total_tokens"], "sum", ts)
            flags.add(data.get("last_usage_includes_reasoning"))
            windows.add(data["model_context_window"])
            rows.append(dict(at=ts, **last))
    require(rows and start, "no data")
    if block:
        rows = [r for r in rows if block[0] < r["at"] <= block[1]]
        require(rows, "empty window")
        a,b = block
    else:
        require(len(start) == len(end) == 1, "need one complete fresh turn",len(start),len(end))
        a,b = start[0],end[-1][0]
        require(a <= rows[0]["at"] and rows[-1]["at"] <= b, "telemetry ordering")
    delta = (dt.datetime.fromisoformat(b) - dt.datetime.fromisoformat(a)).total_seconds()
    roll = dict(start=a, end=b, elapsed_seconds=delta, duration_ms=None if block else end[-1][1],
                models=sorted(models), window=sorted(windows), includes_reasoning=list(flags),
                usage_records=len(rows), **{k:sum(r[k] for r in rows) for k in KEYS})
    roll["uncached_input_tokens"] = roll["input_tokens"] - roll["cached_input_tokens"]
    return roll, rows

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("id")
    p.add_argument("--interval", nargs=2)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    res, steps = summarize(args.id, args.interval)
    print(json.dumps(res, ensure_ascii=False))
    if args.save:
        args.save.write_text(json.dumps(dict(summary=res, steps=steps), indent=2)+"\n", encoding="utf-8")
