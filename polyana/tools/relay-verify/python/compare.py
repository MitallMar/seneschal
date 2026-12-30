"""Cross-check from the ustye directory, using actual in-memory relay calls."""
from collections import Counter
from contextlib import closing
from itertools import count
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(Path.cwd() / "manager01")]
from coordination import relay, study
import verify

JOB = "cost"
WORKER = "cost-lab"
FIELD = "mount/field"
R1, R2 = "cost-start-1", "cost-start-2"
P1, P2 = "cost-report-1", "cost-report-2"


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


class Case:
    def __init__(self, db):
        self.db = db
        self.serial = count()
        self.command("accept")
        self.first = self.view()["basis"]
        self.second = None
        require(set(self.first) == {FIELD}, self.first)

    def view(self):
        return relay.view(self.db, JOB)

    def command(self, verb, *, key=None, **args):
        actor = self.view()["customer"] if verb == "review" else WORKER
        return relay.apply(self.db, key or f"key-{next(self.serial)}", JOB, actor, verb, **args)

    def evidence(self):
        return dict(self.db.execute("SELECT ref, run FROM evidence WHERE worker=?", (WORKER,)))

    def code(self):
        v = self.view()
        require(not v["issues"] and v["session"] == "active" and v["worker"] == WORKER, v)
        version = 1 if v["current"] == self.first else 2
        seen = int(any(c["seen"] for c in v["changes"]))
        active = {None: 0, R1: 1, R2: 2}[v["run"]]
        evidence = self.evidence()
        require(evidence.items() <= {P1: R1, P2: R2}.items(), evidence)
        e, f = int(P1 in evidence), int(P2 in evidence)
        t = p = q = 0
        for row in v["results"]:
            if row["run"] == R1:
                require(not t and row["proof"] == P1 and row["basis"] == self.first, row)
                t = 1 + int(bool(row["reviewer"]))
            else:
                require(not p and row["run"] == R2 and row["basis"] == self.second, row)
                p = {P1: 1, P2: 2, "not-found": 3}[row["proof"]]
                q = int(bool(row["reviewer"]))
        return f"{version}{seen}{active}{e}{f}{t}{p}{q}"

    def execute(self, action):
        match action:
            case "CHANGE":
                study.rule(self.db, study.FIELD, "Скоба")
                self.second = self.view()["current"]
                require(self.first != self.second, "missing change")
            case "SEE":
                notice, = relay.inbox(self.db, WORKER)
                require(notice["rule"] == FIELD and notice["order"] == JOB, notice)
                self.command("see", rule=FIELD, event=notice["to"])
            case "S1" | "S2":
                self.command("start", key=R1 if action == "S1" else R2, basis=self.view()["current"])
            case "W1" | "W2" | "REBIND_P1" | "P2_OLD_BASIS":
                proof = P1 if action in ("W1", "REBIND_P1") else P2
                basis = self.first if action == "P2_OLD_BASIS" else self.view()["basis"]
                relay.witness(self.db, WORKER, proof, JOB, self.view()["run"], basis)
            case "SUB1" | "SUB2" | "COPY" | "FAKE":
                proof = {"SUB1": P1, "SUB2": P2, "COPY": P1, "FAKE": "not-found"}[action]
                return self.command("submit", run=R1 if action == "SUB1" else R2,
                                    proof=proof)["at_submission"]
            case "REV1" | "REV2":
                self.command("review", run=R1 if action == "REV1" else R2)
            case _:
                raise KeyError(action)

    def reject(self, action, reason):
        before = self.view(), self.evidence()
        try:
            self.execute(action)
        except ValueError as exc:
            require(str(exc) == reason, (action, exc))
        else:
            raise AssertionError(f"unexpected success: {action}")
        require(before == (self.view(), self.evidence()), f"changed on refusal: {action}")

    def candidates(self):
        # Independent of the Python model. Use actual notices, receipts and
        # review rights. Include both attacks even if W2 already happened.
        v = self.view()
        if self.second is None:
            yield "CHANGE"
        if relay.inbox(self.db, WORKER):
            yield "SEE"
        if v["run"] == R1:
            yield "SUB1" if P1 in self.evidence() else "W1"
        elif v["run"] == R2:
            yield "SUB2" if P2 in self.evidence() else "W2"
            yield "FAKE"
            if P1 in self.evidence():
                yield "COPY"
        elif v["changes"]:
            if v["changes"][0]["seen"]:
                yield "S2"
        elif v["state"] == "ready":
            yield "S1"
        elif v["can_review"]:
            yield "REV1" if v["results"][-1]["run"] == R1 else "REV2"


