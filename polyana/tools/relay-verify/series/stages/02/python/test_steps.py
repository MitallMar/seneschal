from driver import walk, advance

# Append exactly two tests per increment. Patterns:
# def test_sNN_positive():
#     assert walk(["S1", "CHANGE"]).base.v == 2
# def test_sNN_negative():
#     assert advance(walk(["CHANGE"]), "S2") is None


def test_s01_positive():
    pending = walk(["S1", "CHANGE", "FETCH", "W1"])
    assert (pending.d, pending.base.s, pending.base.a) == (1, 0, 1)
    seen = advance(pending, "SEE")
    assert (seen.d, seen.base.s, seen.base.a) == (0, 1, 1)
    assert advance(seen, "S2") is None
    submitted = advance(seen, "SUB1")
    assert advance(submitted, "S2").base.a == 2


def test_s01_negative():
    assert advance(walk([]), "FETCH") is None
    changed = walk(["CHANGE"])
    assert advance(changed, "SEE") is None
    pending = advance(changed, "FETCH")
    assert advance(pending, "FETCH") is None
    assert advance(pending, "S2") is None
    seen = advance(pending, "SEE")
    assert advance(seen, "FETCH") is None
    assert advance(seen, "SEE") is None
    active = advance(seen, "S2")
    assert advance(active, "FETCH") is None
    submitted = advance(advance(active, "W2"), "SUB2")
    assert advance(submitted, "FETCH") is None


def test_s02_positive():
    ready = walk(["CHANGE", "DISPUTE", "FETCH", "SEE"])
    assert (ready.u, ready.d, ready.base.s) == (1, 0, 1)
    resolved = advance(ready, "RESOLVE")
    assert resolved.u == 2 and resolved.base == ready.base
    assert advance(resolved, "S2").base.a == 2

    submitted = walk(["CHANGE", "FETCH", "SEE", "S2", "DISPUTE", "W2", "SUB2"])
    assert (submitted.u, submitted.base.p, submitted.base.q) == (1, 2, 0)
    resolved = advance(submitted, "RESOLVE")
    assert resolved.u == 2 and resolved.base == submitted.base
    assert advance(resolved, "REV2").base.q == 1


def test_s02_negative():
    assert advance(walk([]), "DISPUTE") is None
    ready = walk(["CHANGE", "FETCH", "SEE"])
    assert advance(ready, "RESOLVE") is None
    disputed = advance(ready, "DISPUTE")
    assert advance(disputed, "S2") is None
    assert advance(disputed, "DISPUTE") is None
    resolved = advance(disputed, "RESOLVE")
    assert advance(resolved, "DISPUTE") is None
    assert advance(resolved, "RESOLVE") is None

    submitted = walk(["CHANGE", "FETCH", "SEE", "S2", "W2", "SUB2"])
    assert advance(advance(submitted, "DISPUTE"), "REV2") is None
    assert advance(advance(submitted, "REV2"), "DISPUTE") is None
