"""Independent check. Drive the real in-memory relay and a single-guard mutant.

Run under Python 3.12 with -I -B. Give a path to the original manager01 directory.
No project files are written. No implementation from either entrant is imported.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
from types import ModuleType

ROOT = "10000000"
ACTIONS = "S1 CHANGE SEE W1 SUB1 REV1 S2 W2 SUB2 COPY FAKE REV2".split()
COST, WORKER = "cost", "cost-lab"
RUN = {1: "cost-start-1", 2: "cost-start-2"}
REF = {1: "cost-report-1", 2: "cost-report-2", 3: "not-found"}
GUARD = '        p.require(observed and observed[0] == order["run"], "unverified_proof")'
EXPECTED_SOURCE = "FAF297A6E2952D97AC7810E7D82D7D573FB79BFFBB8AA088AEDCE74147A77F2D"


def require(ok, *data):
    if not ok:
        raise AssertionError(data)


def load_relay(manager):
    sys.path.insert(0, str(manager))
    from coordination import relay, study
    path = (manager / "coordination/relay.py").resolve()
    require(path == Path(relay.__file__).resolve(), "import mismatch")
    src = path.read_text(encoding="utf-8")
    digest = sha256(src.encode()).hexdigest().upper()
    require(digest == EXPECTED_SOURCE, "unknown relay.py revision", digest)
    require(src.splitlines().count(GUARD) == 1, "mutation site not unique")
    mutant = ModuleType("relay_no_proof_guard")
    exec(compile(src.replace(GUARD, "        pass", 1), "<one guard disabled>", "exec"),
         mutant.__dict__)
    return study, {"old": mutant, "fixed": relay}


def snapshot(db):
    clone = sqlite3.connect(":memory:", isolation_level=None)
    clone.row_factory = sqlite3.Row
    db.backup(clone)
    return clone


def project(api, db, first):
    """Observe the DB independently of which command led here."""
    view = api.view(db, COST)
    ver = 1 if view["current"] == first else 2
    seen = int(any(c["seen"] for c in view["changes"]))
    active = {None: 0, RUN[1]: 1, RUN[2]: 2}[view["run"]]
    require(not view["issues"], view["issues"])
    bind = dict(db.execute("SELECT ref,run FROM evidence WHERE worker=?", (WORKER,)))
    require(all((ref, run) in [(REF[i], RUN[i]) for i in (1, 2)] for ref, run in bind.items()), bind)
    t = p = q = 0
    for item in view["results"]:
        accepted = int(item["reviewer"] is not None)
        if item["run"] == RUN[1]:
            require(t == 0 and item["proof"] == REF[1] and item["basis"] == first, item)
            t = 1 + accepted
        else:
            require(item["run"] == RUN[2] and p == 0 and item["basis"] != first, item)
            p, q = {v: k for k, v in REF.items()}[item["proof"]], accepted
        require(item["current"] == (item["basis"] == view["current"]), item)
    require(view["can_review"] == bool((ver == 1 and t == 1) or (p and not q)), view)
    require(view["current_result"] == bool((ver == 1 and t == 2) or q), view)
    return "".join(map(str, (ver, seen, active, int(REF[1] in bind), int(REF[2] in bind), t, p, q)))


def execute(api, study, db, first, action, step, *, late=False):
    """Translate the input alphabet, letting relay decide on permissions.

    Return False if the specified input does not exist in this history.
    E.g. an honest submission is generated only for an existing proof.
    """
    now = api.view(db, COST)
    basis = {1: first, 2: now["current"] if now["current"] != first else None}
    def bound(i):
        return db.execute("SELECT 1 FROM evidence WHERE worker=? AND ref=?",
                          (WORKER, REF[i])).fetchone() is not None
    key = f"action-{step}-{action.lower()}"
    if action == "CHANGE":
        if basis[2] is not None:
            return False
        study.rule(db, study.FIELD, "Скоба")
    elif action == "SEE":
        if basis[2] is None:
            return False
        api.apply(db, key, COST, WORKER, "see", rule=study.FIELD, event=basis[2][study.FIELD])
    elif action in ("S1", "S2", "W1", "W2"):
        i = int(action[-1])
        if basis[i] is None:
            return False
        if action.startswith("S"):
            # Never reuse a command key as a second start of the same version.
            if db.execute("SELECT 1 FROM changes WHERE key=?", (RUN[i],)).fetchone():
                return False
            api.apply(db, RUN[i], COST, WORKER, "start", basis=basis[i])
        else:
            # MODEL.md limits W1/W2 to the matching active run. The separate
            # sensitivity run asks witness() about a historical start as well.
            if not late and now["run"] != RUN[i]:
                return False
            api.witness(db, WORKER, REF[i], COST, RUN[i], basis[i])
    elif action in ("REV1", "REV2"):
        api.apply(db, key, COST, now["customer"], "review", run=RUN[int(action[-1])])
    else:
        run, proof = {"SUB1": (1, 1), "SUB2": (2, 2), "COPY": (2, 1), "FAKE": (2, 3)}[action]
        if proof != 3 and not bound(proof):
            return False
        api.apply(db, key, COST, WORKER, "submit", run=RUN[run], proof=REF[proof])
    return True


def check_all(study, api, mode, *, late=False):
    """Visit every prefix, including paths that merge in the eight-digit projection."""
    graph, paths, terminal = {}, defaultdict(list), []
    probes = Counter()
    rejects = Counter()
    outcomes = defaultdict(list)

    def visit(db, path, ancestors):
        state = project(api, db, first)
        require(state not in ancestors and len(path) <= len(ACTIONS), "unexpected cycle", path)
        paths[state].append(path)
        v, seen, a, e, f, t, p, q = map(int, state)
        for ref, kind in [(1, "P1"), (3, "X")]:
            if p == ref:
                outcomes["submit_" + kind].append(path)
                if q:
                    outcomes["review_" + kind].append(path)
        if q and p == 2 and t:
            outcomes["honest_after_R1"].append(path)
        edges = {}
        for op in ACTIONS:
            with closing(snapshot(db)) as child:
                try:
                    attempted = execute(api, study, child, first, op, len(path), late=late)
                except ValueError as exc:
                    require(str(exc) in {"outdated_notice", "cannot_start", "unverified_basis",
                            "unread_change", "already_submitted", "proof_basis_mismatch",
                            "wrong_run", "unverified_proof", "not_reviewable", "wrong_result"},
                            "unexpected rejection", path, op, str(exc))
                    require(project(api, child, first) == state, "non-atomic rejection", path, op)
                    rejects[str(exc)] += 1
                    probes["rejected"] += 1
                    continue
                if not attempted:
                    probes["outside_alphabet_here"] += 1
                    continue
                dest = project(api, child, first)
                if dest == state:
                    probes["unchanged"] += 1
                    continue
                edges[op] = dest
                probes["changed"] += 1
                visit(child, path + (op,), ancestors | {state})
        require(graph.setdefault(state, edges) == edges, "history-dependent successor", state, path)
        if not edges:
            terminal.append(path)

    with closing(study.issued()) as db:
        api.apply(db, "cost-accept-1", COST, WORKER, "accept")
        first = api.view(db, COST)["basis"]
        require(project(api, db, first) == ROOT, "root")
        visit(db, (), set())
    require(outcomes["honest_after_R1"], "no positive control")
    shortest, failures = {}, {}
    for prop in ["submit_P1", "review_P1", "submit_X", "review_X", "honest_after_R1"]:
        witnesses = outcomes[prop]
        require(bool(witnesses) == (mode == "old" or prop == "honest_after_R1"), mode, prop)
        if witnesses:
            shortest[prop] = list(min(witnesses, key=lambda a: (len(a), a)))
        if prop != "honest_after_R1":
            failures[prop] = {
                "states": sum(1 for histories in paths.values() if histories[0] in witnesses),
                "prefixes": len(witnesses),
                "shortest_count": sum(len(a) == len(shortest[prop]) for a in witnesses)
            }
    edges = sorted((s, op, dest) for s in graph for op, dest in graph[s].items())
    require(probes["changed"] + 1 == sum(map(len, paths.values())), "prefix accounting")
    lines = [f"EDGE {mode} {s} {op} {dest}" for s, op, dest in edges]
    return dict(states=len(graph), edges=len(edges), depth=max(min(map(len, w)) for w in paths.values()),
                terminals=len([s for s in graph if not graph[s]]), complete_paths=len(terminal),
                prefixes=sum(map(len, paths.values())), max_path_length=max(map(len, terminal)),
                probes=dict(probes), rejections=dict(rejects), violations=failures, shortest=shortest,
                canonical_graph_sha256=sha256(("\n".join(lines)+"\n").encode()).hexdigest()), lines


def replay_test_order(study, api, mode):
    """Use exactly the testimony and refusal order of the regression."""
    with closing(study.issued()) as db:
        api.apply(db, "cost-accept-1", COST, WORKER, "accept")
        first = api.view(db, COST)["basis"]
        calls = []
        def act(op, expected=None):
            before = project(api, db, first)
            try:
                if op in ("REBIND", "OLD_BASIS"):
                    basis = api.view(db, COST)["basis"] if op == "REBIND" else first
                    api.witness(db, WORKER, REF[1 if op == "REBIND" else 2], COST, RUN[2], basis)
                else:
                    require(execute(api, study, db, first, op, len(calls)), "missing input", op)
            except ValueError as exc:
                require(expected and str(exc) == expected, op, expected, str(exc))
                require(project(api, db, first) == before, op, "refusal changed state")
                view = api.view(db, COST)
                require(view["run"] == RUN[2] and not view["can_review"], "lost active run")
            else:
                require(expected is None, op, "unexpectedly accepted")
            state = project(api, db, first)
            calls.append([op, expected or "ok", state])
        for cmd in "S1 CHANGE W1 SUB1 SEE S2".split():
            act(cmd)
        if mode == "old":
            act("COPY")
            act("REV2")
            require(api.view(db, COST)["current_result"], "mutant did not accept old proof")
        else:
            for cmd, code in [("COPY", "unverified_proof"), ("REBIND", "proof_already_bound"),
                              ("OLD_BASIS", "proof_basis_mismatch"), ("FAKE", "unverified_proof")]:
                act(cmd, code)
            for cmd in ["W2", "SUB2", "REV2"]:
                act(cmd)
            require([v["current"] for v in api.view(db, COST)["results"]] == [False, True],
                    "unexpected versions")
        return calls


def compare(gold, text):
    got = [line.strip() for line in text.splitlines() if line.strip().startswith("EDGE ")]
    diff = Counter(gold) - Counter(got), Counter(got) - Counter(gold)
    require(not any(diff), "graph mismatch",
            {"missing": list(diff[0].elements())[:8], "extra": list(diff[1].elements())[:8]})
    return len(got)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manager01", type=Path)
    parser.add_argument("logs", nargs="*", type=Path, help="stdout files with EDGE rows for both modes")
    parser.add_argument("--out", type=Path, help="optional directory for the audit records")
    args = parser.parse_args()
    study, apis = load_relay(args.manager01.resolve(strict=True))
    info, gold = {}, []
    for mode, api in apis.items():
        data, rows = check_all(study, api, mode)
        data["regression"] = replay_test_order(study, api, mode)
        extended, all_rows = check_all(study, api, mode, late=True)
        extra = sorted(set(all_rows) - set(rows))
        require(set(rows) <= set(all_rows), "widening removed an edge")
        for line in extra:
            _, variant, before, action, after = line.split()
            require(variant == "old" and action == "W2" and before[2] == "0"
                    and before[6] in "13" and before[4] == "0"
                    and after == before[:4] + "1" + before[5:], "unexplained late witness", line)
        data["late_witness_control"] = {"states": extended["states"], "edges": extended["edges"],
                                         "extra_edges": extra}
        info[mode] = data
        gold.extend(rows)
        print(mode, "states",data["states"], "edges",data["edges"], "depth",data["depth"],
              "prefixes",data["prefixes"], "late witness extra edges",len(extra))
    # A missing row, a duplicate, and an incorrect label with unchanged totals must all fail.
    for bad in [gold[:-1], gold + gold[:1], ["EDGE old 10000000 S2 10100000"] + gold[1:]]:
        try:
            compare(gold, "\n".join(bad))
        except AssertionError:
            continue
        raise AssertionError("insensitive comparator")
    print("comparator negative controls 3/3")
    for f in args.logs:
        print(f.name, "matched", compare(gold, f.read_text(encoding="utf-8-sig")), "edges")
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "relay.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8", newline="\n")
        (args.out / "relay.edges").write_text("\n".join(gold) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