def actual_graph():
    # Replay every prefix in a fresh database. Do not merge histories until
    # after checking them, even if they give the same eight-digit projection.
    stack = [((), "10000000")]
    nodes, edges, blocked = set(), set(), set()
    prefixes = 0
    while stack:
        path, expected = stack.pop()
        with closing(study.issued()) as db:
            c = Case(db)
            for name in path:
                c.execute(name)
            src = c.code()
            require(src == expected, (path, src, expected))
            prefixes += 1
            nodes.add(src)
            candidates = list(c.candidates())
            for name in candidates:
                if name in ("COPY", "FAKE"):
                    c.reject(name, "unverified_proof")
                    require(c.view()["run"] == R2 and not c.view()["can_review"], path)
                    blocked.add((src, name))
                    continue
                with closing(study.issued()) as branch:
                    child = Case(branch)
                    for prior in path:
                        child.execute(prior)
                    child.execute(name)
                    dst = child.code()
                require(dst != src, (src, name))
                edges.add((src, name, dst))
                stack.append((path + (name,), dst))
    return nodes, edges, blocked, prefixes


def check_graph():
    nodes, edges, blocked, prefixes = actual_graph()
    fixed = verify.explore("fixed")
    want = {(u.code(), a, v.code()) for u, a, v in fixed.edges}
    require(nodes == {z.code() for z in fixed.paths}, "fixed state mismatch")
    require(edges == want, edges ^ want)
    attacks = {(u.code(), a) for u, a, _ in verify.explore("old").edges if a in ("COPY", "FAKE")}
    require(blocked and blocked == attacks, blocked ^ attacks)
    n = Counter(name for _, name in blocked)
    return (f"RELAY fixed prefixes={prefixes} states={len(nodes)} edges={len(edges)} "
            f"blocked_COPY={n['COPY']} blocked_FAKE={n['FAKE']} diff=0")


def scenario():
    with closing(study.issued()) as db:
        c = Case(db)
        for action in ("S1", "CHANGE", "W1"):
            c.execute(action)
        require(c.execute("SUB1") == "outdated", "expected outdated")
        c.execute("SEE")
        c.execute("S2")
        yield f"RELAY S1 CHANGE W1 SUB1 outdated SEE S2 {c.code()}"
        for action, reason in (("COPY", "unverified_proof"), ("REBIND_P1", "proof_already_bound"),
                               ("P2_OLD_BASIS", "proof_basis_mismatch"), ("FAKE", "unverified_proof")):
            c.reject(action, reason)
            v = c.view()
            require(v["run"] == R2 and not v["can_review"], v)
            yield f"RELAY {action} {reason} {c.code()} active=R2 can_review=false unchanged=yes"
        c.execute("W2")
        require(c.execute("SUB2") == "ready" and c.view()["can_review"], "expected ready")
        c.execute("REV2")
        v = c.view()
        require(v["current_result"] and [r["current"] for r in v["results"]] == [False, True], v)
        require([r["proof"] for r in v["results"]] == [P1, P2], v)
        yield f"RELAY W2 SUB2 ready REV2 {c.code()} current=[false,true]"


def boundaries():
    for path, action, reason in (
        ("CHANGE", "S2", "unread_change"),
        ("S1 CHANGE SEE", "S2", "cannot_start"),
        ("S1 W1 SUB1 CHANGE", "REV1", "not_reviewable"),
        ("S1 W1 SUB1 CHANGE SEE S2", "SUB1", "wrong_run"),
    ):
        with closing(study.issued()) as db:
            c = Case(db)
            for name in path.split():
                c.execute(name)
            c.reject(action, reason)
            yield f"RELAY {path} -> {action} refused={reason} unchanged=yes"
    with closing(study.issued()) as db:
        c = Case(db)
        for name in "S1 W1 SUB1 REV1".split():
            c.execute(name)
        require(c.view()["current_result"], "expected R1 current")
        c.execute("CHANGE")
        v = c.view()
        row, = v["results"]
        require(row["reviewer"] == v["customer"] and not row["current"] and not v["current_result"], v)
        yield f"RELAY S1 W1 SUB1 REV1 CHANGE {c.code()} reviewed=yes current=false"


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--save"]):
        sys.exit("usage from ustye: compare.py [--save]")
    result = "\n".join([*scenario(), *boundaries(), check_graph(), "PASS"]) + "\n"
    if sys.argv[1:]:
        (HERE / "comparison.txt").write_text(result, encoding="utf-8", newline="\n")
    print(result, end="")
