"""Policy layer for one cost assignment. Operate on immutable states."""
from dataclasses import dataclass, replace
from verify import ACTIONS, ROOT, State, step


@dataclass(frozen=True)
class Desk:
    base: State = ROOT


def operations():
    return [*ACTIONS]


def key(x: Desk) -> str:
    return x.base.code()


def change(x: Desk, op: str) -> Desk | None:
    result = step(x.base, op, "fixed")
    if isinstance(result, State) and result != x.base:
        return replace(x, base=result)
    return None
