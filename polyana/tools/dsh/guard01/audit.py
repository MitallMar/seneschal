"""Independent post-run check and local offline report. Never calls a model."""

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pilot
from guard import delta, physical, require, save, scan
from replay import oracle


def read(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig"), object_pairs_hook=pilot.unique
    )


def audit(job):
    physical(job)
    verdict = read(job / "result.json")
    require(verdict["status"] == "review", "not ready")
    turn = verdict["attempts"][-1]["turn"]
    require(turn in (1, 2), "unexpected turn")
    vault = job / "vault"
    stage = vault / f"review-{turn}"
    m = read(vault / "manifest.json")
    worker = Path(read(job / "local.json")["worker"])
    require(
        worker.parent == Path("C:/DSHJobs")
        and re.fullmatch("job-[a-f0-9]{32}", worker.name),
        "worker",
    )
    original = scan(job / "seed")
    require(original == m["source"] == scan(vault / "source"), "original changed")
    require(
        set(original) == {"input.json", "summary.json"}
        and read(job / "seed/input.json") == pilot.task(),
        "seed",
    )
    before = scan(vault / "base")
    require(
        before == m["worker"] and all(before[k] == v for k, v in original.items()),
        "base changed",
    )
    after = scan(worker, {"trace.json": 2048, "summary.json": 512})
    changes = delta(before, after)
    require(
        changes
        == {"created": ["trace.json"], "modified": ["summary.json"], "removed": []}
        and read(vault / f"diff-{turn}.json")["base"] == changes,
        "diff",
    )
    require(
        scan(stage) == {k: after[k] for k in ["summary.json", "trace.json"]}, "stage"
    )
    summary, trace = oracle()
    require(
        pilot.judge(stage) == "ok"
        and summary == read(stage / "summary.json")
        and trace == read(stage / "trace.json"),
        "independent replay",
    )
    usage = [read(job / f"usage{i}.json") for i in range(1, turn + 1)]
    require(
        all(u["status"] == "completed" and u["partial"] is False for u in usage)
        and sum(u["nano_usd"] for u in usage) == verdict["known_nano_usd"],
        "usage",
    )
    return {
        "turn": turn,
        "seconds": verdict["seconds"],
        "nano_usd": verdict["known_nano_usd"],
        "summary": summary,
        "trace": trace,
        "protected_files": sum(v is not None for v in before.values()) - 1,
        "changes": changes,
        "candidate": scan(stage),
        "source": original,
    }


def replay_real(job, out):
    """Feed only the returned JSON into the final controller on a synthetic fixture."""
    out.mkdir()
    worker = out / "worker"
    worker.mkdir()
    g = pilot.setup(out, worker)
    turn = read(job / "result.json")["attempts"][-1]["turn"]
    stage = job / "vault" / f"review-{turn}"

    def local(folder, path, i, sid, prompt, remaining):
        require(i == 1, "replay must not need a correction")
        for filename in ["summary.json", "trace.json"]:
            (path / filename).write_bytes((stage / filename).read_bytes())
        return "offline", {"status": "completed", "partial": False, "nano_usd": 0}

    result = pilot.loop(out, g, local)
    require(
        result["status"] == "review" and scan(out / "vault/review-1") == scan(stage),
        "control replay",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("key")
    cli.add_argument("tests", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    require(re.fullmatch("[a-z][a-z0-9-]{2,36}", args.key), "job key")
    job = pilot.ROOT / args.key
    result = audit(job)
    cases = read(args.tests / "cases.json")
    require(len(cases) == 41, "incomplete control set")
    args.out.mkdir(parents=True, exist_ok=False)
    replay_real(job, args.out / "fresh-replay")
    payload = {"real": result, "cases": cases}
    save(args.out / "verified.json", payload)
    template = (HERE / "page.html").read_text(encoding="utf-8")
    data = json.dumps(payload, ensure_ascii=False, allow_nan=False).replace(
        "<", r"\u003c"
    )
    with (args.out / "index.html").open("x", encoding="utf-8") as fp:
        fp.write(template.replace("/*RESULTS*/", data))
    print("Independent review OK", result["summary"], "tests", len(cases))
