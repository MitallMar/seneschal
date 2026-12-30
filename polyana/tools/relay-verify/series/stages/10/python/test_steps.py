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


def test_s03_positive():
    stopped = walk(["S1", "CHANGE", "FETCH", "SEE", "STOP"])
    assert (stopped.c, stopped.base.a, stopped.base.e, stopped.base.t) == (1, 0, 0, 0)
    assert advance(stopped, "S2").base.a == 2

    disputed = walk(["S1", "W1", "CHANGE", "DISPUTE", "FETCH", "SEE"])
    stopped = advance(disputed, "STOP")
    assert (stopped.c, stopped.u, stopped.base.s) == (1, 1, 1)
    assert (stopped.base.a, stopped.base.e, stopped.base.t) == (0, 1, 0)
    assert advance(stopped, "S2") is None
    active = advance(advance(stopped, "RESOLVE"), "S2")
    submitted = advance(advance(active, "W2"), "SUB2")
    assert (submitted.c, submitted.base.e, submitted.base.p) == (1, 1, 2)


def test_s03_negative():
    assert advance(walk(["S1"]), "STOP") is None
    assert advance(walk(["CHANGE", "FETCH", "SEE"]), "STOP") is None
    unread = walk(["S1", "W1", "CHANGE", "FETCH"])
    assert advance(unread, "STOP") is None
    seen = advance(unread, "SEE")
    assert advance(advance(seen, "SUB1"), "STOP") is None
    stopped = advance(seen, "STOP")
    assert advance(stopped, "STOP") is None
    assert advance(stopped, "SUB1") is None
    active = advance(stopped, "S2")
    assert advance(active, "COPY") is None
    assert advance(advance(active, "W2"), "COPY") is None


def test_s04_positive():
    submitted = walk(["CHANGE", "OFFER", "FETCH", "SEE", "S2", "W2", "SUB2"])
    assert (submitted.h, submitted.base.p, submitted.base.q) == (1, 2, 0)
    taken = advance(submitted, "TAKE")
    assert taken.h == 2 and taken.base == submitted.base
    ready = advance(advance(taken, "ENABLE"), "GO")
    assert advance(ready, "REV2").base.q == 1

    disputed = walk(["CHANGE", "FETCH", "SEE", "S2", "W2", "SUB2", "DISPUTE"])
    offered = advance(disputed, "OFFER")
    taken_first = advance(offered, "TAKE")
    resolved_first = advance(offered, "RESOLVE")
    assert advance(taken_first, "REV2") is None
    assert advance(resolved_first, "REV2") is None
    resolved = advance(taken_first, "RESOLVE")
    assert resolved == advance(resolved_first, "TAKE")
    ready = advance(advance(resolved, "ENABLE"), "GO")
    assert advance(ready, "REV2").base.q == 1


def test_s04_negative():
    assert advance(walk([]), "OFFER") is None
    submitted = walk(["CHANGE", "FETCH", "SEE", "S2", "W2", "SUB2"])
    assert advance(submitted, "TAKE") is None
    assert advance(advance(submitted, "REV2"), "OFFER") is None
    offered = advance(submitted, "OFFER")
    assert advance(offered, "REV2") is None
    assert advance(offered, "OFFER") is None
    taken = advance(offered, "TAKE")
    assert advance(taken, "OFFER") is None
    assert advance(taken, "TAKE") is None


def test_s05_positive():
    active = walk(["CHANGE", "OFFER", "TAKE", "FETCH", "SEE", "S2", "DISPUTE"])
    enabled = advance(active, "ENABLE")
    assert (enabled.h, enabled.u, enabled.base.a) == (3, 1, 2)
    submitted = advance(advance(enabled, "W2"), "SUB2")
    ready = advance(submitted, "GO")
    assert (ready.h, ready.u, ready.base.p, ready.base.q) == (4, 1, 2, 0)
    assert advance(ready, "REV2") is None
    resolved = advance(ready, "RESOLVE")
    assert advance(resolved, "REV2").base.q == 1


