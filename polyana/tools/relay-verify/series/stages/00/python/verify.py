"""Finite relay model. Pure Python 3.12, no project imports or cached results."""
from collections import deque
from dataclasses import dataclass
from pathlib import Path
import sys
from typing import NamedTuple

ACTIONS = "S1 CHANGE SEE W1 SUB1 REV1 S2 W2 SUB2 COPY FAKE REV2".split()
P1, P2, X = 1, 2, 3
PROOF = {P1: "P1", P2: "P2", X: "X"}


class State(NamedTuple):
    v: int = 1  # current decision, also the identifier of its only possible run
    s: int = 0  # pending change seen
    a: int = 0  # active run
    e: int = 0  # evidence P1 registered for R1
    f: int = 0  # evidence P2 registered for R2
    t: int = 0  # R1 result: none / submitted / accepted
    p: int = 0  # R2 submission: none / P1 / P2 / X
    q: int = 0  # R2 accepted

    def code(self):
        return "".join(map(str, self))

    def reviewable(self):
        if self.v == 1 and self.t == 1:
            return 1
        if self.v == 2 and self.p and not self.q:
            return 2
        return 0


ROOT = State()
type Edge = tuple[State, str, State]


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def origin(z, proof):
    return {P1: z.e, P2: 2 * z.f, X: 0}[proof]


def witness(z, proof, basis):
    # Only requests made during an active run are offered in this experiment.
    if not z.a or basis != z.a:
        return "proof_basis_mismatch"
    if origin(z, proof) not in (0, z.a):
        return "proof_already_bound"
    if (proof, z.a) == (P1, 1):
        return z._replace(e=1)
    if (proof, z.a) == (P2, 2):
        return z._replace(f=1)
    raise ValueError("outside witness domain")


def submit(z, run, proof, mode):
    if z.a != run:
        return "wrong_run"
    # This is the only mode-dependent rule in the transition system.
    if mode == "fixed" and origin(z, proof) != run:
        return "unverified_proof"
    if run == 1:
        return z._replace(a=0, t=1)
    return z._replace(a=0, p=proof)


def step(z, action, mode):
    """Return a successor or a refusal. None means outside the offered actions."""
    match action:
        case "S1" if z.v == 1 and not z.a and not z.t:
            return z._replace(a=1)
        case "CHANGE" if z.v == 1:
            return z._replace(v=2)
        case "SEE" if z.v == 2 and not z.s and z.a != 2 and not z.p:
            return z._replace(s=1)
        case "W1" if z.a == 1 and not z.e:
            return witness(z, P1, 1)
        case "SUB1" if z.e:
            return submit(z, 1, P1, mode)
        case "REV1" if z.reviewable() == 1:
            return z._replace(t=2)
        case "S2" if z.v == 2 and z.s and not z.a and not z.p:
            return z._replace(a=2, s=0)
        case "W2" if z.a == 2 and not z.f:
            return witness(z, P2, 2)
        case "SUB2" if z.f:
            return submit(z, 2, P2, mode)
        case "COPY" if z.a == 2 and z.e:
            return submit(z, 2, P1, mode)
        case "FAKE" if z.a == 2:
            return submit(z, 2, X, mode)
        case "REV2" if z.reviewable() == 2:
            return z._replace(q=1)


@dataclass
class Graph:
    paths: dict[State, tuple[str, ...]]
    edges: set[Edge]


def explore(mode):
    check(mode in ("old", "fixed"), mode)
    paths = {ROOT: ()}
    edges = set()
    queue = deque([ROOT])
    while queue:
        z = queue.popleft()
        for action in ACTIONS:
            dest = step(z, action, mode)
            if not isinstance(dest, State) or dest == z:
                continue
            edges.add((z, action, dest))  # Keep joins as well as discovery edges.
            if dest not in paths:
                paths[dest] = paths[z] + (action,)
                queue.append(dest)
    return Graph(paths, edges)


def certify(g):
    # Every distance has a witness. No edge can shorten a recorded distance.
    check(ROOT.code() == "10000000" and g.paths[ROOT] == () and g.edges, "empty graph or bad root")
    for z, path in g.paths.items():
        check(all(n in d for n, d in zip(z, (range(1, 3), range(2), range(3), range(2),
                                             range(2), range(3), range(4), range(2)), strict=True)),
              f"state outside protocol: {z}")
        cursor = ROOT
        for action in path:
            cursor, = [v for u, name, v in g.edges if u == cursor and name == action]
        check(cursor == z, f"invalid witness for {z.code()}")
    for u, name, v in g.edges:
        check(u != v and len(g.paths[v]) <= len(g.paths[u]) + 1, (u, name, v))


