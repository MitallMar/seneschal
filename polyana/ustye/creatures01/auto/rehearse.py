"""Offline rejection and retry controls. Does not launch dsh or touch the worker profile."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle
from judge import load

def run(root, approved=None):
    root.mkdir(parents=True)
    worker = root/"worker"
    worker.mkdir()
    (worker/"fixed").write_text("protected")
    for example in ("import os", "from math import sqrt\ndef spans(points,on): return open('a')",
                    "from math import sqrt\ndef spans(points,on): return points.__class__"):
        try:
            load(example)
        except ValueError:
            continue
        raise AssertionError("reject capability")
    sessions = []
    def dummy(folder, work, turn, sid, prompt, remaining):
        cycle.require((not sessions and sid is None) or (sessions and sid == "one"), "resume")
        sessions.append(sid)
        if turn == 2 and approved:
            for name in cycle.ALLOWED:
                (worker/name).write_bytes((approved/name).read_bytes())
        return "one", dict(nano_usd=0, partial=False)
    try:
        result = cycle.loop(root, worker, dummy)
        cycle.require(approved and result["attempts"]==2 and result["review"], "retry")
    except RuntimeError as err:
        if approved or str(err) != "attempt limit" or len(sessions) != 3:
            raise
    before = cycle.snapshot(worker)
    (worker/"fixed").write_text("changed")
    try:
        cycle.evaluate(root, worker, {k:v for k,v in before.items() if k not in cycle.ALLOWED}, 99)
    except ValueError as err:
        cycle.require("outside" in str(err), "wrong rejection")
    else:
        raise AssertionError("accepted unexpected file")
    print("offline PASS", len(sessions), "turns, no provider")

if __name__ == "__main__":
    run(*[Path(p).resolve() for p in sys.argv[1:]])
