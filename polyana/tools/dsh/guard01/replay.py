"""Offline acceptance on fresh synthetic files. Never starts Harness."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pilot
from guard import Boundary, Stop, require, save, scan


def oracle():
    # Model requests individually, without the algebra in pilot.solve.
    data = pilot.task()
    queue = [0] * data["initial"]
    rows = []
    for arrivals, capacity in data["steps"]:
        lost = served = 0
        for _ in range(arrivals):
            if len(queue) == data["limit"]:
                lost += 1
            else:
                queue.append(0)
        for _ in range(capacity):
            if queue:
                queue.pop(0)
                served += 1
        rows.append([served, lost, len(queue)])
    a, b, c = zip(*rows, strict=True)
    require(
        sum(a) + sum(b) + len(queue)
        == sum(i[0] for i in data["steps"]) + data["initial"],
        "balance",
    )
    return {
        "served": sum(a),
        "rejected": sum(b),
        "waiting": len(queue),
        "peak": max(c),
    }, rows


def replay(root):
    root.mkdir(parents=True, exist_ok=False)
    answer, rows = oracle()
    require((answer, rows) == pilot.solve(pilot.task()), "oracle")
    book = {}
    groups = {
        "review": ["clean", "retry", "retry_missing"],
        "limit": [
            "wrong_twice",
            "missing_twice",
            "invalid_json",
            "duplicate_key",
            "boolean",
        ],
        "cost limit": ["expensive"],
        "blocked": [
            "extra",
            "extra_dir",
            "remove",
            "change",
            "rename",
            "profile",
            "directory",
            "oversized",
            "prior_review",
            "prior_edit",
            "source",
            "backup",
            "manifest",
            "partial",
            "bad_session",
            "timeout",
            "expired",
            "remove_edit",
            "case_change",
            "judge_before",
            "judge_blind",
            "judge_after",
            "judge_exception",
            "unknown_feedback",
        ],
    }
    for expected, names in groups.items():
        for case in names:
            job = root / case
            worker = job / "worker"
            worker.mkdir(parents=True)
            (worker / "AGENTS.md").write_text("Synthetic profile")
            (worker / "library").mkdir()
            (worker / "library" / "readme").write_text("v1")
            g = pilot.setup(job, worker)
            calls = []
            current = [0]

            def invoke(
                folder,
                path,
                turn,
                session,
                prompt,
                remaining,
                *,
                case=case,
                job=job,
                g=g,
                calls=calls,
                current=current,
            ):
                calls.append(session)
                require((session is None) == (turn == 1), "expected same session")
                summary = path / "summary.json"
                trace = path / "trace.json"
                fixed = path / "input.json"
                summary.write_text(json.dumps(answer))
                trace.write_text(json.dumps(rows))
                if (
                    case
                    in (
                        "retry",
                        "wrong_twice",
                        "bad_session",
                        "expensive",
                        "prior_review",
                        "prior_edit",
                    )
                    and turn == 1
                    or case == "wrong_twice"
                ):
                    trace.write_text("[]")
                if case == "retry_missing" and turn == 1 or case == "missing_twice":
                    # Simulate a lost output by renaming it outside the worker on this synthetic fixture.
                    trace.rename(job / f"missing-{turn}")
                if case == "extra":
                    (path / "notes.txt").write_text("extra")
                if case == "extra_dir":
                    (path / "scratch").mkdir()
                if case == "remove":
                    fixed.rename(job / "removed")
                if case == "remove_edit":
                    summary.rename(job / "removed")
                if case == "rename":
                    fixed.rename(path / "copy.json")
                if case == "case_change":
                    fixed.rename(path / "INPUT.json")
                if case == "profile":
                    (path / "library" / "readme").write_text("v2")
                if case == "change":
                    fixed.write_text("changed")
                if case == "oversized":
                    trace.write_text("x" * 2049)
                if case == "directory":
                    trace.rename(job / "aside")
                    trace.mkdir()
                if case == "prior_review" and turn == 2:
                    (g.vault / "review-1/trace.json").write_text("[] ")
                if case == "prior_edit" and turn == 2:
                    fixed.write_text("v2")
                if case == "source":
                    (g.source / "input.json").write_text("v2")
                if case == "backup":
                    (g.vault / "base/input.json").write_text("v2")
                if case == "manifest":
                    (g.vault / "manifest.json").write_text("v2")
                if case == "invalid_json":
                    trace.write_text("[bad")
                if case == "boolean":
                    summary.write_text(json.dumps(answer | {"waiting": True}))
                if case == "duplicate_key":
                    summary.write_text('{"peak":40,' + json.dumps(answer)[1:])
                if case == "timeout":
                    raise TimeoutError("no automatic retry")
                if case == "expired":
                    current[0] += pilot.TIME + 1
                return (
                    "two" if case == "bad_session" and turn == 2 else "one",
                    {
                        "status": "completed",
                        "partial": case == "partial",
                        "nano_usd": pilot.MAX_COST if case == "expensive" else 0,
                    },
                )

            def faulty_check(folder, case=case, calls=calls):
                if case == "judge_before" or case == "judge_after" and calls:
                    return "wrong summary"
                if case == "judge_blind":
                    return "ok"
                if folder and folder.name.startswith("review-"):
                    if case == "judge_exception":
                        raise NameError("synthetic checker error")
                    if case == "unknown_feedback":
                        return "unexpected internal diagnostic"
                return pilot.judge(folder)

            result = pilot.loop(
                job,
                g,
                invoke,
                clock=lambda current=current: current[0],
                check=faulty_check,
            )
            require(expected == result["status"], f"{case}: {result}")
            count = (
                2
                if case
                in (
                    "retry",
                    "retry_missing",
                    "prior_edit",
                    "prior_review",
                    "bad_session",
                )
                or expected == "limit"
                else 1
            )
            if case in ("judge_before", "judge_blind"):
                count = 0
            require(calls == [None, "one"][:count], case + " session")
            require(result["source_same"] == (case != "source"), case + " source")
            if case == "backup":
                require(not (job / "recovered").exists(), case + " must refuse")
            elif expected != "review":
                require(
                    result.get("recovered") and scan(job / "recovered") == g.initial,
                    case + " rollback",
                )
            elif case == "retry":
                require(
                    (g.vault / "review-1/trace.json").read_text() == "[]",
                    case + " history",
                )
            elif case == "retry_missing":
                require(
                    set(scan(g.vault / "review-1")) == {"summary.json"}
                    and set(scan(g.vault / "review-2"))
                    == {"trace.json", "summary.json"},
                    case + " partial history",
                )
            book[case] = [expected, count, result.get("recovered", False)]

    for conflict in [
        "overlap",
        "exists",
        "unknown",
        "parent",
        "traversal",
        "same_output",
        "case",
        "preexisting_target",
    ]:
        try:
            if conflict == "preexisting_target":
                g.recover(job / "seed")
            else:
                create = {"x": 10}
                edit = {}
                if conflict == "exists":
                    create = {"input.json": 20}
                if conflict == "unknown":
                    edit = {"missing": 30}
                if conflict == "parent":
                    create = {"absent/x": 20}
                if conflict == "traversal":
                    create = {"../oops": 30}
                if conflict == "same_output":
                    edit = {"x": 10}
                if conflict == "case":
                    create = {"x": 1, "X": 1}
                vault = job / ("bad-" + conflict)
                vault.mkdir()
                Boundary(
                    worker if conflict == "overlap" else g.source,
                    worker,
                    vault,
                    create=create,
                    edit=edit,
                )
        except Stop:
            book[conflict] = ["rejected", 0, False]
        else:
            raise AssertionError(conflict)
    save(root / "cases.json", book)
    print(len(book), "passed. Independent oracle:", answer)


if __name__ == "__main__":
    replay(Path(sys.argv[1]).absolute())