def test_s05_negative():
    submitted = walk(["CHANGE", "FETCH", "SEE", "S2", "W2", "SUB2"])
    offered = advance(submitted, "OFFER")
    for state in (submitted, offered):
        assert advance(state, "ENABLE") is None
        assert advance(state, "GO") is None
    taken = advance(offered, "TAKE")
    assert advance(taken, "GO") is None
    assert advance(taken, "REV2") is None
    enabled = advance(taken, "ENABLE")
    assert advance(enabled, "ENABLE") is None
    assert advance(enabled, "REV2") is None
    ready = advance(enabled, "GO")
    assert advance(ready, "GO") is None
    assert advance(ready, "ENABLE") is None


def test_s06_positive():
    active = walk(["CHANGE", "FETCH", "SEE", "S2", "W2", "OFFER"])
    withdrawn = advance(active, "WITHDRAW")
    assert withdrawn.h == 5 and withdrawn.base == active.base
    submitted = advance(withdrawn, "SUB2")
    assert advance(submitted, "REV2").base.q == 1

    disputed = advance(advance(active, "SUB2"), "DISPUTE")
    recalled = advance(disputed, "WITHDRAW")
    assert recalled == advance(submitted, "DISPUTE")
    assert advance(recalled, "REV2") is None
    resolved = advance(recalled, "RESOLVE")
    assert advance(resolved, "REV2").base.q == 1


def test_s06_negative():
    changed = walk(["CHANGE"])
    assert advance(changed, "WITHDRAW") is None
    offered = advance(changed, "OFFER")
    withdrawn = advance(offered, "WITHDRAW")
    for op in ("OFFER", "TAKE", "WITHDRAW", "ENABLE", "GO"):
        assert advance(withdrawn, op) is None

    taken = advance(offered, "TAKE")
    enabled = advance(taken, "ENABLE")
    ready = advance(enabled, "GO")
    for state in (taken, enabled, ready):
        assert advance(state, "WITHDRAW") is None


def test_s07_positive():
    disputed = walk([
        "S1", "CHANGE", "LOW", "FETCH", "SEE", "DISPUTE",
        "OFFER", "TAKE", "W1", "SUB1",
    ])
    assert (disputed.b, disputed.h, disputed.base.t, disputed.base.s) == (1, 2, 1, 1)
    resolved = advance(disputed, "RESOLVE")
    freed = advance(disputed, "FREE")
    assert advance(resolved, "S2") is None
    assert advance(freed, "S2") is None
    ready = advance(resolved, "FREE")
    assert ready == advance(freed, "RESOLVE")
    assert ready.b == 2 and ready.base == resolved.base
    assert advance(ready, "S2").base.a == 2


def test_s07_negative():
    assert advance(walk([]), "LOW") is None
    unread = walk(["CHANGE", "FETCH"])
    assert advance(unread, "FREE") is None
    low = advance(unread, "LOW")
    assert advance(low, "LOW") is None
    freed = advance(low, "FREE")
    assert advance(freed, "FREE") is None
    assert advance(freed, "LOW") is None
    assert advance(freed, "S2") is None

    seen = advance(unread, "SEE")
    assert advance(advance(seen, "LOW"), "S2") is None
    active = advance(seen, "S2")
    assert advance(active, "LOW") is None
    submitted = advance(advance(active, "W2"), "SUB2")
    assert advance(submitted, "LOW") is None


def test_s08_positive():
    submitted = walk(["CHANGE", "FETCH", "SEE", "S2", "W2", "SUB2"])
    asked = advance(submitted, "ASK")
    assert asked.r == 1 and asked.base == submitted.base
    blocked = advance(advance(asked, "DISPUTE"), "OFFER")
    answered = advance(blocked, "ANSWER")
    assert (answered.r, answered.u, answered.h) == (2, 1, 1)
    assert answered.base == submitted.base
    resolved = advance(answered, "RESOLVE")
    withdrawn = advance(answered, "WITHDRAW")
    assert advance(resolved, "REV2") is None
    assert advance(withdrawn, "REV2") is None
    ready = advance(resolved, "WITHDRAW")
    assert advance(ready, "REV2").base.q == 1


