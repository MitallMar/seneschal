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