def check_pair(old, fixed):
    # Derive the entire expected difference from active fixed runs, independently
    # of submit(), including all histories and attacks before AND after W2.
    extra = set()
    for z in fixed.paths:
        if z.a != 2:
            continue
        for attack, proof in (("COPY", P1), ("FAKE", X)):
            if proof == P1 and not z.e:
                continue
            check(step(z, attack, "fixed") == "unverified_proof", (z, attack))
            sent = z._replace(a=0, p=proof)
            extra.add((z, attack, sent))
            extra.add((sent, "REV2", sent._replace(q=1)))
    check(old.edges == fixed.edges | extra and fixed.edges.isdisjoint(extra), "unexpected edge delta")
    check(set(old.paths) == set(fixed.paths) | {v for _, _, v in extra}, "unexpected state delta")
    for mode, g in (("old", old), ("fixed", fixed)):
        certify(g)
        expected = set(ACTIONS) - ({"COPY", "FAKE"} if mode == "fixed" else set())
        check({a for _, a, _ in g.edges} == expected, f"incomplete coverage: {mode}")
        for t in (0, 1, 2):
            check(any(z.t == t and z.p == P2 and z.q for z in g.paths), f"missing honest branch {t}")
        check(all(z.f == 1 for z in g.paths if z.p == P2), "unwitnessed honest submission")
    return len(extra)


def summary(mode, g):
    lines = [f"GRAPH {mode} states={len(g.paths)} edges={len(g.edges)} "
             f"depth={max(map(len, g.paths.values()))} exhausted=yes"]
    for proof in (P1, X, P2):
        for accepted in (False, True):
            # Submission persists after review. Count transitions into each
            # milestone separately and search the full set of states for it.
            matches = [z for z in g.paths if z.p == proof and (not accepted or z.q)]
            count = sum(v.p == proof and (v.q > u.q if accepted else not u.p)
                        for u, _, v in g.edges)
            want = proof == P2 or mode == "old"
            label = f"{mode} {PROOF[proof]} {'review' if accepted else 'submit'}"
            check(bool(matches) == want and bool(count) == want, label)
            lines.append(f"CHECK {label} states={len(matches)} transitions={count}")
            if matches:
                z = min(matches, key=lambda x: len(g.paths[x]))
                path = g.paths[z]
                lines.append(f"SHORTEST {label} length={len(path)} end={z.code()} {' '.join(path)}")
    return lines


def walk(actions, mode="fixed", z=ROOT):
    for action in actions.split():
        result = step(z, action, mode)
        check(isinstance(result, State) and result != z, (z, action, result))
        z = result
    return z


def probes():
    prefix = "S1 CHANGE W1 SUB1"
    stale = walk(prefix)
    check(stale.t == 1 and not stale.reviewable(), "outdated")
    running = walk("SEE S2", z=stale)
    lines = [f"SCENARIO {prefix} outdated SEE S2 {running.code()}"]
    for name, result, reason in (
        ("COPY", step(running, "COPY", "fixed"), "unverified_proof"),
        ("REBIND_P1", witness(running, P1, 2), "proof_already_bound"),
        ("P2_OLD_BASIS", witness(running, P2, 1), "proof_basis_mismatch"),
        ("FAKE", step(running, "FAKE", "fixed"), "unverified_proof"),
    ):
        check(result == reason and running.a == 2 and not running.reviewable(), name)
        lines.append(f"REFUSED {name} {reason} {running.code()} active=R2 can_review=false")
    ready = walk("W2 SUB2", z=running)
    check(ready.reviewable() == 2, "honest R2 not ready")
    done = walk("REV2", z=ready)
    check(done == State(2, 0, 0, 1, 1, 1, 2, 1), "history or current result lost")
    lines.append(f"SCENARIO W2 SUB2 ready REV2 {done.code()} current=[false,true]")
    for mode in ("old", "fixed"):
        check(submit(running, 1, P1, mode) == "wrong_run", mode)
        for before in ("CHANGE", "S1 CHANGE SEE", "S1 CHANGE W1 SUB1"):
            check(step(walk(before, mode), "S2", mode) is None, before)
        z = walk("S1 W1 SUB1", mode)
        check(z.reviewable() == 1, "R1 not ready")
        changed = walk("CHANGE", mode, z)
        check(changed == stale and step(changed, "REV1", mode) is None, "late review")
        history = walk("REV1 CHANGE", mode, z)
        check(history.t == 2 and history.v == 2 and not history.reviewable(), "lost R1 review")
        check(walk("SEE S2 W2 SUB2 REV2", mode, history).t == 2, "history overwritten")
    lines.append("BOUNDARIES wrong_run early_S2 CHANGE_before_REV1 REV1_before_CHANGE OK")
    return lines


def report():
    old, fixed = explore("old"), explore("fixed")
    delta = check_pair(old, fixed)
    lines = []
    for mode, graph in (("old", old), ("fixed", fixed)):
        lines.extend(summary(mode, graph))
        lines.extend(f"EDGE {mode} {u.code()} {name} {v.code()}" for u, name, v in sorted(graph.edges))
    lines.append(f"DELTA attack_and_review_edges={delta}")
    lines.extend(probes())
    lines.append("PASS")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--save"]):
        sys.exit("usage: verify.py [--save]")
    result = report()
    if sys.argv[1:]:
        Path(__file__).with_name("output.txt").write_text(result, encoding="utf-8", newline="\n")
    print(result, end="")
