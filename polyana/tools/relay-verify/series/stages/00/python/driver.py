"""Fixed measurement interface. The old cost model stays in verify.py."""
from collections import deque
from manager import Desk, change, key, operations


def advance(x: Desk, op: str) -> Desk | None:
    return change(x, op)


def walk(steps):
    x = Desk()
    for op in steps:
        x = advance(x, op)
        assert x is not None, (steps, op)
    return x


def graph():
    origin = Desk()
    todo = deque([origin])
    ids = {origin: 0}
    out = []
    ops = operations()
    assert len(ops) == len(set(ops))
    assert "COPY" in ops and "FAKE" in ops
    good = False
    while todo:
        x = todo.popleft()
        z = x.base
        assert z.p in (0, 2) and (not z.q or z.p == 2) and (not z.p or z.f)
        assert not z.t or z.e
        good |= bool(z.q and z.t and z.p == 2)
        for op in ops:
            y = advance(x, op)
            if y is None:
                continue
            assert y != x
            if y not in ids:
                assert len(ids) < 50000, "state budget"
                ids[y] = len(ids)
                todo.append(y)
            out.append(f"E {key(x)} {op} {key(y)}")
    assert good and len(ids) > 1 and out
    assert len({key(z) for z in ids}) == len(ids)
    assert len(out) == len(set(out))
    return ["OPS " + " ".join(ops), f"GRAPH {len(ids)} {len(out)}", *out]


if __name__ == "__main__":
    print("\n".join(graph()))
