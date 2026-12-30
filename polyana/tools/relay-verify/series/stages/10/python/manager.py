"""Policy layer for one cost assignment. Operate on immutable states."""
from dataclasses import dataclass, replace
from verify import ACTIONS, ROOT, State, step


@dataclass(frozen=True)
class Desk:
    base: State = ROOT
    d: int = 0
    u: int = 0
    c: int = 0
    h: int = 0
    b: int = 0
    r: int = 0
    z: int = 0


def operations():
    return [
        *ACTIONS, "FETCH", "DISPUTE", "RESOLVE", "STOP",
        "OFFER", "TAKE", "ENABLE", "GO", "WITHDRAW",
        "LOW", "FREE", "ASK", "ANSWER", "ARCHIVE", "ALERT", "CLEAR",
    ]


def key(x: Desk) -> str:
    return f"{x.base.code()}{x.d}{x.u}{x.c}{x.h}{x.b}{x.r}{x.z}"


def change(x: Desk, op: str) -> Desk | None:
    z = x.base
    if op == "ALERT":
        if z.f == 1 and z.q == 0 and x.z == 0:
            return replace(x, z=1)
        return None
    if op == "CLEAR":
        return replace(x, z=2) if x.z == 1 and x.u != 1 else None
    if x.z == 1 and op in ("SUB2", "ASK", "REV2"):
        return None

    if op == "ANSWER":
        return replace(x, r=2) if x.r == 1 else None
    if op in ("ASK", "REV2"):
        if x.u == 1 or x.h in (1, 2, 3) or x.r == 1:
            return None
        if op == "ASK":
            return replace(x, r=1) if x.r == 0 and z.reviewable() == 2 else None

    if op == "LOW":
        if z.v == 2 and z.a != 2 and z.p == 0 and x.b == 0:
            return replace(x, b=1)
        return None
    if op == "FREE":
        return replace(x, b=2) if x.b == 1 else None
    if x.b == 1 and op == "S2":
        return None

    if op == "OFFER":
        if z.v == 2 and z.q == 0 and x.h == 0:
            return replace(x, h=1)
        return None
    if op == "TAKE":
        return replace(x, h=2) if x.h == 1 else None
    if op == "WITHDRAW":
        return replace(x, h=5) if x.h == 1 else None
    if op == "ENABLE":
        return replace(x, h=3) if x.h == 2 else None
    if op == "GO":
        return replace(x, h=4) if x.h == 3 else None

    if op == "STOP":
        if z.v == 2 and z.a == 1 and z.s == 1 and x.c == 0:
            return replace(x, base=z._replace(a=0), c=1)
        return None
    if op == "ARCHIVE":
        if x.c == 1 and z.e == 0:
            return replace(x, base=z._replace(e=1))
        return None

    if op == "DISPUTE":
        if z.v == 2 and z.q == 0 and x.u == 0:
            return replace(x, u=1)
        return None
    if op == "RESOLVE":
        return replace(x, u=2) if x.u == 1 else None
    if x.u == 1 and op == "S2":
        return None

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