def test_s08_negative():
    active = walk(["CHANGE", "FETCH", "SEE", "S2", "W2"])
    assert advance(active, "ASK") is None
    submitted = advance(active, "SUB2")
    assert advance(submitted, "ANSWER") is None
    assert advance(advance(submitted, "REV2"), "ASK") is None
    assert advance(advance(submitted, "DISPUTE"), "ASK") is None
    offered = advance(submitted, "OFFER")
    taken = advance(offered, "TAKE")
    enabled = advance(taken, "ENABLE")
    for state in (offered, taken, enabled):
        assert advance(state, "ASK") is None
    assert advance(advance(enabled, "GO"), "ASK").r == 1

    asked = advance(submitted, "ASK")
    assert advance(asked, "ASK") is None
    withdrawn = advance(advance(asked, "OFFER"), "WITHDRAW")
    assert advance(withdrawn, "REV2") is None
    answered = advance(withdrawn, "ANSWER")
    assert advance(answered, "ASK") is None
    assert advance(answered, "ANSWER") is None


def test_s09_positive():
    stop = ["CHANGE", "FETCH", "SEE", "STOP"]
    pending = walk(["S1", *stop])
    registered = walk(["S1", "W1", *stop])
    assert advance(pending, "ARCHIVE") == registered
    for op in (
        "LOW", "DISPUTE", "OFFER", "FREE", "RESOLVE", "S2", "W2", "SUB2",
        "WITHDRAW", "ASK", "ANSWER", "REV2",
    ):
        pending = advance(pending, op)
        registered = advance(registered, op)
        assert pending is not None and registered is not None
        assert advance(pending, "ARCHIVE") == registered
    assert (pending.base.q, pending.base.e, registered.base.e) == (1, 0, 1)


def test_s09_negative():
    running = walk(["S1", "CHANGE", "FETCH", "SEE"])
    assert advance(running, "ARCHIVE") is None
    registered = advance(running, "W1")
    assert advance(advance(registered, "STOP"), "ARCHIVE") is None
    stopped = advance(running, "STOP")
    assert advance(stopped, "W1") is None
    archived = advance(stopped, "ARCHIVE")
    assert (archived.base.a, archived.base.t) == (0, 0)
    for op in ("ARCHIVE", "W1", "SUB1", "REV1"):
        assert advance(archived, op) is None
    active = advance(archived, "S2")
    assert advance(active, "COPY") is None
    assert advance(advance(active, "W2"), "COPY") is None


def test_s10_positive():
    witnessed = walk(["CHANGE", "FETCH", "SEE", "S2", "W2"])
    cleared = advance(advance(witnessed, "ALERT"), "CLEAR")
    assert cleared.z == 2 and cleared.base == witnessed.base
    submitted = advance(cleared, "SUB2")
    flagged = advance(advance(witnessed, "SUB2"), "ALERT")
    assert flagged.z == 1 and flagged.base == submitted.base
    assert advance(flagged, "CLEAR") == submitted

    asked = walk(["CHANGE", "FETCH", "SEE", "S2", "W2", "SUB2", "ASK", "ALERT"])
    disputed = advance(advance(asked, "OFFER"), "DISPUTE")
    answered = advance(disputed, "ANSWER")
    assert (answered.r, answered.z, answered.u, answered.h) == (2, 1, 1, 1)
    resolved = advance(answered, "RESOLVE")
    cleared = advance(resolved, "CLEAR")
    assert cleared.z == 2 and cleared.base == asked.base
    assert advance(cleared, "REV2") is None
    assert advance(advance(cleared, "WITHDRAW"), "REV2").base.q == 1


def test_s10_negative():
    active = walk(["CHANGE", "FETCH", "SEE", "S2"])
    assert advance(active, "ALERT") is None
    witnessed = advance(active, "W2")
    assert advance(witnessed, "CLEAR") is None
    flagged = advance(witnessed, "ALERT")
    assert advance(flagged, "SUB2") is None
    assert advance(advance(flagged, "DISPUTE"), "CLEAR") is None
    submitted = advance(witnessed, "SUB2")
    assert advance(advance(submitted, "REV2"), "ALERT") is None
    flagged = advance(submitted, "ALERT")
    for op in ("ALERT", "ASK", "REV2"):
        assert advance(flagged, op) is None
    cleared = advance(flagged, "CLEAR")
    assert advance(cleared, "ALERT") is None
    assert advance(cleared, "CLEAR") is None
    asked = advance(cleared, "ASK")
    assert advance(asked, "REV2") is None
