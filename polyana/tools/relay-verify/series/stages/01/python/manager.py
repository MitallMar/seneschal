"""Policy layer for one cost assignment. Operate on immutable states."""
from dataclasses import dataclass, replace
from verify import ACTIONS, ROOT, State, step


@dataclass(frozen=True)
class Desk:
    base: State = ROOT
    d: int = 0


def operations():
    return [*ACTIONS, "FETCH"]


def key(x: Desk) -> str:
    return x.base.code() + str(x.d)


def change(x: Desk, op: str) -> Desk | None:
    z = x.base
    if op == "FETCH":
        if z.v == 2 and z.s == 0 and z.a != 2 and z.p == 0 and x.d == 0:
            return replace(x, d=1)
        return None
    if op == "SEE" and x.d != 1:
        return None

    result = step(z, op, "fixed")
    if isinstance(result, State) and result != z:
        return replace(x, base=result, d=0 if op == "SEE" else x.d)
    return None
